import pytest
from httpx import ASGITransport, AsyncClient
from app.config import settings
from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["model_id"] == settings.model_id
        assert data["indexed_images"] == 0
