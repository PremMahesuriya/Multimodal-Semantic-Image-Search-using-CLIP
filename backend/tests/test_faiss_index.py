import numpy as np
import pytest
from app.index import FaissIndex, NumpyIndex, create_vector_index


def test_faiss_index_basic_operations() -> None:
    dim = 8
    idx = FaissIndex(dim=dim)
    assert len(idx) == 0

    # Add 3 unit vectors
    v1 = np.array([1, 0, 0, 0, 0, 0, 0, 0], dtype=np.float32)
    v2 = np.array([0, 1, 0, 0, 0, 0, 0, 0], dtype=np.float32)
    v3 = np.array([0, 0, 1, 0, 0, 0, 0, 0], dtype=np.float32)

    vecs = np.vstack([v1, v2, v3])
    ids = np.array([10, 20, 30], dtype=np.int64)

    idx.add(ids, vecs)
    assert len(idx) == 3

    # get_vector
    retrieved = idx.get_vector(20)
    assert retrieved is not None
    assert np.allclose(retrieved, v2)
    assert idx.get_vector(999) is None

    # Search with qvec = v1
    top_ids, top_scores = idx.search(v1, k=2)
    assert len(top_ids) == 2
    assert top_ids[0] == 10
    assert np.isclose(top_scores[0], 1.0)

    # Remove an item
    idx.remove(np.array([20], dtype=np.int64))
    assert len(idx) == 2
    assert idx.get_vector(20) is None


def test_faiss_and_numpy_parity() -> None:
    dim = 16
    n = 50
    np.random.seed(42)

    # Generate random normalized vectors
    raw = np.random.randn(n, dim).astype(np.float32)
    norms = np.linalg.norm(raw, axis=1, keepdims=True)
    vectors = raw / norms
    ids = np.arange(100, 100 + n, dtype=np.int64)

    faiss_idx = FaissIndex(dim=dim)
    numpy_idx = NumpyIndex(dim=dim)

    faiss_idx.add(ids, vectors)
    numpy_idx.add(ids, vectors)

    assert len(faiss_idx) == len(numpy_idx) == n

    # Run 10 random search queries and compare top-5
    for _ in range(10):
        q = np.random.randn(dim).astype(np.float32)
        q = q / np.linalg.norm(q)

        f_ids, f_scores = faiss_idx.search(q, k=5)
        n_ids, n_scores = numpy_idx.search(q, k=5)

        assert np.array_equal(f_ids, n_ids)
        assert np.allclose(f_scores, n_scores, atol=1e-5)


def test_create_vector_index_factory() -> None:
    faiss_idx = create_vector_index(dim=4, backend="faiss")
    assert isinstance(faiss_idx, FaissIndex)

    numpy_idx = create_vector_index(dim=4, backend="numpy")
    assert isinstance(numpy_idx, NumpyIndex)
