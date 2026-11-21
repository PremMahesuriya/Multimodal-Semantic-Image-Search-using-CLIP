from pathlib import Path
import sqlite3
import numpy as np
from PIL import Image
import pytest
from app.db import init_db, insert_image, get_image_by_id
from app.index import NumpyIndex
from app.ingest import IngestService


def test_incremental_deletion_and_mutex(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    thumbs_dir = tmp_path / "thumbs"
    thumbs_dir.mkdir()
    db_path = tmp_path / "test.db"

    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Create dummy image file on disk
    f1 = lib_dir / "keep.png"
    Image.new("RGB", (20, 20), color="blue").save(f1)
    f2 = lib_dir / "delete_me.png"
    Image.new("RGB", (20, 20), color="red").save(f2)

    class MockEmbedder:
        model_id = "test:model"
        dim = 8

        def encode_images(self, images: list[Image.Image]) -> np.ndarray:
            return np.ones((len(images), 8), dtype=np.float32)

    index = NumpyIndex(dim=8)
    ingest_svc = IngestService(
        embedder=MockEmbedder(),  # type: ignore
        index=index,
        conn=conn,
        library_dir=lib_dir,
        thumbs_dir=thumbs_dir,
        batch_size=4,
    )

    # Initial ingestion of both files
    res = ingest_svc.ingest_folder(lib_dir)
    assert res["scanned"] == 2
    assert res["embedded"] == 2
    assert len(index) == 2

    # Now simulate deleting f2 from disk
    f2.unlink()
    assert not f2.exists()

    # Re-run incremental ingestion
    res2 = ingest_svc.ingest_folder(lib_dir)
    assert res2["scanned"] == 1
    # keep.png was skipped because it's already embedded
    assert res2["skipped"] == 1

    # Check status of deleted image in DB
    cursor = conn.execute("SELECT id, status FROM images WHERE filename = 'delete_me.png'")
    row = cursor.fetchone()
    assert row["status"] == "missing"

    # Index in memory should also have removed the deleted image
    assert len(index) == 1

    # Test status endpoint model
    status = ingest_svc.get_status()
    assert status.state == "idle"

    # Test mutex locking
    ingest_svc._mutex.acquire()
    with pytest.raises(RuntimeError, match="An ingestion job is already running"):
        ingest_svc.start_background_job(lib_dir)
    ingest_svc._mutex.release()
