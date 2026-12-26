import argparse
import hashlib
import logging
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Literal
import numpy as np
from PIL import Image

from app.config import settings
from app.db import (
    get_all_active_images,
    get_connection,
    get_vector_for_image,
    has_embedding,
    init_db,
    insert_embedding,
    insert_image,
    log_ingest_error,
    mark_images_missing,
)
from app.embedding import Embedder
from app.index import VectorIndex
from app.schemas import IngestStatusResponse
from app.thumbs import decode_image_safe, generate_thumbnail

logger = logging.getLogger("clip_search.ingest")

# Explicit map: mimetypes.guess_type() does not know WebP/HEIC on every platform.
MIME_BY_EXTENSION = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
}
SUPPORTED_EXTENSIONS = set(MIME_BY_EXTENSION)


def compute_sha256(file_path: Path, chunk_size: int = 65536) -> str:
    """Computes SHA-256 hash by streaming file bytes in chunks."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


class IngestService:
    def __init__(
        self,
        embedder: Embedder,
        index: VectorIndex | None,
        conn: sqlite3.Connection,
        library_dir: Path,
        thumbs_dir: Path,
        batch_size: int = 32,
    ) -> None:
        self.embedder = embedder
        self.index = index
        self.conn = conn
        self.library_dir = library_dir.resolve()
        self.thumbs_dir = thumbs_dir.resolve()
        self.batch_size = batch_size

        self._mutex = threading.Lock()
        self._current_job_id: str | None = None
        self._state: Literal["idle", "running", "completed", "failed"] = "idle"
        self._progress: dict[str, int] = {
            "scanned": 0,
            "embedded": 0,
            "skipped": 0,
            "failed": 0,
            "total": 0,
        }

    def start_background_job(self, target_dir: Path | None = None) -> str:
        """Starts an ingestion job in a background thread. Raises RuntimeError if busy."""
        if not self._mutex.acquire(blocking=False):
            raise RuntimeError("An ingestion job is already running")

        job_id = f"job-{int(time.time())}"
        self._current_job_id = job_id
        self._state = "running"
        self._progress = {"scanned": 0, "embedded": 0, "skipped": 0, "failed": 0, "total": 0}

        def _worker() -> None:
            try:
                self.ingest_folder(target_dir)
                self._state = "completed"
            except Exception as err:
                logger.error(f"Background ingest job {job_id} encountered error: {err}")
                self._state = "failed"
            finally:
                self._mutex.release()

        threading.Thread(target=_worker, daemon=True).start()
        return job_id

    def get_status(self) -> IngestStatusResponse:
        """Returns the current background ingestion status and counters."""
        return IngestStatusResponse(
            state=self._state,
            scanned=self._progress["scanned"],
            embedded=self._progress["embedded"],
            skipped=self._progress["skipped"],
            failed=self._progress["failed"],
            total=self._progress["total"],
        )


    def ingest_folder(self, target_dir: Path | None = None) -> dict[str, int]:
        """Recursively scans and ingests images from target_dir (default: library_dir).

        target_dir must be inside library_dir: paths are stored relative to the library, so
        originals anywhere else could be indexed but never opened.
        """
        scan_dir = (target_dir or self.library_dir).resolve()
        if not scan_dir.is_relative_to(self.library_dir):
            raise ValueError(
                f"'{scan_dir}' is outside the image library '{self.library_dir}'. "
                "Set LIBRARY_DIR in .env to your image folder, or copy the images into the library."
            )
        logger.info(f"Starting ingestion on directory: {scan_dir}")

        start_time = time.perf_counter()
        scanned = 0
        embedded = 0
        skipped = 0
        failed = 0

        # Collect image files
        image_files: list[Path] = []
        for path in scan_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                image_files.append(path)

        total = len(image_files)
        self._progress["total"] = total
        logger.info(f"Found {total} supported image files to inspect.")

        # Batch buffer for encoding
        pending_records: list[dict[str, Any]] = []
        pending_images: list[Image.Image] = []

        seen_image_ids: set[int] = set()

        for file_path in image_files:
            scanned += 1
            self._progress["scanned"] = scanned
            rel_path = file_path.relative_to(self.library_dir).as_posix()

            try:
                content_hash = compute_sha256(file_path)
                stat = file_path.stat()
                mime = MIME_BY_EXTENSION[file_path.suffix.lower()]

                # Insert or update image record
                with self.conn:
                    image_id = insert_image(
                        self.conn,
                        content_hash=content_hash,
                        path=rel_path,
                        filename=file_path.name,
                        mime=mime,
                        width=0,
                        height=0,
                        size_bytes=stat.st_size,
                        mtime=stat.st_mtime,
                    )

                seen_image_ids.add(image_id)

                # Check if already embedded for the active model
                if has_embedding(self.conn, image_id, self.embedder.model_id):
                    self._restore_to_index(image_id)
                    skipped += 1
                    self._progress["skipped"] = skipped
                    continue

                # Generate thumbnail and retrieve original dimensions
                thumb_path = self.thumbs_dir / f"{image_id}.jpg"
                orig_width, orig_height = generate_thumbnail(
                    image_path=file_path,
                    output_path=thumb_path,
                    max_edge=settings.THUMB_MAX_EDGE,
                )

                # Update accurate dimensions in image record
                with self.conn:
                    self.conn.execute(
                        "UPDATE images SET width = ?, height = ? WHERE id = ?",
                        (orig_width, orig_height, image_id),
                    )

                # Decode RGB for embedding
                pil_img = decode_image_safe(file_path)
                pending_images.append(pil_img)
                pending_records.append({
                    "image_id": image_id,
                    "rel_path": rel_path,
                })

                if len(pending_images) >= self.batch_size:
                    flushed = self._flush_batch(pending_images, pending_records)
                    embedded += flushed
                    failed += len(pending_records) - flushed
                    self._progress["embedded"] = embedded
                    self._progress["failed"] = failed
                    pending_images.clear()
                    pending_records.clear()
                    if (embedded + skipped) % 256 == 0 or (embedded + skipped) >= total:
                        logger.info(f"Ingestion progress: {scanned}/{total} inspected ({embedded} embedded, {skipped} skipped)...")

            except Exception as e:
                failed += 1
                self._progress["failed"] = failed
                logger.error(f"Error ingesting {file_path}: {e}")
                with self.conn:
                    log_ingest_error(self.conn, rel_path, str(e))

        # Flush any remaining items
        if pending_images:
            flushed = self._flush_batch(pending_images, pending_records)
            embedded += flushed
            failed += len(pending_records) - flushed
            self._progress["embedded"] = embedded
            self._progress["failed"] = failed
            pending_images.clear()
            pending_records.clear()

        # Incremental scan: detect deletions for scanned directory
        active_db_images = get_all_active_images(self.conn)
        missing_ids: list[int] = []
        for img in active_db_images:
            img_id = img["id"]
            if img_id in seen_image_ids:
                continue

            candidate_path = (self.library_dir / img["path"]).resolve()
            try:
                candidate_path.relative_to(scan_dir)
                if not candidate_path.exists():
                    missing_ids.append(img_id)
            except ValueError:
                pass

        if missing_ids:
            logger.info(f"Detected {len(missing_ids)} deleted images. Marking status as 'missing'...")
            with self.conn:
                mark_images_missing(self.conn, missing_ids)
            if self.index is not None:
                self.index.remove(np.array(missing_ids, dtype=np.int64))

        duration = time.perf_counter() - start_time
        logger.info(
            f"Ingestion finished in {duration:.2f}s. "
            f"Scanned: {scanned}, Embedded: {embedded}, Skipped: {skipped}, Failed: {failed}."
        )

        return {
            "scanned": scanned,
            "embedded": embedded,
            "skipped": skipped,
            "failed": failed,
            "total": total,
        }


    def _restore_to_index(self, image_id: int) -> None:
        """Re-adds an already embedded image to the live index, e.g. when a deleted file comes back."""
        if self.index is None or self.index.get_vector(image_id) is not None:
            return
        stored = get_vector_for_image(self.conn, image_id, self.embedder.model_id)
        if stored is not None:
            vector, _ = stored
            self.index.add(np.array([image_id], dtype=np.int64), vector.reshape(1, -1))

    def _flush_batch(self, images: list[Image.Image], records: list[dict[str, Any]]) -> int:
        """Embeds and saves a batch, returning how many images succeeded.

        If the batch fails, images are retried one by one so a single bad file is logged
        and skipped instead of blocking every other image.
        """
        try:
            self._embed_and_store(images, records)
            return len(records)
        except Exception as batch_error:
            logger.warning(f"Batch of {len(records)} failed ({batch_error}). Retrying one by one...")

        succeeded = 0
        for image, record in zip(images, records, strict=True):
            try:
                self._embed_and_store([image], [record])
                succeeded += 1
            except Exception as e:
                logger.error(f"Error embedding {record['rel_path']}: {e}")
                with self.conn:
                    log_ingest_error(self.conn, record["rel_path"], str(e))
        return succeeded

    def _embed_and_store(self, images: list[Image.Image], records: list[dict[str, Any]]) -> None:
        """Encodes images and saves vectors to SQLite and VectorIndex."""
        vectors = self.embedder.encode_images(images)  # shape (N, dim)
        dim = self.embedder.dim
        image_ids = np.array([rec["image_id"] for rec in records], dtype=np.int64)

        with self.conn:
            for i, rec in enumerate(records):
                vec_bytes = vectors[i].tobytes()
                insert_embedding(
                    self.conn,
                    image_id=rec["image_id"],
                    model_id=self.embedder.model_id,
                    dim=dim,
                    vector_bytes=vec_bytes,
                )

        if self.index is not None:
            self.index.add(image_ids, vectors)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest image folder for Semantic Image Search")
    parser.add_argument("--path", type=str, default=None, help="Folder to scan, inside LIBRARY_DIR (default: LIBRARY_DIR)")
    parser.add_argument("--batch-size", type=int, default=settings.BATCH_SIZE, help="Batch size for embedding")
    args = parser.parse_args()

    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    target = Path(args.path) if args.path else settings.LIBRARY_DIR
    if not args.path:
        target.mkdir(parents=True, exist_ok=True)
    if not target.is_dir():
        parser.error(f"Folder not found: {target}")
    if not target.resolve().is_relative_to(settings.LIBRARY_DIR.resolve()):
        parser.error(
            f"{target} is outside LIBRARY_DIR ({settings.LIBRARY_DIR.resolve()}). "
            "Set LIBRARY_DIR in .env to your image folder and run again without --path."
        )

    init_db(settings.db_path)
    conn = get_connection(settings.db_path)
    embedder = Embedder(
        model_name=settings.MODEL_NAME,
        pretrained=settings.PRETRAINED,
        device=settings.DEVICE,
    )

    ingest_svc = IngestService(
        embedder=embedder,
        index=None,
        conn=conn,
        library_dir=settings.LIBRARY_DIR,
        thumbs_dir=settings.thumbs_dir,
        batch_size=args.batch_size,
    )

    ingest_svc.ingest_folder(target)


if __name__ == "__main__":
    main()
