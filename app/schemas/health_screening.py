"""Pydantic contracts for health-screening classification."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


VerificationStatus = Literal["AUTO_VALIDATED", "USER_CONFIRMED", "UNVERIFIED"]
ClinicalSex = Literal["MALE", "FEMALE", "UNKNOWN"]


class HealthScreeningRecordRequest(BaseModel):
    """One normalized health-screening observation to classify."""

    model_config = ConfigDict(extra="forbid")

    record_id: Optional[str] = None
    item_code: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$")
    screened_on: date
    sex_for_clinical_use: ClinicalSex = "UNKNOWN"
    report_verification_status: Optional[VerificationStatus] = None
    observation_verification_status: Optional[VerificationStatus] = None
    verification_status: Optional[VerificationStatus] = None
    extraction_confidence: Optional[float] = Field(default=None, ge=0, le=1)
    value_numeric: Optional[Decimal] = None
    value_text: Optional[str] = None
    unit: Optional[str] = None
    raw_unit: Optional[str] = None
    normalized_unit: Optional[str] = None
    reported_interpretation_code: Optional[str] = None

    @field_validator("item_code", mode="before")
    @classmethod
    def normalize_item_code(cls, value: object) -> str:
        return str(value).strip().upper()


class RuleReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: Optional[str]
    rule_version: str
    source_document_code: Optional[str]
    source_locator: Optional[str]


class HealthScreeningClassificationResponse(BaseModel):
    """Stable classification result returned to the host application."""

    model_config = ConfigDict(extra="forbid")

    record_id: Optional[str]
    item_code: Optional[str]
    classification_status: Literal[
        "NORMAL_A",
        "NORMAL_B",
        "DISEASE_SUSPECTED",
        "SOURCE_REPORTED",
        "UNCLASSIFIED",
    ]
    normality: Literal[
        "NORMAL",
        "BORDERLINE",
        "SUSPECTED",
        "SOURCE_REPORTED",
        "UNCLASSIFIED",
    ]
    is_normal_a: Optional[bool]
    decision_state: Literal["CLASSIFIED", "SOURCE_RECORDED", "REVIEW_REQUIRED"]
    requires_review: bool
    reason_code: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$")
    basis: Literal["OFFICIAL_RULE", "SOURCE_REPORTED", "NONE"]
    normalized_value: Optional[str]
    reported_interpretation_code: Optional[str]
    source_computed_mismatch: bool
    rule: RuleReference
    disclaimer: str
