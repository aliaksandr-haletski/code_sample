import pytest


@pytest.mark.asyncio
async def test_healthcheck(async_api_client):
    response = await async_api_client.get("/api/v1/healthcheck")
    assert response.status_code == 200
