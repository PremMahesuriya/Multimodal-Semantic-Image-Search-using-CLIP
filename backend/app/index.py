import logging
import threading
from typing import Protocol
import numpy as np

logger = logging.getLogger("clip_search.index")


class VectorIndex(Protocol):
    def add(self, ids: np.ndarray, vecs: np.ndarray) -> None: ...
    def remove(self, ids: np.ndarray) -> None: ...
    def search(self, qvec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]: ...
    def get_vector(self, image_id: int) -> np.ndarray | None: ...
    def __len__(self) -> int: ...



class NumpyIndex:
    """Exact in-memory brute force vector index using NumPy matrix multiplication.

    Guarantees thread-safe adds, removes, and concurrent searches.
    """

    def __init__(self, dim: int) -> None:
        self.dim = dim
        self._lock = threading.RLock()
        self._ids = np.empty((0,), dtype=np.int64)
        self._vectors = np.empty((0, dim), dtype=np.float32)

    def __len__(self) -> int:
        with self._lock:
            return len(self._ids)

    def add(self, ids: np.ndarray, vecs: np.ndarray) -> None:
        """Appends or updates vectors with their corresponding integer IDs."""
        if len(ids) == 0:
            return

        ids = np.asarray(ids, dtype=np.int64)
        vecs = np.asarray(vecs, dtype=np.float32)
        if vecs.shape[-1] != self.dim:
            raise ValueError(f"Vector dimension {vecs.shape[-1]} does not match index dimension {self.dim}")

        with self._lock:
            # Handle potential duplicate updates by removing existing IDs first
            existing_mask = np.isin(ids, self._ids)
            if np.any(existing_mask):
                self.remove(ids[existing_mask])

            self._ids = np.concatenate([self._ids, ids])
            self._vectors = np.concatenate([self._vectors, vecs], axis=0)

    def remove(self, ids: np.ndarray) -> None:
        """Removes the specified IDs and their vectors from the index."""
        if len(ids) == 0:
            return

        ids_to_remove = set(np.asarray(ids, dtype=np.int64))
        with self._lock:
            keep_mask = np.array([img_id not in ids_to_remove for img_id in self._ids], dtype=bool)
            self._ids = self._ids[keep_mask]
            self._vectors = self._vectors[keep_mask]

    def search(self, qvec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        """Calculates cosine similarities via dot product and returns top-k (ids, scores)."""
        with self._lock:
            n = len(self._ids)
            if n == 0:
                return np.empty((0,), dtype=np.int64), np.empty((0,), dtype=np.float32)

            k = min(k, n)
            qvec = np.asarray(qvec, dtype=np.float32).reshape(-1)

            # Cosine similarity dot product: M @ q
            scores = self._vectors @ qvec

            if k == n:
                top_indices = np.argsort(-scores)
            else:
                # O(N) top-k partition, then sort only the top-k
                part_indices = np.argpartition(-scores, k)[:k]
                sorted_within_top = np.argsort(-scores[part_indices])
                top_indices = part_indices[sorted_within_top]

            return self._ids[top_indices], scores[top_indices]

    def get_vector(self, image_id: int) -> np.ndarray | None:
        """Retrieves vector for given ID directly from in-memory matrix."""
        with self._lock:
            indices = np.where(self._ids == image_id)[0]
            if len(indices) == 0:
                return None
            return self._vectors[indices[0]].copy()


class FaissIndex:
    """FAISS-powered vector index with direct 64-bit ID mapping and Inner Product metric."""

    def __init__(self, dim: int) -> None:
        try:
            import faiss
        except ImportError as exc:
            raise ImportError("faiss package is not installed. Install faiss-cpu to use FaissIndex.") from exc

        self.dim = dim
        self._lock = threading.RLock()
        self._raw_index = faiss.IndexFlatIP(dim)
        self._index = faiss.IndexIDMap2(self._raw_index)

    def __len__(self) -> int:
        with self._lock:
            return int(self._index.ntotal)

    def add(self, ids: np.ndarray, vecs: np.ndarray) -> None:
        """Appends or updates vectors with their corresponding integer IDs."""
        if len(ids) == 0:
            return

        ids = np.ascontiguousarray(ids, dtype=np.int64)
        vecs = np.ascontiguousarray(vecs, dtype=np.float32)

        if vecs.shape[-1] != self.dim:
            raise ValueError(f"Vector dimension {vecs.shape[-1]} does not match index dimension {self.dim}")

        with self._lock:
            # Remove any existing IDs first to avoid duplicate entries
            try:
                self.remove(ids)
            except Exception:
                pass
            self._index.add_with_ids(vecs, ids)

    def remove(self, ids: np.ndarray) -> None:
        """Removes the specified IDs and their vectors from the index."""
        if len(ids) == 0:
            return

        ids_arr = np.ascontiguousarray(ids, dtype=np.int64)
        with self._lock:
            self._index.remove_ids(ids_arr)

    def search(self, qvec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        """Calculates inner products and returns top-k (ids, scores)."""
        with self._lock:
            n = self._index.ntotal
            if n == 0:
                return np.empty((0,), dtype=np.int64), np.empty((0,), dtype=np.float32)

            k = min(k, n)
            qvec = np.ascontiguousarray(qvec, dtype=np.float32).reshape(1, -1)

            scores_matrix, ids_matrix = self._index.search(qvec, k)
            return ids_matrix[0], scores_matrix[0]

    def get_vector(self, image_id: int) -> np.ndarray | None:
        """Retrieves vector for given ID directly from FAISS index."""
        with self._lock:
            try:
                return self._index.reconstruct(int(image_id)).copy()
            except Exception:
                return None


def create_vector_index(dim: int, backend: str = "numpy") -> VectorIndex:
    """Factory helper creating the requested vector index implementation."""
    backend_choice = (backend or "numpy").lower().strip()
    if backend_choice == "faiss":
        try:
            return FaissIndex(dim=dim)
        except Exception as e:
            logger.warning(f"Failed to initialize FaissIndex ({e}). Falling back to NumpyIndex.")
            return NumpyIndex(dim=dim)
    return NumpyIndex(dim=dim)

