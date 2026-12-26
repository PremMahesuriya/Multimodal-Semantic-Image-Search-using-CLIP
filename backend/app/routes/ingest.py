import hashlib
import io
import logging
from pathlib import Path
import sqlite3
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
import numpy as np
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.db import get_image_by_hash, get_ingest_errors, insert_embedding, insert_image
from app.embedding import Embedder
from app.index import VectorIndex
from app.ingest import MIME_BY_EXTENSION, SUPPORTED_EXTENSIONS, IngestService
from app.schemas import ErrorResponse, IngestErrorItem, IngestJobResponse, IngestStatusResponse
from app.thumbs import decode_image_safe, generate_thumbnail

logger = logging.getLogger("clip_search.routes.ingest")

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
upload_router = APIRouter(prefix="/api", tags=["upload"])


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


def _index_upload(
    raw_name: str,
    content: bytes,
    embedder: Embedder,
    index: VectorIndex,
    conn: sqlite3.Connection,
) -> dict | None:
    """Saves and indexes one uploaded image. Returns None if it is unreadable or already indexed."""
    try:
        pil_img = decode_image_safe(io.BytesIO(content))
    except Exception as e:
        logger.warning(f"Rejected unreadable upload {raw_name}: {e}")
        return None

    content_hash = hashlib.sha256(content).hexdigest()
    existing = get_image_by_hash(conn, content_hash)
    if (
        existing
        and existing["status"] == "active"
        and (settings.LIBRARY_DIR / existing["path"]).exists()
        and index.get_vector(existing["id"]) is not None
    ):
        return None

    upload_dir = settings.LIBRARY_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(raw_name).suffix.lower()
    dest_path = upload_dir / raw_name
    if dest_path.exists() and dest_path.read_bytes() != content:
        # Same name, different picture: the hash keeps names unique, unlike a timestamp
        dest_path = upload_dir / f"{Path(raw_name).stem}_{content_hash[:12]}{ext}"
    dest_path.write_bytes(content)

    width, height = pil_img.size
    try:
        vector = embedder.encode_images([pil_img])[0]
        with conn:
            image_id = insert_image(
                conn=conn,
                content_hash=content_hash,
                path=f"uploads/{dest_path.name}",
                filename=dest_path.name,
                mime=MIME_BY_EXTENSION[ext],  # never trust the client's Content-Type
                width=width,
                height=height,
                size_bytes=len(content),
                mtime=dest_path.stat().st_mtime,
            )
            generate_thumbnail(
                dest_path, settings.thumbs_dir / f"{image_id}.jpg", max_edge=settings.THUMB_MAX_EDGE
            )
            insert_embedding(conn, image_id, embedder.model_id, embedder.dim, vector.tobytes())
        index.add(np.array([image_id], dtype=np.int64), vector.reshape(1, -1))
    except Exception as e:
        # The file stays in the library, so the next rescan retries it
        logger.error(f"Failed to index upload {raw_name}: {e}")
        return None

    return {
        "id": image_id,
        "filename": dest_path.name,
        "width": width,
        "height": height,
        "thumb_url": f"/api/images/{image_id}/thumb",
    }


async def _handle_upload_files(request: Request, files: list[UploadFile]) -> dict:
    embedder = getattr(request.app.state, "embedder", None)
    index = getattr(request.app.state, "index", None)
    conn = getattr(request.app.state, "db_conn", None)

    # Compare with None: an empty index has len() == 0 and is therefore falsy
    if embedder is None or index is None or conn is None:
        raise HTTPException(
            status_code=503,
            detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": "Search services initializing"}},
        )

    uploaded_results = []
    for file in files:
        raw_name = Path(file.filename or "image.jpg").name
        if Path(raw_name).suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        content = await file.read()
        # Embedding is slow, so keep it off the event loop or searches would freeze
        result = await run_in_threadpool(_index_upload, raw_name, content, embedder, index, conn)
        if result:
            uploaded_results.append(result)

    return {
        "status": "ok",
        "uploaded": len(uploaded_results),
        "skipped": len(files) - len(uploaded_results),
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
