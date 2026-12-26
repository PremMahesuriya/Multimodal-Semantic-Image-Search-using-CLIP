import json
from pathlib import Path
import sqlite3
import pytest
from fastapi.testclient import TestClient

from app.db import export_feedback_to_eval_set, init_db, insert_image
from app.main import create_app


@pytest.fixture
def test_client_and_db(tmp_path: Path):
    db_path = tmp_path / "test_feedback.db"
    init_db(db_path)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row

    # Insert a dummy image
    img_id = insert_image(
        conn,
        content_hash="hash123",
        path="photos/test.jpg",
        filename="test.jpg",
        mime="image/jpeg",
        width=800,
        height=600,
        size_bytes=1000,
        mtime=123456.0,
    )
    conn.commit()

    app = create_app()
    app.state.db_conn = conn

    client = TestClient(app)
    return client, conn, img_id, tmp_path


def test_feedback_submit_get_and_export(test_client_and_db, monkeypatch):
    client, conn, img_id, tmp_path = test_client_and_db
    # Export to a temporary file, never into the real ground truth in eval/queries.json
    export_path = tmp_path / "queries.json"
    monkeypatch.setattr("app.routes.feedback.EVAL_QUERIES_PATH", export_path)

    # 1. Submit positive feedback
    resp = client.post(
        "/api/feedback",
        json={"query": "red sports car", "image_id": img_id, "rating": 1},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["rating"] == 1

    # 2. Get feedback for query
    get_resp = client.get("/api/feedback", params={"query": "red sports car"})
    assert get_resp.status_code == 200
    ratings = get_resp.json()
    assert str(img_id) in ratings or img_id in ratings
    assert ratings[str(img_id)] == 1

    # 3. Get feedback stats
    stats_resp = client.get("/api/feedback/stats")
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total"] == 1
    assert stats["positive"] == 1
    assert stats["negative"] == 0
    assert stats["unique_queries"] == 1

    # 4. Export feedback
    export_resp = client.post("/api/feedback/export")
    assert export_resp.status_code == 200
    export_data = export_resp.json()
    assert export_data["status"] == "ok"
    assert export_data["exported_queries"] == 1
    assert json.loads(export_path.read_text(encoding="utf-8")) == [
        {"query": "red sports car", "relevant": ["photos/test.jpg"]}
    ]

    # 5. Rating 0 removes the feedback instead of storing an empty rating
    client.post("/api/feedback", json={"query": "red sports car", "image_id": img_id, "rating": 0})
    assert client.get("/api/feedback/stats").json()["total"] == 0


def test_feedback_unknown_image_is_404(test_client_and_db):
    client, *_ = test_client_and_db
    resp = client.post("/api/feedback", json={"query": "cat", "image_id": 99999, "rating": 1})
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "IMAGE_NOT_FOUND"


def test_export_keeps_existing_judgments(tmp_path: Path) -> None:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE images (id INTEGER, path TEXT, status TEXT);
        CREATE TABLE eval_feedback (query TEXT, image_id INTEGER, rating INTEGER);
        INSERT INTO images VALUES (1, 'photos/a.jpg', 'active'), (2, 'photos/b.jpg', 'active');
        INSERT INTO eval_feedback VALUES ('Red car', 1, 1), ('new query', 2, 1);
        """
    )
    target = tmp_path / "queries.json"
    target.write_text(json.dumps([
        {"query": "red car", "type": "photo", "relevant": ["photos/c.jpg"], "not_relevant": ["photos/a.jpg", "photos/b.jpg"]}
    ]))
    assert export_feedback_to_eval_set(conn, target) == 2
    assert json.loads(target.read_text()) == [
        {"query": "red car", "type": "photo", "relevant": ["photos/a.jpg", "photos/c.jpg"], "not_relevant": ["photos/b.jpg"]},
        {"query": "new query", "relevant": ["photos/b.jpg"]},
    ]
