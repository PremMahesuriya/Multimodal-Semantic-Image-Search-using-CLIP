from pathlib import Path
import sqlite3
import numpy as np
from app.db import init_db, insert_embedding, insert_image
from app.index import NumpyIndex
from app.search import SearchService


def test_metadata_filters(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Insert images with distinct metadata:
    # 1. Landscape screenshot (width=1920, height=1080)
    img_land = insert_image(conn, "h_land", "screenshot1.png", "screenshot1.png", "image/png", 1920, 1080, 100, 0.0)
    # 2. Portrait photo (width=800, height=1200) in photos/
    img_port = insert_image(conn, "h_port", "photos/photo1.jpg", "photo1.jpg", "image/jpeg", 800, 1200, 100, 0.0)
    # 3. Square coco image (width=500, height=500) in coco/
    img_sq = insert_image(conn, "h_sq", "coco/001.jpg", "001.jpg", "image/jpeg", 500, 500, 100, 0.0)

    # Identical vectors so all 3 match the query
    v = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    model_id = "test:model"
    for i_id in [img_land, img_port, img_sq]:
        insert_embedding(conn, i_id, model_id, 4, v.tobytes())

    index = NumpyIndex(dim=4)
    index.add(np.array([img_land, img_port, img_sq], dtype=np.int64), np.vstack([v, v, v]))

    class MockEmbedder:
        model_id = "test:model"
        dim = 4
        def encode_text(self, texts: list[str]) -> np.ndarray:
            return np.array([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32)
        def encode_query(self, query: str) -> np.ndarray:
            return np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)

    svc = SearchService(
        embedder=MockEmbedder(),  # type: ignore
        index=index,
        conn=conn,
        library_dir=tmp_path,
        thumbs_dir=tmp_path,
    )

    # 1. Orientation filter: landscape
    res_land = svc.search("test", k=10, orientation="landscape")
    assert len(res_land.results) == 1
    assert res_land.results[0].id == img_land

    # 2. Orientation filter: portrait
    res_port = svc.search("test", k=10, orientation="portrait")
    assert len(res_port.results) == 1
    assert res_port.results[0].id == img_port

    # 3. Orientation filter: square
    res_sq = svc.search("test", k=10, orientation="square")
    assert len(res_sq.results) == 1
    assert res_sq.results[0].id == img_sq

    # 4. Folder filter: coco
    res_coco = svc.search("test", k=10, folder="coco")
    assert len(res_coco.results) == 1
    assert res_coco.results[0].id == img_sq

    # 5. Dimension filter: min_width = 1000
    res_w = svc.search("test", k=10, min_width=1000)
    assert len(res_w.results) == 1
    assert res_w.results[0].id == img_land
