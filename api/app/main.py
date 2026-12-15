from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.auth.router import router as auth_router
from app.config import get_settings
from app.errors import register_error_handlers
from app.days.router import router as days_router
from app.geo.router import router as geo_router
from app.reactions.router import router as reactions_router
from app.stops.router import router as stops_router
from app.trips.router import router as trips_router


class HealthResponse(BaseModel):
    status: str


def create_app() -> FastAPI:
    settings = get_settings()
    settings.check_for_production()
    app = FastAPI(title="Plip API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)

    api = APIRouter(prefix="/api/v1")

    @api.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse(status="ok")

    api.include_router(auth_router)
    api.include_router(trips_router)
    api.include_router(days_router)
    api.include_router(stops_router)
    api.include_router(reactions_router)
    api.include_router(geo_router)
    app.include_router(api)
    return app


app = create_app()
