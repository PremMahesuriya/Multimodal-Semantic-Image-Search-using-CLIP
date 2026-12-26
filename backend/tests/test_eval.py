import json

import pytest

from eval.run_eval import QUERIES_FILE, metrics, score_query


def test_scores_follow_the_first_correct_photo_and_the_judgments() -> None:
    item = {"query": "q", "relevant": ["a", "b"], "not_relevant": ["x", "y"]}
    second = score_query(item, ["x", "a", "new", "b"], ms=1)
    assert (second.first_rank, second.precision, second.unjudged) == (2, 1.0, 1)

    missed = score_query(item, ["x", "y"], ms=1)
    assert (missed.first_rank, missed.precision, missed.unjudged) == (None, 0.0, 0)

    # Results after the first 10 never count
    assert score_query(item, ["x"] * 10 + ["a"], ms=1).first_rank is None

    assert metrics([second, missed]) == pytest.approx(
        {"hit@1": 0.0, "hit@5": 0.5, "hit@10": 0.5, "mrr": 0.25, "p@10": 0.5}
    )


def test_benchmark_file_is_consistent() -> None:
    queries = json.loads(QUERIES_FILE.read_text(encoding="utf-8"))
    names = [item["query"].lower() for item in queries]
    assert len(names) == len(set(names)) and len(names) >= 30
    for item in queries:
        assert item.get("type", "photo") in ("photo", "screenshot")
        assert item["relevant"], f"{item['query']} has no correct photo"
        assert not set(item["relevant"]) & set(item.get("not_relevant", [])), item["query"]
