from fastapi import APIRouter, UploadFile, status

from app.api.dependencies import CleaningServiceDep
from app.api.schemas import ErrorResponse, MapSummary
from app.map_parsing.formats import parser_for

router = APIRouter(tags=["map"])


@router.put(
    "/map",
    summary="Load or replace the current map",
    responses={
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: {
            "model": ErrorResponse,
            "description": "The filename extension is not .txt or .json.",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "The file contents do not describe a valid map.",
        },
    },
)
async def put_map(file: UploadFile, service: CleaningServiceDep) -> MapSummary:
    """Upload a `.txt` or `.json` map. Cleaning history is kept; cleanliness is reset."""
    parse = parser_for(file.filename or "")
    new_map = parse(await file.read())
    service.load_map(new_map)
    return MapSummary.of(new_map)
