from typing import Annotated, Literal
from fastapi import APIRouter, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.schemas import ErrorResponse, FolderInfo, SearchResponse, SimilarSearchRequest
from app.search import SearchService


router = APIRouter(prefix="/api", tags=["search"])


@router.get(
    "/search",
    response_model=SearchResponse,
    responses={400: {"model": ErrorResponse}},
)
async def search_images(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=300, description="Natural language search query")],
    k: Annotated[int, Query(ge=1, le=settings.MAX_K, description="Number of top results")] = 24,
    folder: Annotated[str | None, Query(description="Filter by folder name")] = None,
    orientation: Annotated[
        Literal["landscape", "portrait", "square"] | None, Query(description="Filter by orientation")
    ] = None,
    min_width: Annotated[int | None, Query(ge=1, description="Minimum image width")] = None,
    min_height: Annotated[int | None, Query(ge=1, description="Minimum image height")] = None,
) -> SearchResponse:
    search_service: SearchService = request.app.state.search_service
    if not search_service:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Search service is initializing"}},
        )

    if not q.strip():
        raise HTTPException(
            status_code=422,
            detail={"error": {"code": "VALIDATION_ERROR", "message": "q: Search text must not be blank"}},
        )

    response: SearchResponse = await run_in_threadpool(
        search_service.search,
        query=q.strip(),
        k=k,
        folder=folder,
        orientation=orientation,
        min_width=min_width,
        min_height=min_height,
    )
    return response


@router.get("/folders", response_model=list[FolderInfo])
async def list_folders(request: Request) -> list[FolderInfo]:
    """Lists the library's collections, used to build the collection filter."""
    search_service: SearchService = request.app.state.search_service
    return await run_in_threadpool(search_service.list_folders)


@router.post(
    "/search/similar",
    response_model=SearchResponse,
    responses={404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
async def search_similar_images(
    request: Request,
    body: SimilarSearchRequest,
) -> SearchResponse:
    """Finds visually and semantically similar images to a given image ID."""
    search_service: SearchService = request.app.state.search_service
    if not search_service:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Search service is initializing"}},
        )

    try:
        response: SearchResponse = await run_in_threadpool(
            search_service.search_similar,
            image_id=body.image_id,
            k=body.k,
            mmr=body.mmr,
            folder=body.folder,
            orientation=body.orientation,
            min_width=body.min_width,
            min_height=body.min_height,
        )
        return response
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "IMAGE_NOT_FOUND", "message": str(e)}},
        ) from e


