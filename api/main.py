
from fastapi import FastAPI

from api.routes import health, research
from config.settings import get_settings


settings = get_settings()
if settings.environment == "production":
    token = settings.api_auth_token

    if token is None or len(token.get_secret_value()) < 32:
        raise RuntimeError(
            "Production requires an API_AUTH_TOKEN "
            "containing at least 32 characters."
        )

is_development = settings.environment == "development"

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "An AI-powered research agent that searches the web, "
        "extracts source content, and generates evidence-based reports."
    ),
    docs_url="/docs" if is_development else None,
    redoc_url="/redoc" if is_development else None,
    openapi_url="/openapi.json" if is_development else None
)

app.include_router(health.router)
app.include_router(research.router)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "AI Research Agent API is running.",
        "application": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs" if is_development else None
    }
