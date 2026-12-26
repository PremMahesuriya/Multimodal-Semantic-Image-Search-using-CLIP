import json
import logging
from pathlib import Path
import sqlite3
from typing import Any
import numpy as np

logger = logging.getLogger("clip_search.db")


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS images (
    id            INTEGER PRIMARY KEY,
    content_hash  TEXT NOT NULL UNIQUE,
    path          TEXT NOT NULL,
    filename      TEXT NOT NULL,
    mime          TEXT NOT NULL,
    width         INTEGER NOT NULL,
    height        INTEGER NOT NULL,
    size_bytes    INTEGER NOT NULL,
    mtime         REAL NOT NULL,
    status        TEXT NOT NULL DEFAULT 'active',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS embeddings (
    image_id   INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    model_id   TEXT NOT NULL,
    dim        INTEGER NOT NULL,
    vector     BLOB NOT NULL,
    PRIMARY KEY (image_id, model_id)
);

CREATE TABLE IF NOT EXISTS ingest_errors (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL,
    error TEXT NOT NULL,
    at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE VIRTUAL TABLE IF NOT EXISTS images_fts USING fts5(
    image_id UNINDEXED,
    ocr_text,
    tokenize = 'porter unicode61'
);

CREATE TABLE IF NOT EXISTS eval_feedback (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    query      TEXT NOT NULL,
    image_id   INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    rating     INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(query, image_id)
);

CREATE INDEX IF NOT EXISTS idx_images_path ON images(path);
CREATE INDEX IF NOT EXISTS idx_embeddings_model ON embeddings(model_id);
CREATE INDEX IF NOT EXISTS idx_feedback_query ON eval_feedback(query);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Create and return a configured SQLite connection."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path) -> None:
    """Initialize the database schema if not already created."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
    logger.info(f"Database initialized at {db_path}")


def get_image_by_hash(conn: sqlite3.Connection, content_hash: str) -> dict[str, Any] | None:
    cursor = conn.execute(
        "SELECT id, content_hash, path, filename, mime, width, height, size_bytes, mtime, status "
        "FROM images WHERE content_hash = ?",
        (content_hash,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def get_image_by_id(conn: sqlite3.Connection, image_id: int) -> dict[str, Any] | None:
    cursor = conn.execute(
        "SELECT id, content_hash, path, filename, mime, width, height, size_bytes, mtime, status "
        "FROM images WHERE id = ?",
        (image_id,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def get_images_by_ids(conn: sqlite3.Connection, image_ids: list[int]) -> dict[int, dict[str, Any]]:
    if not image_ids:
        return {}
    placeholders = ",".join("?" for _ in image_ids)
    cursor = conn.execute(
        f"SELECT id, content_hash, path, filename, mime, width, height, size_bytes, mtime, status "
        f"FROM images WHERE id IN ({placeholders})",
        image_ids,
    )
    return {row["id"]: dict(row) for row in cursor.fetchall()}


def has_embedding(conn: sqlite3.Connection, image_id: int, model_id: str) -> bool:
    cursor = conn.execute(
        "SELECT 1 FROM embeddings WHERE image_id = ? AND model_id = ?",
        (image_id, model_id),
    )
    return cursor.fetchone() is not None


def insert_image(
    conn: sqlite3.Connection,
    content_hash: str,
    path: str,
    filename: str,
    mime: str,
    width: int,
    height: int,
    size_bytes: int,
    mtime: float,
) -> int:
    cursor = conn.execute(
        """
        INSERT INTO images (content_hash, path, filename, mime, width, height, size_bytes, mtime)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(content_hash) DO UPDATE SET
            path = excluded.path,
            filename = excluded.filename,
            mtime = excluded.mtime,
            status = 'active'
        RETURNING id
        """,
        (content_hash, path, filename, mime, width, height, size_bytes, mtime),
    )
    row = cursor.fetchone()
    return int(row[0])


def insert_embedding(
    conn: sqlite3.Connection,
    image_id: int,
    model_id: str,
    dim: int,
    vector_bytes: bytes,
) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO embeddings (image_id, model_id, dim, vector)
        VALUES (?, ?, ?, ?)
        """,
        (image_id, model_id, dim, vector_bytes),
    )


def log_ingest_error(conn: sqlite3.Connection, path: str, error: str) -> None:
    conn.execute(
        "INSERT INTO ingest_errors (path, error) VALUES (?, ?)",
        (path, error),
    )


def load_vectors_for_model(
    conn: sqlite3.Connection,
    model_id: str,
) -> tuple[list[int], list[bytes], int]:
    """Loads all image IDs and vector BLOBs for the active model."""
    cursor = conn.execute(
        """
        SELECT e.image_id, e.dim, e.vector
        FROM embeddings e
        JOIN images i ON e.image_id = i.id
        WHERE e.model_id = ? AND i.status = 'active'
        ORDER BY e.image_id ASC
        """,
        (model_id,),
    )
    rows = cursor.fetchall()
    if not rows:
        return [], [], 0

    dim = rows[0]["dim"]
    ids = [row["image_id"] for row in rows]
    vectors = [row["vector"] for row in rows]
    return ids, vectors, dim


def count_indexed_images(conn: sqlite3.Connection, model_id: str) -> int:
    cursor = conn.execute(
        """
        SELECT COUNT(*)
        FROM embeddings e
        JOIN images i ON e.image_id = i.id
        WHERE e.model_id = ? AND i.status = 'active'
        """,
        (model_id,),
    )
    return int(cursor.fetchone()[0])


def get_vector_for_image(
    conn: sqlite3.Connection, image_id: int, model_id: str
) -> tuple[np.ndarray, int] | None:
    """Retrieves a single image's embedding vector as a normalized float32 array."""
    cursor = conn.execute(
        "SELECT dim, vector FROM embeddings WHERE image_id = ? AND model_id = ?",
        (image_id, model_id),
    )
    row = cursor.fetchone()
    if not row:
        return None
    dim = int(row["dim"])
    vec = np.frombuffer(row["vector"], dtype=np.float32)
    return vec, dim


def get_all_active_images(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Retrieves all active images to check for deleted files during scan."""
    cursor = conn.execute("SELECT id, path, filename FROM images WHERE status = 'active'")
    return [dict(row) for row in cursor.fetchall()]


def get_active_filter_metadata(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Retrieves just the columns needed to evaluate metadata filters for every active image."""
    cursor = conn.execute("SELECT id, path, width, height FROM images WHERE status = 'active'")
    return [dict(row) for row in cursor.fetchall()]


def mark_images_missing(conn: sqlite3.Connection, image_ids: list[int]) -> None:
    """Marks specified images as 'missing'."""
    if not image_ids:
        return
    placeholders = ",".join("?" for _ in image_ids)
    conn.execute(
        f"UPDATE images SET status = 'missing' WHERE id IN ({placeholders})",
        image_ids,
    )


def get_ingest_errors(conn: sqlite3.Connection, limit: int = 100) -> list[dict[str, Any]]:
    """Fetches recent ingestion errors for observation."""
    cursor = conn.execute(
        "SELECT id, path, error, at FROM ingest_errors ORDER BY id DESC LIMIT ?",
        (limit,),
    )
    return [dict(row) for row in cursor.fetchall()]



def insert_ocr_text(conn: sqlite3.Connection, image_id: int, ocr_text: str) -> None:
    """Inserts or updates the extracted OCR text for an image into the FTS5 index.

    Empty text is stored too, so an image without any text is not scanned again on every run.
    """
    conn.execute("DELETE FROM images_fts WHERE image_id = ?", (image_id,))
    conn.execute(
        "INSERT INTO images_fts (image_id, ocr_text) VALUES (?, ?)",
        (image_id, ocr_text.strip()),
    )


def has_ocr_text(conn: sqlite3.Connection, image_id: int) -> bool:
    cursor = conn.execute("SELECT 1 FROM images_fts WHERE image_id = ?", (image_id,))
    return cursor.fetchone() is not None


def get_ocr_text(conn: sqlite3.Connection, image_id: int) -> str | None:
    cursor = conn.execute("SELECT ocr_text FROM images_fts WHERE image_id = ?", (image_id,))
    row = cursor.fetchone()
    return str(row[0]) if row else None


COMMON_STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but",
    "by", "can", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from",
    "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just",
    "me", "more", "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on",
    "once", "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
    "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves",
    "then", "there", "these", "they", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "whom", "why", "with", "would", "you", "your", "yours", "yourself", "yourselves",
}


# Joined with images so files deleted from disk (status 'missing') never match.
OCR_SEARCH_SQL = """
    SELECT f.image_id AS image_id, bm25(images_fts) AS rank
    FROM images_fts f
    JOIN images i ON i.id = f.image_id
    WHERE images_fts MATCH ? AND i.status = 'active'
    ORDER BY rank ASC
    LIMIT ?
"""


def search_ocr_fts(conn: sqlite3.Connection, query: str, limit: int = 50) -> list[tuple[int, float, bool]]:
    """Performs FTS5 BM25 search over extracted text with stopword filtering.

    Returns list of (image_id, bm25_rank_score, has_all_words). Photos with only some of the words
    are returned only when no photo has all of them.
    """
    raw_tokens = [t.strip().replace('"', '') for t in query.split() if t.strip()]
    if not raw_tokens:
        return []

    # Filter out common stop words, unless all tokens are stop words
    filtered_tokens = [t for t in raw_tokens if t.lower() not in COMMON_STOP_WORDS and len(t) >= 2]
    tokens = filtered_tokens if filtered_tokens else raw_tokens

    # For multi-token queries, try AND first for high precision
    if len(tokens) >= 2:
        and_expr = " AND ".join(f'"{t}"*' for t in tokens)
        try:
            cursor = conn.execute(OCR_SEARCH_SQL, (and_expr, limit))
            rows = cursor.fetchall()
            if rows:
                return [(int(row["image_id"]), float(row["rank"]), True) for row in rows]
        except sqlite3.OperationalError:
            pass

    # Fallback to OR for significant individual tokens
    fts_expr = " OR ".join(f'"{t}"*' for t in tokens)

    try:
        cursor = conn.execute(OCR_SEARCH_SQL, (fts_expr, limit))
        return [(int(row["image_id"]), float(row["rank"]), len(tokens) == 1) for row in cursor.fetchall()]
    except sqlite3.OperationalError:
        return []


def record_feedback(conn: sqlite3.Connection, query: str, image_id: int, rating: int) -> None:
    """Inserts or updates relevance feedback (+1 relevant, -1 not relevant, 0 removes the rating)."""
    normalized_query = query.strip()
    if rating == 0:
        conn.execute(
            "DELETE FROM eval_feedback WHERE query = ? AND image_id = ?",
            (normalized_query, image_id),
        )
        return
    conn.execute(
        """
        INSERT INTO eval_feedback (query, image_id, rating, created_at)
        VALUES (?, ?, ?, datetime('now'))
        ON CONFLICT(query, image_id) DO UPDATE SET
            rating = excluded.rating,
            created_at = excluded.created_at
        """,
        (normalized_query, image_id, rating),
    )


def get_feedback_for_query(conn: sqlite3.Connection, query: str) -> dict[int, int]:
    """Retrieves user feedback ratings for a query as {image_id: rating}."""
    normalized_query = query.strip()
    cursor = conn.execute(
        "SELECT image_id, rating FROM eval_feedback WHERE query = ?",
        (normalized_query,),
    )
    return {int(row["image_id"]): int(row["rating"]) for row in cursor.fetchall()}


def get_feedback_stats(conn: sqlite3.Connection) -> dict[str, int]:
    """Returns summary statistics of user ratings recorded so far."""
    cursor = conn.execute(
        """
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN rating > 0 THEN 1 ELSE 0 END) as positive,
            SUM(CASE WHEN rating < 0 THEN 1 ELSE 0 END) as negative,
            COUNT(DISTINCT query) as unique_queries
        FROM eval_feedback
        """
    )
    row = cursor.fetchone()
    if not row:
        return {"total": 0, "positive": 0, "negative": 0, "unique_queries": 0}
    return {
        "total": int(row["total"] or 0),
        "positive": int(row["positive"] or 0),
        "negative": int(row["negative"] or 0),
        "unique_queries": int(row["unique_queries"] or 0),
    }


def export_feedback_to_eval_set(conn: sqlite3.Connection, target_path: Path) -> int:
    """Merges all positive user feedback into the ground-truth evaluation queries JSON file."""
    # Find all positive feedback pairs
    cursor = conn.execute(
        """
        SELECT f.query, i.path
        FROM eval_feedback f
        JOIN images i ON f.image_id = i.id
        WHERE f.rating > 0 AND i.status = 'active'
        ORDER BY f.query ASC
        """
    )
    rows = cursor.fetchall()
    if not rows:
        return 0

    feedback_map: dict[str, set[str]] = {}
    for r in rows:
        q = r["query"].strip()
        p = Path(r["path"]).as_posix()
        feedback_map.setdefault(q, set()).add(p)

    existing_data: list[dict[str, Any]] = []
    if target_path.exists():
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
        except Exception:
            existing_data = []

    # Merge into the existing entries, keeping their other fields. A new rating replaces an old "wrong" judgment.
    by_query = {item["query"].strip().lower(): item for item in existing_data}
    for q_text, paths in feedback_map.items():
        item = by_query.get(q_text.lower())
        if item is None:
            item = {"query": q_text, "relevant": []}
            by_query[q_text.lower()] = item
            existing_data.append(item)
        item["relevant"] = sorted(set(item.get("relevant", [])) | paths)
        if "not_relevant" in item:
            item["not_relevant"] = [path for path in item["not_relevant"] if path not in paths]

    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(existing_data, f, indent=2)

    return len(feedback_map)


