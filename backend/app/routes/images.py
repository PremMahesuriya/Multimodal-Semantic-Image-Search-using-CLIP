from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from app.schemas import ErrorResponse
from app.search import SearchService

router = APIRouter(prefix="/api/images", tags=["images"])


@router.get(
    "/{image_id}/thumb",
    response_class=FileResponse,
    responses={
        404: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
    },
)
async def get_image_thumbnail(image_id: int, request: Request) -> FileResponse:
    search_service: SearchService = request.app.state.search_service
    try:
        thumb_path = search_service.get_thumbnail_path(image_id)
        return FileResponse(thumb_path, media_type="image/jpeg")
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": f"Thumbnail for image {image_id} not found"}},
        )


@router.get(
    "/{image_id}/file",
    response_class=FileResponse,
    responses={
        404: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
    },
)
async def get_original_file(image_id: int, request: Request) -> FileResponse:
    search_service: SearchService = request.app.state.search_service
    try:
        file_path, mime_type = search_service.get_file_path(image_id)
        return FileResponse(file_path, media_type=mime_type)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "NOT_FOUND", "message": f"Image {image_id} not found on disk"}},
        )
    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail={"error": {"code": "FORBIDDEN", "message": "Access outside library directory is forbidden"}},
        )
