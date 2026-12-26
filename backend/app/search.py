from collections import Counter
import logging
from pathlib import Path
import sqlite3
import time
from typing import Any
import numpy as np

from app.config import settings
from app.db import get_active_filter_metadata, get_image_by_id, get_images_by_ids, get_vector_for_image, search_ocr_fts
from app.embedding import Embedder
from app.index import VectorIndex
from app.schemas import FolderInfo, SearchResponse, SearchResultItem


logger = logging.getLogger("clip_search.search")

# How much a text match counts next to an image match (1.0) when the two rankings are combined.
# A photo with only some of the words is often about something else: "clock" also appears in code.
FULL_TEXT_MATCH_WEIGHT = 1.0
PARTIAL_TEXT_MATCH_WEIGHT = 0.25


class SearchService:
    def __init__(
        self,
        embedder: Embedder,
        index: VectorIndex,
        conn: sqlite3.Connection,
        library_dir: Path,
        thumbs_dir: Path,
    ) -> None:
        self.embedder = embedder
        self.index = index
        self.conn = conn
        self.library_dir = library_dir.resolve()
        self.thumbs_dir = thumbs_dir.resolve()

    @staticmethod
    def _extract_folder(rel_path: str) -> str:
        """Determines top-level folder name from relative path."""
        norm_path = rel_path.replace("\\", "/")
        if "/" in norm_path:
            return norm_path.split("/")[0]
        return "photos"

    @staticmethod
    def _matches_filters(
        meta: dict[str, Any],
        folder: str | None = None,
        orientation: str | None = None,
        min_width: int | None = None,
        min_height: int | None = None,
    ) -> bool:
        """Evaluates whether image metadata satisfies all active filter criteria."""
        width = int(meta.get("width") or 0)
        height = int(meta.get("height") or 0)
        path = str(meta.get("path") or "")

        if min_width and width < min_width:
            return False
        if min_height and height < min_height:
            return False

        if orientation:
            orient = orientation.lower()
            if orient == "landscape" and width <= height:
                return False
            elif orient == "portrait" and height <= width:
                return False
            elif orient == "square" and width != height:
                return False

        if folder:
            f = folder.lower()
            img_folder = SearchService._extract_folder(path).lower()
            if f in ("photos", "photo"):
                if img_folder not in ("photos", "photo", "library"):
                    return False
            elif f in ("screenshots", "screenshot"):
                if img_folder not in ("screenshots", "screenshot"):
                    return False
            elif img_folder != f:
                return False

        return True

    def list_folders(self) -> list[FolderInfo]:
        """Top-level collections with their image counts, largest first."""
        counts = Counter(
            self._extract_folder(meta["path"]) for meta in get_active_filter_metadata(self.conn)
        )
        return [FolderInfo(name=name, count=count) for name, count in counts.most_common()]

    def _allowed_ids(
        self,
        folder: str | None,
        orientation: str | None,
        min_width: int | None,
        min_height: int | None,
    ) -> np.ndarray | None:
        """IDs of active images passing the filters, or None when no filter is set."""
        if not (folder or orientation or min_width or min_height):
            return None
        return np.array(
            [
                meta["id"]
                for meta in get_active_filter_metadata(self.conn)
                if self._matches_filters(meta, folder, orientation, min_width, min_height)
            ],
            dtype=np.int64,
        )

    def _vector_search(
        self, qvec: np.ndarray, limit: int, allowed: np.ndarray | None
    ) -> tuple[np.ndarray, np.ndarray]:
        """Top matches among allowed images.

        Filters are applied before truncating: filtering only the global top results would
        return few or no images for small folders even when good matches exist.
        """
        if allowed is None:
            return self.index.search(qvec, k=limit)
        ids, scores = self.index.search(qvec, k=max(1, len(self.index)))
        mask = np.isin(ids, allowed)
        return ids[mask][:limit], scores[mask][:limit]

    def search(
        self,
        query: str,
        k: int = 24,
        folder: str | None = None,
        orientation: str | None = None,
        min_width: int | None = None,
        min_height: int | None = None,
    ) -> SearchResponse:
        start_time = time.perf_counter()

        # 1. Semantic search with CLIP using prompt ensembling for superior natural language precision
        if hasattr(self.embedder, "encode_query"):
            query_vector = self.embedder.encode_query(query)
        else:
            query_vector = self.embedder.encode_text([query])[0]
        candidate_limit = max(k * 4, 100)
        allowed = self._allowed_ids(folder, orientation, min_width, min_height)
        clip_ids, clip_scores = self._vector_search(query_vector, candidate_limit, allowed)
        clip_rank_map = {int(img_id): rank for rank, img_id in enumerate(clip_ids, start=1)}
        clip_score_map = {int(img_id): float(sc) for img_id, sc in zip(clip_ids, clip_scores, strict=False)}

        # 2. Exact keyword search with OCR FTS5
        if allowed is None:
            ocr_results = search_ocr_fts(self.conn, query, limit=candidate_limit)
        else:
            allowed_set = set(allowed.tolist())
            ocr_results = [
                hit for hit in search_ocr_fts(self.conn, query, limit=-1) if hit[0] in allowed_set
            ][:candidate_limit]
        ocr_rank_map = {img_id: rank for rank, (img_id, _, _) in enumerate(ocr_results, start=1)}
        # Every hit has all of the query's words, or every hit has only some of them
        has_all_words = bool(ocr_results) and ocr_results[0][2]
        ocr_weight = FULL_TEXT_MATCH_WEIGHT if has_all_words else PARTIAL_TEXT_MATCH_WEIGHT

        # 3. Fuse rankings using Reciprocal Rank Fusion (RRF)
        all_candidate_ids = set(clip_rank_map.keys()) | set(ocr_rank_map.keys())

        if not all_candidate_ids:
            took_ms = int((time.perf_counter() - start_time) * 1000)
            return SearchResponse(
                query=query,
                model_id=self.embedder.model_id,
                took_ms=took_ms,
                results=[],
            )

        fused_scores: list[tuple[int, float, str, float]] = []  # (id, rrf_score, match_type, display_score)

        for img_id in all_candidate_ids:
            in_clip = img_id in clip_rank_map
            in_ocr = img_id in ocr_rank_map

            rrf = 0.0
            if in_clip:
                rrf += 1.0 / (60.0 + clip_rank_map[img_id])
            if in_ocr:
                rrf += ocr_weight / (60.0 + ocr_rank_map[img_id])

            if in_clip and in_ocr:
                match_type = "hybrid"
                display_score = min(0.98, round(clip_score_map[img_id] * 1.20, 4))
            elif in_ocr:
                match_type = "exact_text"
                display_score = 0.85 if has_all_words else 0.50
            else:
                match_type = "semantic"
                display_score = clip_score_map[img_id]

            fused_scores.append((img_id, rrf, match_type, display_score))

        # Sort by fused score descending; on a tie the image match comes first
        fused_scores.sort(key=lambda x: (-x[1], clip_rank_map.get(x[0], len(clip_rank_map) + 1)))

        # Load metadata for the top candidates
        candidate_batch = fused_scores[:max(k * 5, 200)]
        id_list = [item[0] for item in candidate_batch]
        metadata_map = get_images_by_ids(self.conn, id_list)

        results: list[SearchResultItem] = []
        for img_id, _, match_type, display_score in candidate_batch:
            meta = metadata_map.get(img_id)
            if not meta:
                continue

            if settings.SCORE_THRESHOLD is not None and display_score < settings.SCORE_THRESHOLD:
                continue

            results.append(
                SearchResultItem(
                    id=img_id,
                    score=round(display_score, 4),
                    filename=meta["filename"],
                    width=meta["width"],
                    height=meta["height"],
                    thumb_url=f"/api/images/{img_id}/thumb",
                    file_url=f"/api/images/{img_id}/file",
                    match_type=match_type,
                    folder=self._extract_folder(meta["path"]),
                )
            )
            if len(results) >= k:
                break

        took_ms = int((time.perf_counter() - start_time) * 1000)
        return SearchResponse(
            query=query,
            model_id=self.embedder.model_id,
            took_ms=took_ms,
            results=results,
        )

    def search_similar(
        self,
        image_id: int,
        k: int = 24,
        mmr: bool = False,
        folder: str | None = None,
        orientation: str | None = None,
        min_width: int | None = None,
        min_height: int | None = None,
    ) -> SearchResponse:
        """Finds visually and semantically similar images to a given image ID with optional filters."""
        start_time = time.perf_counter()

        qvec = self.index.get_vector(image_id)
        if qvec is None:
            res = get_vector_for_image(self.conn, image_id, self.embedder.model_id)
            if res is None:
                raise FileNotFoundError(f"Image {image_id} not found in index for active model")
            qvec, _ = res

        allowed = self._allowed_ids(folder, orientation, min_width, min_height)
        ids, scores = self._vector_search(qvec, max(k * 4, 100), allowed)

        # Exclude the query image itself
        valid_mask = ids != image_id
        candidate_ids = ids[valid_mask]
        candidate_scores = scores[valid_mask]

        if mmr and len(candidate_ids) > 1:
            selected_indices = self._apply_mmr(qvec, candidate_ids, candidate_scores, top_k=max(k * 2, 50))
            candidate_ids = candidate_ids[selected_indices]
            candidate_scores = candidate_scores[selected_indices]

        id_list = [int(i) for i in candidate_ids]
        metadata_map = get_images_by_ids(self.conn, id_list)

        results: list[SearchResultItem] = []
        for img_id, score in zip(candidate_ids, candidate_scores, strict=False):
            meta = metadata_map.get(int(img_id))
            if not meta:
                continue

            if settings.SCORE_THRESHOLD is not None and float(score) < settings.SCORE_THRESHOLD:
                continue

            results.append(
                SearchResultItem(
                    id=int(img_id),
                    score=round(float(score), 4),
                    filename=meta["filename"],
                    width=meta["width"],
                    height=meta["height"],
                    thumb_url=f"/api/images/{img_id}/thumb",
                    file_url=f"/api/images/{img_id}/file",
                    match_type="semantic",
                    folder=self._extract_folder(meta["path"]),
                )
            )
            if len(results) >= k:
                break

        took_ms = int((time.perf_counter() - start_time) * 1000)
        return SearchResponse(
            query=f"similar:{image_id}",
            model_id=self.embedder.model_id,
            took_ms=took_ms,
            results=results,
        )


    def _apply_mmr(
        self,
        qvec: np.ndarray,
        candidate_ids: np.ndarray,
        candidate_scores: np.ndarray,
        top_k: int = 24,
        lambda_param: float = 0.7,
        duplicate_threshold: float = 0.94,
    ) -> list[int]:
        """Maximal Marginal Relevance (MMR) for result diversity and near-duplicate suppression."""
        n_candidates = len(candidate_ids)
        candidate_vectors = [self.index.get_vector(int(cid)) for cid in candidate_ids]
        candidate_matrix = np.array([
            cv if cv is not None else np.zeros_like(qvec)
            for cv in candidate_vectors
        ])

        selected: list[int] = [0]
        unselected = set(range(1, n_candidates))

        while len(selected) < top_k and unselected:
            best_idx = -1
            best_mmr_score = -float("inf")

            selected_vecs = candidate_matrix[selected]

            for idx in unselected:
                sim_to_selected = float(np.max(selected_vecs @ candidate_matrix[idx]))
                if sim_to_selected >= duplicate_threshold:
                    continue

                relevance = float(candidate_scores[idx])
                mmr_score = lambda_param * relevance - (1.0 - lambda_param) * sim_to_selected
                if mmr_score > best_mmr_score:
                    best_mmr_score = mmr_score
                    best_idx = idx

            if best_idx == -1:
                break

            selected.append(best_idx)
            unselected.remove(best_idx)

        return selected


    def get_thumbnail_path(self, image_id: int) -> Path:
        """Locates thumbnail for image ID. Raises FileNotFoundError if missing."""
        thumb_path = (self.thumbs_dir / f"{image_id}.jpg").resolve()
        if not thumb_path.exists():
            raise FileNotFoundError(f"Thumbnail for image {image_id} not found")
        return thumb_path

    def get_file_path(self, image_id: int) -> tuple[Path, str]:
        """Resolves original image path by ID and verifies path traversal safety.

        Returns (resolved_path, mime_type).
        """
        meta = get_image_by_id(self.conn, image_id)
        if not meta or meta["status"] != "active":
            raise FileNotFoundError(f"Image {image_id} not found")

        rel_path = meta["path"]
        allowed_dirs = [self.library_dir]
        data_library = (settings.DATA_DIR / "library").resolve()
        if data_library.exists():
            allowed_dirs.append(data_library)

        # Check if the path attempts traversal outside all allowed directories
        is_traversal_attempt = False
        resolved_path: Path | None = None

        for base_dir in allowed_dirs:
            candidate = (base_dir / rel_path).resolve()
            try:
                candidate.relative_to(base_dir)
                if candidate.exists():
                    resolved_path = candidate
                    break
            except ValueError:
                is_traversal_attempt = True

            # If not found directly, check known library subdirectories (e.g. photos, coco)
            if resolved_path is None and not is_traversal_attempt:
                for sub in ("photos", "coco"):
                    sub_candidate = (base_dir / sub / rel_path).resolve()
                    try:
                        sub_candidate.relative_to(base_dir)
                        if sub_candidate.exists():
                            resolved_path = sub_candidate
                            break
                    except ValueError:
                        pass

        if resolved_path is None and is_traversal_attempt:
            logger.error(f"Security Alert: Path traversal attempt on image {image_id}: {rel_path}")
            raise PermissionError("Access outside library directory is forbidden")

        if resolved_path is None or not resolved_path.exists():
            raise FileNotFoundError(f"Original file for image {image_id} not found on disk")

        return resolved_path, meta["mime"]

