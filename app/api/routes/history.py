from fastapi import APIRouter, Response

from app.api.dependencies import CleaningServiceDep
from app.api.history_csv import render_history_csv

router = APIRouter(tags=["history"])


@router.get(
    "/history",
    summary="Download cleaning-session history as CSV",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}, "description": "Sessions, oldest first."}},
)
async def get_history(service: CleaningServiceDep) -> Response:
    return Response(content=render_history_csv(service.history()), media_type="text/csv")
