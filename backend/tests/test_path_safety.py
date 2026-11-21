from pathlib import Path
import sqlite3
import pytest
from app.db import init_db, insert_image
from app.embedding import Embedder
from app.index import NumpyIndex
from app.search import SearchService


def test_path_traversal_protection(tmp_path: Path) -> None:
    lib_dir = tmp_path / "library"
    lib_dir.mkdir()
    thumbs_dir = tmp_path / "thumbs"
    thumbs_dir.mkdir()
    db_path = tmp_path / "test.db"

    init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Insert malicious image entry attempting path traversal out of library
    malicious_path = "../../Windows/System32/drivers/etc/hosts"
    image_id = insert_image(
        conn=conn,
        content_hash="badhash123",
        path=malicious_path,
        filename="hosts",
        mime="text/plain",
        width=100,
        height=100,
        size_bytes=100,
        mtime=0.0,
    )
    conn.commit()

    class MockEmbedder:
        model_id = "test:model"
        dim = 16

    search_service = SearchService(
        embedder=MockEmbedder(),  # type: ignore
        index=NumpyIndex(dim=16),
        conn=conn,
        library_dir=lib_dir,
        thumbs_dir=thumbs_dir,
    )

    with pytest.raises(PermissionError, match="Access outside library directory is forbidden"):
        search_service.get_file_path(image_id)
