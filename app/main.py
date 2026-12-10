from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes.clean import router as clean_router
from app.api.routes.health import router as health_router
from app.api.routes.history import router as history_router
from app.api.routes.map import router as map_router
from app.services.cleaning_service import CleaningService


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests isolated from each other."""
    app = FastAPI(
        title="Cleaning Robot API",
        description="Remotely control a household cleaning robot.",
        version="0.1.0",
    )
    # One service instance holds all in-memory state for the lifetime of the process.
    app.state.cleaning_service = CleaningService()

    register_error_handlers(app)
    app.include_router(health_router)
    app.include_router(map_router)
    app.include_router(clean_router)
    app.include_router(history_router)
    return app


app = create_app()
