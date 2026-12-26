"""Measures search quality on eval/queries.json.

Run from the backend folder:
    python -m eval.run_eval                 # the method the app uses
    python -m eval.run_eval --compare       # app against simpler methods
    python -m eval.run_eval --compare --save  # also add the results to docs/eval-results.md

Every query lists the photos judged correct ("relevant") and the ones judged wrong ("not_relevant").
    Hit@k   share of queries with at least one correct photo in the first k results
    MRR     average of 1 / rank of the first correct photo (0 if none in the first 10)
    P@10    share of the first 10 results that are correct; for a query with fewer than
            10 correct photos, the share of those that were found
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging
from pathlib import Path
import sqlite3
import sys
import time
from unittest.mock import patch

import numpy as np

from app.config import settings
from app.db import get_connection, load_vectors_for_model
from app.embedding import Embedder
from app.index import NumpyIndex
from app.search import SearchService
from app.thumbs import decode_image_safe

logger = logging.getLogger("clip_search.eval")

QUERIES_FILE = Path(__file__).resolve().parent / "queries.json"
REPORT_FILE = Path(__file__).resolve().parent.parent.parent / "docs" / "eval-results.md"
TOP_K = 10
OTHER_MODEL = ("ViT-B-16", "openai")  # what --compare measures the app's model against


@dataclass
class QueryResult:
    query: str
    type: str
    first_rank: int | None
    precision: float
    unjudged: int
    ms: float
    top: str | None


@dataclass
class Evaluation:
    name: str
    results: list[QueryResult] = field(default_factory=list)

    def of_type(self, kind: str | None) -> list[QueryResult]:
        return [r for r in self.results if kind is None or r.type == kind]


def score_query(item: dict, retrieved: list[str], ms: float) -> QueryResult:
    """Scores one ranked list of library paths against the judgments of a query."""
    relevant = set(item["relevant"])
    judged = relevant | set(item.get("not_relevant", []))
    top = retrieved[:TOP_K]
    first = next((rank for rank, path in enumerate(top, start=1) if path in relevant), None)
    found = sum(path in relevant for path in top)
    return QueryResult(
        query=item["query"],
        type=item.get("type", "photo"),
        first_rank=first,
        precision=found / min(TOP_K, len(relevant)) if relevant else 0.0,
        unjudged=sum(path not in judged for path in top),
        ms=ms,
        top=top[0] if top else None,
    )


def metrics(results: list[QueryResult]) -> dict[str, float]:
    ranks = [r.first_rank for r in results]
    n = max(1, len(ranks))
    return {
        "hit@1": sum(r == 1 for r in ranks) / n,
        "hit@5": sum(r is not None and r <= 5 for r in ranks) / n,
        "hit@10": sum(r is not None for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
        "p@10": sum(r.precision for r in results) / n,
    }


def confidence_interval(results: list[QueryResult], metric: str) -> tuple[float, float]:
    """95% bootstrap interval: how far the number could move with a different set of queries."""
    rng = np.random.default_rng(0)
    samples = [
        metrics([results[i] for i in rng.integers(0, len(results), len(results))])[metric] for _ in range(1000)
    ]
    low, high = np.percentile(samples, [2.5, 97.5])
    return float(low), float(high)


def load_or_encode_vectors(conn: sqlite3.Connection, embedder: Embedder) -> tuple[np.ndarray, np.ndarray]:
    """Uses the vectors in the app's database; a model the library isn't indexed with is encoded once and cached."""
    rows = conn.execute("SELECT id, path FROM images WHERE status = 'active' ORDER BY id").fetchall()
    stored_ids, blobs, dim = load_vectors_for_model(conn, embedder.model_id)
    if embedder.model_id == settings.model_id or len(stored_ids) == len(rows):
        vectors = np.frombuffer(b"".join(blobs), np.float32).reshape(len(stored_ids), dim or embedder.dim)
        return np.array(stored_ids, dtype=np.int64), vectors

    ids = np.array([row["id"] for row in rows], dtype=np.int64)
    cache = settings.DATA_DIR / "eval_vectors" / f"{embedder.model_id.replace(':', '_')}.npz"
    if cache.exists():
        saved = np.load(cache)
        if np.array_equal(saved["ids"], ids):
            return ids, saved["vectors"]

    print(f"Encoding {len(rows)} photos with {embedder.model_id} (only needed once, takes several minutes)...")

    def load(row: sqlite3.Row):
        image = decode_image_safe(settings.LIBRARY_DIR / row["path"]).convert("RGB")
        image.thumbnail((1200, 1200))
        return image

    batches = []
    with ThreadPoolExecutor(8) as pool:
        for start in range(0, len(rows), 64):
            batches.append(embedder.encode_images(list(pool.map(load, rows[start : start + 64]))))
    vectors = np.vstack(batches)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, ids=ids, vectors=vectors)
    return ids, vectors


def evaluate(
    name: str, queries: list[dict], conn: sqlite3.Connection, embedder: Embedder, use_text: bool = True
) -> Evaluation:
    """Runs every query through the app's own search code."""
    ids, vectors = load_or_encode_vectors(conn, embedder)
    if not len(ids):
        raise RuntimeError("No photos are indexed yet. Run python -m app.ingest first.")
    index = NumpyIndex(dim=embedder.dim)
    index.add(ids, vectors)
    service = SearchService(embedder, index, conn, settings.LIBRARY_DIR, settings.thumbs_dir)
    paths = {row["id"]: row["path"] for row in conn.execute("SELECT id, path FROM images")}

    evaluation = Evaluation(name)
    with patch("app.search.search_ocr_fts", return_value=[]) if not use_text else _nothing():
        for _ in range(5):
            service.search("warm up", k=TOP_K)  # the first searches are slow while the GPU starts
        for item in queries:
            start = time.perf_counter()
            response = service.search(item["query"], k=TOP_K)
            ms = (time.perf_counter() - start) * 1000
            evaluation.results.append(score_query(item, [paths[r.id] for r in response.results], ms))
    return evaluation


class _nothing:
    def __enter__(self): ...

    def __exit__(self, *_): ...


def report(evaluations: list[Evaluation]) -> str:
    """Builds the results as Markdown tables."""
    lines = []
    for kind, title in ((None, "All queries"), ("photo", "Photo queries"), ("screenshot", "Screenshot text queries")):
        if not (count := len(evaluations[0].of_type(kind))):
            continue
        lines += [
            f"**{title} ({count})**", "",
            "| Method | Hit@1 | Hit@5 | Hit@10 | MRR | P@10 |", "|---|:---:|:---:|:---:|:---:|:---:|",
        ]
        for e in evaluations:
            m = metrics(e.of_type(kind))
            lines.append(f"| {e.name} | " + " | ".join(f"{m[k]:.2f}" for k in ("hit@1", "hit@5", "hit@10", "mrr", "p@10")) + " |")
        lines.append("")
    lines += ["| Method | Hit@1, 95% range | MRR, 95% range | Median ms | p95 ms | Unjudged results |", "|---|:---:|:---:|:---:|:---:|:---:|"]
    for e in evaluations:
        hit, mrr = (confidence_interval(e.results, m) for m in ("hit@1", "mrr"))
        ms = [r.ms for r in e.results]
        lines.append(
            f"| {e.name} | {hit[0]:.2f} to {hit[1]:.2f} | {mrr[0]:.2f} to {mrr[1]:.2f} | "
            f"{np.median(ms):.1f} | {np.percentile(ms, 95):.1f} | {sum(r.unjudged for r in e.results)} |"
        )
    return "\n".join(lines)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Measure search quality on the judged queries")
    parser.add_argument("--queries", type=Path, default=QUERIES_FILE)
    parser.add_argument("--compare", action="store_true", help="Also measure image-only search and another model")
    parser.add_argument("--save", action="store_true", help="Add the results to docs/eval-results.md")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)

    queries = json.loads(args.queries.read_text(encoding="utf-8"))
    conn = get_connection(settings.db_path)
    embedder = Embedder(settings.MODEL_NAME, settings.PRETRAINED, device=settings.DEVICE)
    app_name = f"{settings.MODEL_NAME} + text (the app)"
    evaluations = [evaluate(app_name, queries, conn, embedder)]
    if args.compare:
        evaluations.insert(0, evaluate(f"{settings.MODEL_NAME}, image only", queries, conn, embedder, use_text=False))
        other = Embedder(*OTHER_MODEL, device=settings.DEVICE)
        evaluations.insert(0, evaluate(f"{OTHER_MODEL[0]} + text", queries, conn, other))
        evaluations.insert(0, evaluate(f"{OTHER_MODEL[0]}, image only", queries, conn, other, use_text=False))

    tables = report(evaluations)
    photos = conn.execute("SELECT count(*) FROM images WHERE status = 'active'").fetchone()[0]
    print(f"\n{len(queries)} queries on {photos:,} photos, {settings.DEVICE}\n\n{tables}\n")
    misses = [r for r in evaluations[-1].results if r.first_rank != 1]
    print("Queries where the app's first result is wrong:")
    for r in sorted(misses, key=lambda r: -(r.first_rank or 99)):
        print(f"  {r.query!r}: first correct at {r.first_rank or 'none in top 10'}, first result {r.top}")

    if args.save:
        with open(REPORT_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n### {datetime.now():%Y-%m-%d %H:%M}, {photos:,} photos, {settings.DEVICE}\n\n{tables}\n")
        print(f"\nSaved to {REPORT_FILE.name}")


if __name__ == "__main__":
    main()
