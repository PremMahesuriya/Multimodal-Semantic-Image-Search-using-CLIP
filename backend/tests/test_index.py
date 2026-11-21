import numpy as np
import pytest
from app.index import NumpyIndex


def test_numpy_index_search_correctness() -> None:
    dim = 64
    num_vecs = 100
    np.random.seed(42)

    # Generate random L2-normalized vectors
    raw_vecs = np.random.randn(num_vecs, dim).astype(np.float32)
    norms = np.linalg.norm(raw_vecs, axis=1, keepdims=True)
    vectors = raw_vecs / norms
    ids = np.arange(1, num_vecs + 1, dtype=np.int64)

    index = NumpyIndex(dim=dim)
    index.add(ids, vectors)

    assert len(index) == num_vecs

    # Generate random query vector
    raw_q = np.random.randn(dim).astype(np.float32)
    qvec = raw_q / np.linalg.norm(raw_q)

    # Brute-force reference
    ref_scores = vectors @ qvec
    ref_top_k_indices = np.argsort(-ref_scores)[:10]
    expected_ids = ids[ref_top_k_indices]
    expected_scores = ref_scores[ref_top_k_indices]

    retrieved_ids, retrieved_scores = index.search(qvec, k=10)

    np.testing.assert_array_equal(retrieved_ids, expected_ids)
    np.testing.assert_allclose(retrieved_scores, expected_scores, rtol=1e-5)


def test_numpy_index_add_remove() -> None:
    dim = 16
    index = NumpyIndex(dim=dim)

    ids = np.array([1, 2, 3], dtype=np.int64)
    vecs = np.ones((3, dim), dtype=np.float32)
    index.add(ids, vecs)
    assert len(index) == 3

    # Remove single ID
    index.remove(np.array([2], dtype=np.int64))
    assert len(index) == 2

    # Search should only return remaining IDs
    qvec = np.ones(dim, dtype=np.float32)
    res_ids, _ = index.search(qvec, k=5)
    assert 2 not in res_ids
    assert set(res_ids) == {1, 3}


def test_numpy_index_empty() -> None:
    dim = 8
    index = NumpyIndex(dim=dim)
    qvec = np.zeros(dim, dtype=np.float32)
    ids, scores = index.search(qvec, k=5)
    assert len(ids) == 0
    assert len(scores) == 0
