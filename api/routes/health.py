
from fastapi import APIRouter

from api.schemas import HealthResponse
from config.settings import get_settings


router = APIRouter(
    tags=["Health"]
)


@router.get(
    "/health",
    response_model=HealthResponse
)
def health_check():
    settings = get_settings()

    return HealthResponse(
        status="healthy",
        application=settings.app_name,
        version=settings.app_version
    )
