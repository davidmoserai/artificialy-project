from fastapi import FastAPI

from app.api.routes import health


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests isolated from each other."""
    app = FastAPI(
        title="Cleaning Robot API",
        description="Remotely control a household cleaning robot.",
        version="0.1.0",
    )
    app.include_router(health.router)
    return app


app = create_app()
