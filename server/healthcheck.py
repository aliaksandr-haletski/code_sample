from datetime import datetime, timezone

from fastapi import APIRouter

from tests.db.test_db_connection import DbTools

started = datetime.now(timezone.utc)
started_str = started.strftime("%Y-%m-%d %H:%M")

router = APIRouter(prefix="/v1", tags=["Healthcheck"])


@router.get("/healthcheck")
async def healthcheck() -> dict:
    await DbTools.check_db_connection()
    return {"Up": started_str}
