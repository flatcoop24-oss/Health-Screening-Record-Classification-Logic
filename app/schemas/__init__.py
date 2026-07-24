"""Input and output contracts for service and API integration."""

from .health_screening import (
    HealthScreeningClassificationResponse,
    HealthScreeningRecordRequest,
)

__all__ = [
    "HealthScreeningClassificationResponse",
    "HealthScreeningRecordRequest",
]
