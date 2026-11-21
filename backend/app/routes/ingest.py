import hashlib
import logging
import mimetypes
from pathlib import Path
import time
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
import numpy as np

from app.config import settings
from app.db import get_ingest_errors, insert_embedding, insert_image
from app.ingest import IngestService
from app.schemas import ErrorResponse, IngestErrorItem, IngestJobResponse, IngestStatusResponse
from app.thumbs import decode_image_safe, generate_thumbnail

logger = logging.getLogger("clip_search.routes.ingest")

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
upload_router = APIRouter(prefix="/api", tags=["upload"])

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}


@router.post(
    "",
    response_model=IngestJobResponse,
    status_code=202,
    responses={
        409: {"model": ErrorResponse, "description": "An ingestion job is already running"},
        503: {"model": ErrorResponse, "description": "Ingest service not ready"},
    },
)
async def trigger_ingest(request: Request) -> IngestJobResponse:
    """Triggers an asynchronous background ingestion job to scan and index library images."""
    ingest_svc: IngestService = getattr(request.app.state, "ingest_service", None)
    if not ingest_svc:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Ingest service is initializing"}},
        )

    try:
        job_id = ingest_svc.start_background_job()
        return IngestJobResponse(job_id=job_id, state="running")
    except RuntimeError as e:
        raise HTTPException(
            status_code=409,
            detail={"error": {"code": "JOB_ALREADY_RUNNING", "message": str(e)}},
        ) from e


@router.get(
    "/status",
    response_model=IngestStatusResponse,
)
async def get_ingest_status(request: Request) -> IngestStatusResponse:
    """Returns the current background ingestion status, progress counters, and completion state."""
    ingest_svc: IngestService = getattr(request.app.state, "ingest_service", None)
    if not ingest_svc:
        return IngestStatusResponse(
            state="idle",
            scanned=0,
            embedded=0,
            skipped=0,
            failed=0,
            total=0,
        )

    return ingest_svc.get_status()


@router.get(
    "/errors",
    response_model=list[IngestErrorItem],
)
async def get_recent_ingest_errors(request: Request, limit: int = 100) -> list[IngestErrorItem]:
    """Retrieves recent ingestion errors logged to the database."""
    conn = getattr(request.app.state, "db_conn", None)
    if not conn:
        return []

    errors = get_ingest_errors(conn, limit=limit)
    return [
        IngestErrorItem(
            id=err["id"],
            path=err["path"],
            error=err["error"],
            at=err["at"],
        )
        for err in errors
    ]


async def _handle_upload_files(request: Request, files: list[UploadFile]) -> dict:
    embedder = getattr(request.app.state, "embedder", None)
    index = getattr(request.app.state, "index", None)
    conn = getattr(request.app.state, "db_conn", None)

    if not embedder or not index or not conn:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Search services initializing"}},
        )

    upload_dir = settings.LIBRARY_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    uploaded_results = []
    skipped_count = 0

    for file in files:
        raw_name = Path(file.filename or "image.jpg").name
        ext = Path(raw_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            skipped_count += 1
            continue

        content = await file.read()
        if not content:
            skipped_count += 1
            continue

        content_hash = hashlib.sha256(content).hexdigest()
        dest_path = upload_dir / raw_name

        # If file exists with different content, avoid collision
        if dest_path.exists():
            existing_hash = hashlib.sha256(dest_path.read_bytes()).hexdigest()
            if existing_hash != content_hash:
                stem = Path(raw_name).stem
                dest_path = upload_dir / f"{stem}_{int(time.time())}{ext}"
                raw_name = dest_path.name

        with open(dest_path, "wb") as f:
            f.write(content)

        try:
            pil_img = decode_image_safe(dest_path)
            width, height = pil_img.size
        except Exception as e:
            logger.warning(f"Failed to decode uploaded image {raw_name}: {e}")
            skipped_count += 1
            continue

        mime_type = file.content_type or mimetypes.guess_type(raw_name)[0] or "image/jpeg"
        rel_path = f"uploads/{raw_name}"

        image_id = insert_image(
            conn=conn,
            content_hash=content_hash,
            path=rel_path,
            filename=raw_name,
            mime=mime_type,
            width=width,
            height=height,
            size_bytes=len(content),
            mtime=time.time(),
        )

        thumb_path = settings.thumbs_dir / f"{image_id}.jpg"
        try:
            generate_thumbnail(dest_path, thumb_path, max_edge=settings.THUMB_MAX_EDGE)
        except Exception as e:
            logger.warning(f"Failed to generate thumbnail for {image_id}: {e}")

        try:
            vector = embedder.encode_images([pil_img])[0]
            insert_embedding(conn, image_id, embedder.model_id, embedder.dim, vector.tobytes())
            index.add(np.array([image_id], dtype=np.int64), vector.reshape(1, -1))
        except Exception as e:
            logger.error(f"Failed to generate embedding for {image_id}: {e}")

        uploaded_results.append({
            "id": image_id,
            "filename": raw_name,
            "width": width,
            "height": height,
            "thumb_url": f"/api/images/{image_id}/thumb",
        })

    conn.commit()
    return {
        "status": "ok",
        "uploaded": len(uploaded_results),
        "skipped": skipped_count,
        "images": uploaded_results,
    }


@router.post("/upload", status_code=201)
async def upload_images_ingest(request: Request, files: list[UploadFile] = File(...)):
    """Uploads and indexes images into the library."""
    return await _handle_upload_files(request, files)


@upload_router.post("/upload", status_code=201)
async def upload_images_api(request: Request, files: list[UploadFile] = File(...)):
    """Uploads and indexes images into the library (top-level /api/upload)."""
    return await _handle_upload_files(request, files)
