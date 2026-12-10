from typing import Annotated

from fastapi import Depends, Request

from app.services.cleaning_service import CleaningService


def get_cleaning_service(request: Request) -> CleaningService:
    return request.app.state.cleaning_service


CleaningServiceDep = Annotated[CleaningService, Depends(get_cleaning_service)]
