from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import numpy as np
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.db import get_connection, init_db, load_vectors_for_model
from app.embedding import Embedder
from app.index import create_vector_index
from app.ingest import IngestService
from app.routes import feedback, health, images, ingest, search
from app.search import SearchService


logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("clip_search.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Initializing database and storage directories...")
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.thumbs_dir.mkdir(parents=True, exist_ok=True)
    settings.LIBRARY_DIR.mkdir(parents=True, exist_ok=True)

    init_db(settings.db_path)
    conn = get_connection(settings.db_path)

    logger.info(f"Loading Embedder model '{settings.model_id}' on '{settings.DEVICE}'...")
    embedder = Embedder(
        model_name=settings.MODEL_NAME,
        pretrained=settings.PRETRAINED,
        device=settings.DEVICE,
    )

    logger.info(f"Initializing VectorIndex using '{settings.INDEX_BACKEND}' backend...")
    index = create_vector_index(dim=embedder.dim, backend=settings.INDEX_BACKEND)

    # Load vectors stored for active model into VectorIndex
    ids, vectors_bytes, dim = load_vectors_for_model(conn, embedder.model_id)
    if ids and dim == embedder.dim:
        logger.info(f"Loading {len(ids)} vectors from database into in-memory index...")
        vectors = np.frombuffer(b"".join(vectors_bytes), dtype=np.float32).reshape(len(ids), dim)
        index.add(np.array(ids, dtype=np.int64), vectors)
        logger.info(f"Index loaded with {len(index)} images.")
    else:
        logger.info("No vectors found for the active model in database. Index is empty.")

    search_service = SearchService(
        embedder=embedder,
        index=index,
        conn=conn,
        library_dir=settings.LIBRARY_DIR,
        thumbs_dir=settings.thumbs_dir,
    )

    ingest_service = IngestService(
        embedder=embedder,
        index=index,
        conn=conn,
        library_dir=settings.LIBRARY_DIR,
        thumbs_dir=settings.thumbs_dir,
        batch_size=settings.BATCH_SIZE,
    )

    app.state.embedder = embedder
    app.state.index = index
    app.state.search_service = search_service
    app.state.ingest_service = ingest_service
    app.state.db_conn = conn

    logger.info(f"Startup complete. Ready for searches on model {embedder.model_id}.")
    yield

    logger.info("Shutting down Semantic Image Search Backend...")
    conn.close()


async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Returns errors as {"error": {"code", "message"}}, the documented shape the frontend reads."""
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        body = exc.detail
    else:
        body = {"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail)}}
    return JSONResponse(body, status_code=exc.status_code, headers=exc.headers)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    message = "; ".join(f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors())
    return JSONResponse({"error": {"code": "VALIDATION_ERROR", "message": message}}, status_code=422)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Semantic Image Search API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    app.include_router(health.router)
    app.include_router(search.router)
    app.include_router(images.router)
    app.include_router(ingest.router)
    app.include_router(ingest.upload_router)
    app.include_router(feedback.router)
    return app



app = create_app()
