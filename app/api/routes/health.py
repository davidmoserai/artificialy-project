from fastapi import APIRouter

from app.api.schemas import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health", summary="Liveness check")
async def get_health() -> HealthStatus:
    return HealthStatus()
