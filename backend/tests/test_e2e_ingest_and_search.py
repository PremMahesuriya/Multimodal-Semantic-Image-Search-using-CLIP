from pathlib import Path
from PIL import Image, ImageDraw
import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.db import get_connection, init_db
from app.embedding import Embedder
from app.index import NumpyIndex
from app.ingest import IngestService
from app.main import app
from app.search import SearchService


@pytest.fixture
def sample_library(tmp_path: Path) -> Path:
    lib = tmp_path / "lib"
    lib.mkdir()

    # Image 1: Bright red square (apple / tomato)
    img1 = Image.new("RGB", (200, 200), color=(255, 20, 20))
    d1 = ImageDraw.Draw(img1)
    d1.rectangle([50, 50, 150, 150], fill=(200, 0, 0))
    img1.save(lib / "red_apple.jpg", "JPEG")

    # Image 2: Bright green lawn (grass)
    img2 = Image.new("RGB", (200, 200), color=(30, 220, 40))
    d2 = ImageDraw.Draw(img2)
    d2.rectangle([40, 40, 160, 160], fill=(20, 180, 30))
    img2.save(lib / "green_grass.jpg", "JPEG")

    # Image 3: Deep blue ocean
    img3 = Image.new("RGB", (200, 200), color=(10, 60, 240))
    d3 = ImageDraw.Draw(img3)
    d3.rectangle([30, 30, 170, 170], fill=(0, 40, 200))
    img3.save(lib / "blue_ocean.jpg", "JPEG")

    return lib


@pytest.mark.asyncio
async def test_end_to_end_ingest_and_search(tmp_path: Path, sample_library: Path) -> None:
    db_path = tmp_path / "test_app.db"
    thumbs_dir = tmp_path / "thumbs"
    thumbs_dir.mkdir()

    init_db(db_path)
    conn = get_connection(db_path)

    embedder = Embedder(
        model_name="ViT-B-32",
        pretrained="laion2b_s34b_b79k",
        device=settings.DEVICE,
    )
    index = NumpyIndex(dim=embedder.dim)

    ingest_svc = IngestService(
        embedder=embedder,
        index=index,
        conn=conn,
        library_dir=sample_library,
        thumbs_dir=thumbs_dir,
        batch_size=8,
    )

    stats = ingest_svc.ingest_folder(sample_library)
    assert stats["embedded"] == 3
    assert stats["failed"] == 0
    assert len(index) == 3

    # Check search service directly
    search_svc = SearchService(
        embedder=embedder,
        index=index,
        conn=conn,
        library_dir=sample_library,
        thumbs_dir=thumbs_dir,
    )

    # Search for "ocean water blue"
    res_blue = search_svc.search(query="deep blue ocean water", k=3)
    assert len(res_blue.results) == 3
    # Top result should be blue_ocean.jpg
    assert res_blue.results[0].filename == "blue_ocean.jpg"

    # Search for "red ripe fruit"
    res_red = search_svc.search(query="red apple fruit", k=3)
    assert len(res_red.results) == 3
    # Top result should be red_apple.jpg
    assert res_red.results[0].filename == "red_apple.jpg"
