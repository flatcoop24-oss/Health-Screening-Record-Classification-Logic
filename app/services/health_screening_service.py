"""Application-facing service for deterministic screening classification."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.domain.health_screening.classifier import (
    DEFAULT_DATASET_PATH,
    UserScreeningClassifier,
)
from app.schemas.health_screening import (
    HealthScreeningClassificationResponse,
    HealthScreeningRecordRequest,
)


class HealthScreeningService:
    """Validate application input and invoke the pure domain classifier."""

    def __init__(self, classifier: UserScreeningClassifier):
        self.classifier = classifier

    @classmethod
    def from_dataset(
        cls,
        dataset_path: Path = DEFAULT_DATASET_PATH,
    ) -> "HealthScreeningService":
        return cls(UserScreeningClassifier.from_path(dataset_path))

    def classify(
        self,
        record: HealthScreeningRecordRequest | Mapping[str, Any],
    ) -> HealthScreeningClassificationResponse:
        request = (
            record
            if isinstance(record, HealthScreeningRecordRequest)
            else HealthScreeningRecordRequest.model_validate(record)
        )
        payload = request.model_dump(mode="json", exclude_none=True)
        result = self.classifier.classify(payload)
        return HealthScreeningClassificationResponse.model_validate(result)

    def classify_many(
        self,
        records: Iterable[HealthScreeningRecordRequest | Mapping[str, Any]],
    ) -> list[HealthScreeningClassificationResponse]:
        return [self.classify(record) for record in records]


@lru_cache(maxsize=1)
def get_health_screening_service() -> HealthScreeningService:
    """Return the process-local service used by the FastAPI dependency."""

    return HealthScreeningService.from_dataset()
