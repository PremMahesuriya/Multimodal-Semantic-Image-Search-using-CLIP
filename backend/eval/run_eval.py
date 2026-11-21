import argparse
from datetime import datetime
import json
import logging
from pathlib import Path
import sys
import numpy as np

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from app.config import settings
from app.db import get_connection, load_vectors_for_model
from app.embedding import Embedder
from app.index import NumpyIndex
from app.search import SearchService

logger = logging.getLogger("clip_search.eval")


def run_evaluation(
    queries_file: Path,
    top_k: int = 10,
    save_report: bool = True,
) -> dict[str, float]:
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    if not queries_file.exists():
        raise FileNotFoundError(f"Queries file not found at {queries_file}")

    with open(queries_file, "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    logger.info(f"Loaded {len(ground_truth)} queries from {queries_file}")

    conn = get_connection(settings.db_path)
    embedder = Embedder(
        model_name=settings.MODEL_NAME,
        pretrained=settings.PRETRAINED,
        device=settings.DEVICE,
    )

    index = NumpyIndex(dim=embedder.dim)
    ids, vectors_bytes, dim = load_vectors_for_model(conn, embedder.model_id)

    if not ids:
        logger.warning("No images indexed in database for this model. Evaluation cannot run without an index.")
        return {"recall@1": 0.0, "recall@5": 0.0, "recall@10": 0.0, "mrr": 0.0}

    vectors = np.frombuffer(b"".join(vectors_bytes), dtype=np.float32).reshape(len(ids), dim)
    index.add(np.array(ids, dtype=np.int64), vectors)

    search_service = SearchService(
        embedder=embedder,
        index=index,
        conn=conn,
        library_dir=settings.LIBRARY_DIR,
        thumbs_dir=settings.thumbs_dir,
    )

    # Build relative path to ID mapping from database
    cursor = conn.execute("SELECT id, path FROM images WHERE status = 'active'")
    path_to_id = {row["path"]: row["id"] for row in cursor.fetchall()}

    r1_count = 0
    r5_count = 0
    r10_count = 0
    reciprocal_ranks: list[float] = []
    latencies: list[int] = []
    query_details: list[dict] = []

    for item in ground_truth:
        query_text = item["query"]
        expected_paths = item.get("relevant", [])

        # Find target image IDs in current library
        target_ids = set()
        for p in expected_paths:
            normalized_p = Path(p).as_posix()
            if normalized_p in path_to_id:
                target_ids.add(path_to_id[normalized_p])

        # Execute search
        response = search_service.search(query=query_text, k=top_k)
        latencies.append(response.took_ms)

        retrieved_ids = [res.id for res in response.results]

        first_rank = None
        for rank, img_id in enumerate(retrieved_ids, start=1):
            if img_id in target_ids:
                first_rank = rank
                break

        if first_rank == 1:
            r1_count += 1
        if first_rank is not None and first_rank <= 5:
            r5_count += 1
        if first_rank is not None and first_rank <= 10:
            r10_count += 1

        rr = 1.0 / first_rank if first_rank else 0.0
        reciprocal_ranks.append(rr)

        query_details.append({
            "query": query_text,
            "target_ids": list(target_ids),
            "first_rank": first_rank,
            "reciprocal_rank": rr,
            "top_result": response.results[0].filename if response.results else None,
        })

    num_queries = len(ground_truth)
    recall_1 = r1_count / num_queries
    recall_5 = r5_count / num_queries
    recall_10 = r10_count / num_queries
    mrr = float(np.mean(reciprocal_ranks)) if reciprocal_ranks else 0.0
    p95_latency = float(np.percentile(latencies, 95)) if latencies else 0.0

    print("\n" + "=" * 60)
    print(f"=== EVALUATION RESULTS: {embedder.model_id} ({settings.DEVICE}) ===")
    print("=" * 60)
    print(f"Total Queries Evaluated: {num_queries}")
    print(f"Recall@1:                {recall_1:.4f} ({r1_count}/{num_queries})")
    print(f"Recall@5:                {recall_5:.4f} ({r5_count}/{num_queries})")
    print(f"Recall@10:               {recall_10:.4f} ({r10_count}/{num_queries})")
    print(f"MRR:                     {mrr:.4f}")
    print(f"p95 Search Latency:      {p95_latency:.1f} ms")
    print("=" * 60)

    # Worst 5 queries report
    sorted_queries = sorted(query_details, key=lambda x: x["reciprocal_rank"])
    print("\n=== WORST 5 QUERIES (Lowest Rank) ===")
    for q in sorted_queries[:5]:
        rank_str = str(q["first_rank"]) if q["first_rank"] else "Not in top 10"
        print(f"  - Query: '{q['query']}'")
        print(f"    First target rank: {rank_str} | Top match returned: {q['top_result']}")

    if save_report:
        report_file = Path("../docs/eval-results.md") if Path("../docs/eval-results.md").exists() else Path("docs/eval-results.md")
        if report_file.exists():
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            row = (
                f"| {date_str} | `{embedder.model_id}` | `{settings.DEVICE}` | "
                f"{recall_1:.2f} | {recall_5:.2f} | {recall_10:.2f} | {mrr:.2f} | {p95_latency:.1f} | "
                f"{num_queries} queries evaluated |\n"
            )
            with open(report_file, "a", encoding="utf-8") as f:
                f.write(row)
            logger.info(f"Recorded results to {report_file}")

    return {
        "recall@1": recall_1,
        "recall@5": recall_5,
        "recall@10": recall_10,
        "mrr": mrr,
        "p95_latency": p95_latency,
    }


if __name__ == "__main__":
    default_queries = Path("eval/queries.json") if Path("eval/queries.json").exists() else Path("backend/eval/queries.json")
    parser = argparse.ArgumentParser(description="Run evaluation harness on ground truth queries")
    parser.add_argument("--queries", type=str, default=str(default_queries), help="Path to queries.json")
    parser.add_argument("--k", type=int, default=10, help="Top k to evaluate")
    args = parser.parse_args()

    run_evaluation(Path(args.queries), top_k=args.k)

