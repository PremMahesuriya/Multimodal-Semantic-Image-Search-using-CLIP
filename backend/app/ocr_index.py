import argparse
import logging
from pathlib import Path
import sqlite3
import time

from app.config import settings
from app.db import get_connection, has_ocr_text, insert_ocr_text
from app.ocr import OcrEngine

logger = logging.getLogger("clip_search.ocr_index")


def index_ocr_for_library(limit: int | None = None, folder: str | None = None) -> None:
    """Iterates through all active images in SQLite, runs OCR, and stores in FTS5."""
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    conn = get_connection(settings.db_path)
    ocr_engine = OcrEngine(languages=["en"], use_gpu=(settings.DEVICE == "cuda"))

    cursor = conn.execute("SELECT id, path, filename FROM images WHERE status = 'active' ORDER BY id ASC")
    rows = cursor.fetchall()
    if folder:
        prefix = folder.strip("/\\") + "/"
        rows = [row for row in rows if row["path"].startswith(prefix)]
    total = len(rows)
    logger.info(f"Checking OCR status for {total} images...")

    processed = 0
    skipped = 0
    failed = 0
    start_time = time.perf_counter()

    for row in rows:
        image_id = row["id"]
        rel_path = row["path"]

        if has_ocr_text(conn, image_id):
            skipped += 1
            continue

        resolved_path = (settings.LIBRARY_DIR / rel_path).resolve()
        if not resolved_path.exists():
            # Check if rel_path was stored as filename directly
            resolved_path = (settings.LIBRARY_DIR / row["filename"]).resolve()

        if not resolved_path.exists():
            logger.warning(f"File not found on disk for image {image_id}: {resolved_path}")
            failed += 1
            continue

        try:
            text = ocr_engine.extract_text(resolved_path)
            with conn:
                insert_ocr_text(conn, image_id, text)
            processed += 1
            if processed % 25 == 0:
                logger.info(f"OCR progress: {processed} images processed ({skipped} skipped)...")

            if limit and processed >= limit:
                break
        except Exception as e:
            logger.error(f"OCR error on image {image_id} ({rel_path}): {e}")
            failed += 1

    duration = time.perf_counter() - start_time
    logger.info(
        f"OCR indexing complete in {duration:.1f}s! "
        f"Processed: {processed}, Skipped (already had OCR): {skipped}, Failed: {failed}."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and index OCR text for images in SQLite FTS5")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of images to process in this run")
    parser.add_argument("--folder", type=str, default=None, help="Only this folder of the library, e.g. uploads")
    args = parser.parse_args()

    index_ocr_for_library(limit=args.limit, folder=args.folder)


if __name__ == "__main__":
    main()
