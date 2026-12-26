"""Regression tests for bugs found in the December 2026 project review."""
import io
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import config, ocr_index
from app.config import settings
from app.db import get_connection, init_db, insert_embedding, insert_image, insert_ocr_text, search_ocr_fts
from app.index import FaissIndex, NumpyIndex
from app.ingest import IngestService
from app.main import create_app
from app.ocr import OcrEngine
from app.search import SearchService

MODEL_ID = "test:model"
DIM = 8


class FakeEmbedder:
    model_id = MODEL_ID
    dim = DIM

    def encode_images(self, images: list[Image.Image]) -> np.ndarray:
        if any(img.size == (77, 77) for img in images):
            raise RuntimeError("cannot embed this image")
        return np.vstack([self._vector(img.getpixel((0, 0))[0]) for img in images])

    def encode_query(self, query: str) -> np.ndarray:
        return self._vector(0)

    @staticmethod
    def _vector(seed: int) -> np.ndarray:
        v = np.random.default_rng(seed).normal(size=DIM).astype(np.float32)
        return v / np.linalg.norm(v)


def image_bytes(shade: int, size: tuple[int, int] = (40, 30), fmt: str = "PNG", exif: int | None = None) -> bytes:
    buf = io.BytesIO()
    options = {}
    if exif:
        tags = Image.Exif()
        tags[0x0112] = exif
        options["exif"] = tags.tobytes()
    Image.new("RGB", size, (shade, 0, 0)).save(buf, fmt, **options)
    return buf.getvalue()


@pytest.fixture
def env(tmp_path: Path, monkeypatch):
    library = tmp_path / "library"
    library.mkdir()
    monkeypatch.setattr(settings, "LIBRARY_DIR", library)
    monkeypatch.setattr(settings, "DATA_DIR", tmp_path)
    init_db(settings.db_path)
    conn = get_connection(settings.db_path)
    embedder, index = FakeEmbedder(), FaissIndex(dim=DIM)
    app = create_app()
    app.state.embedder = embedder
    app.state.index = index
    app.state.db_conn = conn
    app.state.search_service = SearchService(embedder, index, conn, library, settings.thumbs_dir)
    app.state.ingest_service = IngestService(embedder, index, conn, library, settings.thumbs_dir, batch_size=2)
    yield TestClient(app), app.state, library
    conn.close()


def upload(client: TestClient, name: str, content: bytes, content_type: str = "image/png"):
    return client.post("/api/upload", files=[("files", (name, content, content_type))])


def test_upload_works_while_library_is_empty(env) -> None:
    client, state, _ = env
    assert len(state.index) == 0
    resp = upload(client, "first.png", image_bytes(1))
    assert resp.status_code == 201
    assert resp.json()["uploaded"] == 1
    assert len(state.index) == 1


def test_upload_rejects_corrupt_files_and_duplicates(env) -> None:
    client, _, library = env
    assert upload(client, "bad.png", b"not an image").json()["skipped"] == 1
    assert not (library / "uploads" / "bad.png").exists()

    upload(client, "a.png", image_bytes(1))
    assert upload(client, "a_copy.png", image_bytes(1)).json()["skipped"] == 1
    assert not (library / "uploads" / "a_copy.png").exists()


def test_upload_never_overwrites_a_different_image_with_the_same_name(env) -> None:
    client, _, library = env
    for shade in (1, 2, 3):
        assert upload(client, "IMG_0001.png", image_bytes(shade)).json()["uploaded"] == 1
    assert len(list((library / "uploads").iterdir())) == 3


def test_upload_ignores_client_content_type(env) -> None:
    client, _, _ = env
    image_id = upload(client, "x.png", image_bytes(1), "text/html").json()["images"][0]["id"]
    assert client.get(f"/api/images/{image_id}/file").headers["content-type"] == "image/png"


def test_deleted_then_restored_image_returns_to_index(env) -> None:
    _, state, library = env
    photo = library / "a.png"
    photo.write_bytes(image_bytes(1))
    state.ingest_service.ingest_folder()
    photo.unlink()
    state.ingest_service.ingest_folder()
    assert len(state.index) == 0
    photo.write_bytes(image_bytes(1))
    state.ingest_service.ingest_folder()
    assert len(state.index) == 1


def test_one_bad_image_does_not_block_the_rest(env) -> None:
    _, state, library = env
    (library / "0_bad.png").write_bytes(image_bytes(9, size=(77, 77)))
    for i in range(5):
        (library / f"good{i}.png").write_bytes(image_bytes(i))
    stats = state.ingest_service.ingest_folder()
    assert (stats["embedded"], stats["failed"]) == (5, 1)
    assert state.ingest_service.get_status().total == 6


def test_exif_rotated_photo_is_stored_as_portrait(env) -> None:
    _, state, library = env
    (library / "phone.jpg").write_bytes(image_bytes(1, size=(400, 300), fmt="JPEG", exif=6))
    state.ingest_service.ingest_folder()
    row = state.db_conn.execute("SELECT width, height FROM images").fetchone()
    assert tuple(row) == (300, 400)


def test_folder_outside_library_is_refused(env, tmp_path: Path) -> None:
    _, state, _ = env
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    with pytest.raises(ValueError, match="outside the image library"):
        state.ingest_service.ingest_folder(outside)


def test_ocr_search_finds_active_but_not_missing_images(env) -> None:
    _, state, _ = env
    conn = state.db_conn
    ids = [insert_image(conn, f"h{i}", f"{i}.png", f"{i}.png", "image/png", 9, 9, 1, 0.0) for i in range(2)]
    for image_id in ids:
        insert_ocr_text(conn, image_id, "invoice total")
    conn.execute("UPDATE images SET status = 'missing' WHERE id = ?", (ids[1],))
    assert [hit[0] for hit in search_ocr_fts(conn, "invoice")] == [ids[0]]
    assert [hit[0] for hit in search_ocr_fts(conn, "invoice total")] == [ids[0]]


@pytest.mark.parametrize("path", ["search", "similar"])
def test_filter_finds_matches_ranked_below_the_global_top(env, path: str) -> None:
    """A small folder must be searched fully, not only where it reaches the global top 100."""
    client, state, _ = env
    conn = state.db_conn
    query = state.embedder.encode_query("x")
    ids = []
    for i in range(305):
        folder = "uploads" if i >= 300 else "coco"
        ids.append(insert_image(conn, f"h{i}", f"{folder}/{i}.png", f"{i}.png", "image/png", 9, 9, 1, 0.0))
        insert_embedding(conn, ids[-1], MODEL_ID, DIM, (query if i < 300 else -query).tobytes())
    state.index.add(np.array(ids), np.vstack([query] * 300 + [-query] * 5))

    if path == "search":
        resp = client.get("/api/search", params={"q": "x", "folder": "uploads"})
    else:
        resp = client.post("/api/search/similar", json={"image_id": ids[0], "folder": "uploads"})
    assert {r["id"] for r in resp.json()["results"]} == set(ids[300:])


def test_folders_lists_real_collections_with_counts(env) -> None:
    client, state, _ = env
    for i, path in enumerate(["coco/1.png", "coco/2.png", "trips/a.png"]):
        insert_image(state.db_conn, f"h{i}", path, "x.png", "image/png", 9, 9, 1, 0.0)
    assert client.get("/api/folders").json() == [
        {"name": "coco", "count": 2},
        {"name": "trips", "count": 1},
    ]


def test_mmr_drops_near_duplicates_in_small_library(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    init_db(db)
    conn = get_connection(db)
    ids = [insert_image(conn, f"h{i}", f"{i}.png", f"{i}.png", "image/png", 9, 9, 1, 0.0) for i in range(4)]
    vectors = np.eye(DIM, dtype=np.float32)[[0, 1, 1, 2]]
    index = NumpyIndex(dim=DIM)
    index.add(np.array(ids), vectors)
    service = SearchService(FakeEmbedder(), index, conn, tmp_path, tmp_path)
    assert len(service.search_similar(ids[0], mmr=False).results) == 3
    assert len(service.search_similar(ids[0], mmr=True).results) == 2
    conn.close()


def test_errors_and_cors(env) -> None:
    client, _, _ = env
    assert client.get("/api/images/999/file").json()["error"]["code"] == "NOT_FOUND"
    bad = client.get("/api/search", params={"q": "x", "orientation": "banana"})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "VALIDATION_ERROR"

    evil = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in evil.headers
    own = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert own.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_blank_search_is_rejected(env) -> None:
    client, _, _ = env
    res = client.get("/api/search", params={"q": "   "})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_ocr_reads_images_in_folders_with_non_ascii_names(tmp_path: Path) -> None:
    folder = tmp_path / "Tài liệu"
    folder.mkdir()
    (folder / "shot.png").write_bytes(image_bytes(200))

    class FakeReader:
        def readtext(self, image, **_):
            assert isinstance(image, np.ndarray), "OpenCV cannot open this path, so pixels must be passed"
            assert image[0, 0].tolist() == [0, 0, 200]  # BGR
            return ["hello", "world"]

    engine = OcrEngine.__new__(OcrEngine)
    engine.reader = FakeReader()
    assert engine.extract_text(folder / "shot.png") == "hello world"


def test_ocr_failure_is_not_recorded_as_an_image_without_text(env, monkeypatch) -> None:
    client, state, library = env
    for name, shade in (("text.png", 10), ("blank.png", 20), ("broken.png", 30)):
        upload(client, name, image_bytes(shade))
    calls: list[str] = []

    class FakeEngine:
        def __init__(self, **_) -> None: ...

        def extract_text(self, path: Path) -> str:
            calls.append(path.name)
            if path.name == "broken.png":
                raise OSError("unreadable")
            return "invoice" if path.name == "text.png" else ""

    monkeypatch.setattr(ocr_index, "OcrEngine", FakeEngine)
    ocr_index.index_ocr_for_library(folder="uploads")
    assert sorted(calls) == ["blank.png", "broken.png", "text.png"]
    assert len(search_ocr_fts(state.db_conn, "invoice")) == 1

    calls.clear()
    ocr_index.index_ocr_for_library(folder="uploads")
    assert calls == ["broken.png"]  # only the failure is tried again

    calls.clear()
    ocr_index.index_ocr_for_library(folder="photos")
    assert calls == []


def test_relative_paths_do_not_depend_on_the_start_folder(tmp_path: Path, monkeypatch) -> None:
    before = config.Settings(LIBRARY_DIR="./data/library").LIBRARY_DIR
    monkeypatch.chdir(tmp_path)
    after = config.Settings(LIBRARY_DIR="./data/library").LIBRARY_DIR
    assert before == after
    assert before.is_absolute() and tmp_path not in before.parents

    (tmp_path / ".env").write_text("LIBRARY_DIR=./photos\n", encoding="utf-8")
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / ".env")
    assert config.Settings(_env_file=tmp_path / ".env").LIBRARY_DIR == (tmp_path / "photos").resolve()


def test_text_matches_rank_by_how_many_words_they_have(tmp_path: Path) -> None:
    class FakeEmbedder:
        model_id = "fake:v1"

        def encode_text(self, texts: list[str]) -> np.ndarray:
            return np.array([[1.0, 0.0]], dtype=np.float32)

    init_db(tmp_path / "app.db")
    conn = get_connection(tmp_path / "app.db")
    index = NumpyIndex(dim=2)
    # 150 photos the image model prefers, so the screenshot can only be found by its text
    for i in range(151):
        image_id = insert_image(conn, f"h{i}", f"{i}.png", f"{i}.png", "image/png", 9, 9, 1, 0.0)
        angle = 1.5 if i == 150 else i / 1000
        index.add(np.array([image_id]), np.array([[np.cos(angle), np.sin(angle)]], dtype=np.float32))
    insert_ocr_text(conn, image_id, "DHCP server configuration page")
    service = SearchService(FakeEmbedder(), index, conn, tmp_path, tmp_path)

    def position(query: str) -> int | None:
        ids = [r.id for r in service.search(query, k=10).results]
        return ids.index(image_id) if image_id in ids else None

    assert position("dhcp server configuration") == 1  # every word: right after the best image match
    assert position("server in a room") is None  # one word out of two: not above good image matches
