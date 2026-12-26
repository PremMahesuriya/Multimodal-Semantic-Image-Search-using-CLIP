from typing import Literal
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    model_id: str
    indexed_images: int


class SearchResultItem(BaseModel):
    id: int
    score: float
    filename: str
    width: int
    height: int
    thumb_url: str
    file_url: str
    match_type: Literal["semantic", "exact_text", "hybrid"] = "semantic"
    folder: str | None = None


class FolderInfo(BaseModel):
    name: str
    count: int


class SearchResponse(BaseModel):
    query: str
    model_id: str
    took_ms: int
    results: list[SearchResultItem]


class SimilarSearchRequest(BaseModel):
    image_id: int
    k: int = Field(default=24, ge=1, le=100)
    mmr: bool = Field(default=False, description="Enable Maximal Marginal Relevance near-duplicate deduplication")
    folder: str | None = None
    orientation: Literal["landscape", "portrait", "square"] | None = None
    min_width: int | None = None
    min_height: int | None = None



class IngestJobResponse(BaseModel):
    job_id: str
    state: Literal["running"] = "running"


class IngestStatusResponse(BaseModel):
    state: Literal["idle", "running", "completed", "failed"]
    scanned: int
    embedded: int
    skipped: int
    failed: int
    total: int


class IngestErrorItem(BaseModel):
    id: int
    path: str
    error: str
    at: str


class FeedbackRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    image_id: int
    rating: int = Field(ge=-1, le=1, description="1 for positive/relevant, -1 for negative, 0 to revoke")


class FeedbackResponse(BaseModel):
    status: Literal["ok"] = "ok"
    query: str
    image_id: int
    rating: int


class FeedbackStatsResponse(BaseModel):
    total: int
    positive: int
    negative: int
    unique_queries: int


class FeedbackExportResponse(BaseModel):
    status: Literal["ok"] = "ok"
    exported_queries: int
    file_path: str


