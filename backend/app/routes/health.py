from fastapi import APIRouter, Request
from app.config import settings
from app.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    indexed_count = 0
    if hasattr(request.app.state, "index") and request.app.state.index is not None:
        indexed_count = len(request.app.state.index)

    return HealthResponse(
        status="ok",
        model_id=settings.model_id,
        indexed_images=indexed_count,
    )
