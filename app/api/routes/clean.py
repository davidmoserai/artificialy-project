from fastapi import APIRouter, Response, status

from app.api.dependencies import CleaningServiceDep
from app.api.schemas import CleanRequest, ErrorResponse, SessionReportResponse
from app.services.reports import SessionState

router = APIRouter(tags=["cleaning"])


@router.post(
    "/clean",
    summary="Run one cleaning session on the current map",
    responses={
        status.HTTP_200_OK: {"description": "All actions finished; a completed session report."},
        status.HTTP_409_CONFLICT: {
            "model": SessionReportResponse | ErrorResponse,
            "description": (
                "Either the robot collided (an error session report, recorded in history) "
                "or no map has been loaded yet (an error detail)."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Malformed request, or the start is not a walkable tile on the map.",
        },
    },
)
async def post_clean(
    request: CleanRequest, response: Response, service: CleaningServiceDep
) -> SessionReportResponse:
    report = service.run_session(
        start=request.start.to_position(),
        robot_model=request.robot_model,
        actions=[action.to_action() for action in request.actions],
    )
    if report.state is SessionState.ERROR:
        response.status_code = status.HTTP_409_CONFLICT
    return SessionReportResponse.of(report)
