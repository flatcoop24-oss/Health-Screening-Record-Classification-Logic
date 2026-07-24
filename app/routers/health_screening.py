"""Thin FastAPI adapter for health-screening classification."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.schemas.health_screening import (
    HealthScreeningClassificationResponse,
    HealthScreeningRecordRequest,
)
from app.services.health_screening_service import (
    HealthScreeningService,
    get_health_screening_service,
)


router = APIRouter(prefix="/v1/health-screening", tags=["health-screening"])
ServiceDependency = Annotated[
    HealthScreeningService,
    Depends(get_health_screening_service),
]


@router.post(
    "/classifications",
    response_model=HealthScreeningClassificationResponse,
    summary="Classify one verified health-screening observation",
)
def classify_health_screening_record(
    request: HealthScreeningRecordRequest,
    service: ServiceDependency,
) -> HealthScreeningClassificationResponse:
    return service.classify(request)
