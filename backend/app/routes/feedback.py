import logging
from pathlib import Path
import sqlite3
from fastapi import APIRouter, HTTPException, Query, Request, status

from app.db import (
    record_feedback,
    get_feedback_for_query,
    get_feedback_stats,
    export_feedback_to_eval_set,
    get_image_by_id,
)
from app.schemas import (
    FeedbackRequest,
    FeedbackResponse,
    FeedbackStatsResponse,
    FeedbackExportResponse,
)

logger = logging.getLogger("clip_search.feedback")
router = APIRouter(prefix="/api/feedback", tags=["feedback"])

EVAL_QUERIES_PATH = Path(__file__).resolve().parent.parent.parent / "eval" / "queries.json"


def _get_conn(request: Request) -> sqlite3.Connection:
    conn = getattr(request.app.state, "db_conn", None)
    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not initialized",
        )
    return conn


@router.post("", response_model=FeedbackResponse)
async def submit_feedback(
    request: Request,
    payload: FeedbackRequest,
) -> FeedbackResponse:
    """Records user relevance feedback (+1 for thumbs up, -1 for thumbs down) for an image match."""
    conn = _get_conn(request)
    if get_image_by_id(conn, payload.image_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "IMAGE_NOT_FOUND", "message": f"Image {payload.image_id} not found"}},
        )
    try:
        with conn:
            record_feedback(conn, payload.query, payload.image_id, payload.rating)
        logger.info(
            f"Recorded feedback: query='{payload.query}', image_id={payload.image_id}, rating={payload.rating}"
        )
        return FeedbackResponse(
            query=payload.query,
            image_id=payload.image_id,
            rating=payload.rating,
        )
    except Exception as exc:
        logger.error(f"Failed to record feedback: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record feedback: {exc}",
        ) from exc


@router.get("", response_model=dict[int, int])
async def get_query_feedback(
    request: Request,
    query: str = Query(..., min_length=1, max_length=300),
) -> dict[int, int]:
    """Retrieves all image ratings previously recorded for a specific query."""
    conn = _get_conn(request)
    return get_feedback_for_query(conn, query)


@router.get("/stats", response_model=FeedbackStatsResponse)
async def get_stats(
    request: Request,
) -> FeedbackStatsResponse:
    """Returns overall feedback counters and query statistics."""
    conn = _get_conn(request)
    stats = get_feedback_stats(conn)
    return FeedbackStatsResponse(**stats)


@router.post("/export", response_model=FeedbackExportResponse)
async def export_feedback(
    request: Request,
) -> FeedbackExportResponse:
    """Exports all positive relevance feedback directly into ground-truth eval queries."""
    conn = _get_conn(request)
    try:
        with conn:
            count = export_feedback_to_eval_set(conn, EVAL_QUERIES_PATH)
        return FeedbackExportResponse(
            exported_queries=count,
            file_path=str(EVAL_QUERIES_PATH),
        )
    except Exception as exc:
        logger.error(f"Failed to export feedback: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export feedback: {exc}",
        ) from exc
