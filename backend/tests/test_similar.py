from pathlib import Path
import sqlite3
import numpy as np
import pytest
from app.db import init_db, insert_embedding, insert_image
from app.index import NumpyIndex
from app.search import SearchService


def test_similar_search_and_mmr(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Create dummy images
    img1 = insert_image(conn, "hash1", "img1.jpg", "img1.jpg", "image/jpeg", 100, 100, 10, 0.0)
    img2 = insert_image(conn, "hash2", "img2.jpg", "img2.jpg", "image/jpeg", 100, 100, 10, 0.0)
    img3 = insert_image(conn, "hash3", "img3.jpg", "img3.jpg", "image/jpeg", 100, 100, 10, 0.0)

    # Normalized 4D vectors
    v1 = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    # v2 is very similar to v1 (cosine = 0.96) -> near duplicate
    v2 = np.array([0.96, 0.28, 0.0, 0.0], dtype=np.float32)
    v2 /= np.linalg.norm(v2)
    # v3 is orthogonal / diverse
    v3 = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    model_id = "test:model"
    dim = 4
    for i_id, vec in [(img1, v1), (img2, v2), (img3, v3)]:
        insert_embedding(conn, i_id, model_id, dim, vec.tobytes())

    index = NumpyIndex(dim=dim)
    index.add(np.array([img1, img2, img3], dtype=np.int64), np.vstack([v1, v2, v3]))

    class MockEmbedder:
        model_id = "test:model"
        dim = 4

    search_svc = SearchService(
        embedder=MockEmbedder(),  # type: ignore
        index=index,
        conn=conn,
        library_dir=tmp_path,
        thumbs_dir=tmp_path,
    )

    # Standard similar search for img1
    res = search_svc.search_similar(image_id=img1, k=10, mmr=False)
    # img1 itself must NOT be in the results
    result_ids = [r.id for r in res.results]
    assert img1 not in result_ids
    assert img2 in result_ids
    assert img3 in result_ids

    # With MMR (duplicate_threshold suppresses near duplicate img2 if threshold exceeded)
    res_mmr = search_svc.search_similar(image_id=img1, k=10, mmr=True)
    assert img1 not in [r.id for r in res_mmr.results]

    # Non-existent image raises FileNotFoundError
    with pytest.raises(FileNotFoundError):
        search_svc.search_similar(image_id=99999, k=5)
