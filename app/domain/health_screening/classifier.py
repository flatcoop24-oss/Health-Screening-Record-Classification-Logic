"""Classify verified user screening records with the official RDB rule dataset.

This module is intentionally separate from RAG. It consumes the normalized
Ministry of Health and Welfare screening rules and returns a deterministic
screening classification. It is not a diagnosis engine.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import InvalidOperation
from pathlib import Path
from typing import Any

from .constants import (
    ACCEPTED_VERIFICATION_STATUSES,
    GENERIC_REPORTED_STATUSES,
    ITEM_TARGETS,
    NORMALITY,
)
from .expressions import decimal_value, evaluate_expression, expression_fields
from .normalizers import (
    normalize_code_value,
    normalize_reported_code,
    normalize_unit,
)

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "2026-01-07__MOHW-2026-6__screening-regulation.json"
)

class UserScreeningClassifier:
    def __init__(self, dataset: dict[str, Any]):
        self.dataset = dataset
        self.effective_from = date.fromisoformat(
            dataset["regulation"]["effective_from"]
        )
        self.rule_version = dataset["regulation"]["notice"]
        self.items = {row["item_code"]: row for row in dataset["items"]}
        self.profiles = {
            row["item_code"]: row for row in dataset["lab_item_profiles"]
        }
        self.rules_by_target: dict[str, list[dict[str, Any]]] = {}
        for rule in dataset["rules"]:
            self.rules_by_target.setdefault(rule["target_condition"], []).append(rule)

    @classmethod
    def from_path(
        cls,
        path: Path = DEFAULT_DATASET_PATH,
    ) -> "UserScreeningClassifier":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def _result(
        self,
        record: dict[str, Any],
        *,
        classification_status: str,
        decision_state: str,
        reason_code: str,
        basis: str,
        rule: dict[str, Any] | None = None,
        normalized_value: Any = None,
        reported_code: str | None = None,
        source_computed_mismatch: bool = False,
    ) -> dict[str, Any]:
        is_normal_a: bool | None
        if classification_status == "NORMAL_A":
            is_normal_a = True
        elif classification_status in {"NORMAL_B", "DISEASE_SUSPECTED"}:
            is_normal_a = False
        else:
            is_normal_a = None
        return {
            "record_id": record.get("record_id"),
            "item_code": record.get("item_code"),
            "classification_status": classification_status,
            "normality": NORMALITY[classification_status],
            "is_normal_a": is_normal_a,
            "decision_state": decision_state,
            "requires_review": decision_state == "REVIEW_REQUIRED",
            "reason_code": reason_code,
            "basis": basis,
            "normalized_value": normalized_value,
            "reported_interpretation_code": reported_code,
            "source_computed_mismatch": source_computed_mismatch,
            "rule": {
                "rule_id": rule["rule_id"],
                "rule_version": self.rule_version,
                "source_document_code": rule["source_document_code"],
                "source_locator": rule["source_locator"],
            }
            if rule
            else {
                "rule_id": None,
                "rule_version": self.rule_version,
                "source_document_code": None,
                "source_locator": None,
            },
            "disclaimer": "국가건강검진 결과 분류이며 의료 진단이나 처방이 아닙니다.",
        }

    def _unclassified(
        self,
        record: dict[str, Any],
        reason_code: str,
        *,
        normalized_value: Any = None,
        reported_code: str | None = None,
    ) -> dict[str, Any]:
        return self._result(
            record,
            classification_status="UNCLASSIFIED",
            decision_state="REVIEW_REQUIRED",
            reason_code=reason_code,
            basis="NONE",
            normalized_value=normalized_value,
            reported_code=reported_code,
        )

    def _classify_source_reported(
        self,
        record: dict[str, Any],
        profile: dict[str, Any],
    ) -> dict[str, Any]:
        item_code = record["item_code"]
        reported_code = normalize_reported_code(
            item_code,
            record.get("reported_interpretation_code")
            or record.get("value_text"),
        )
        if not reported_code:
            return self._unclassified(record, "SOURCE_RESULT_REQUIRED")

        if profile["interpretation_mode"] == "SOURCE_REPORTED_COMPOSITE":
            if reported_code == "HEPATITIS_B_CARRIER_SUSPECTED":
                return self._result(
                    record,
                    classification_status="DISEASE_SUSPECTED",
                    decision_state="CLASSIFIED",
                    reason_code="SOURCE_COMPOSITE_SUSPECTED",
                    basis="SOURCE_REPORTED",
                    reported_code=reported_code,
                )
            if reported_code in {
                "HEPATITIS_B_ANTIBODY_PRESENT",
                "HEPATITIS_B_ANTIBODY_ABSENT",
            }:
                return self._result(
                    record,
                    classification_status="SOURCE_REPORTED",
                    decision_state="SOURCE_RECORDED",
                    reason_code="SOURCE_COMPOSITE_RECORDED",
                    basis="SOURCE_REPORTED",
                    reported_code=reported_code,
                )
            return self._unclassified(
                record,
                "SOURCE_COMPOSITE_PENDING",
                reported_code=reported_code,
            )

        if item_code == "HEPATITIS_C_ANTIBODY":
            mapped = {
                "HEPATITIS_C_ANTIBODY_ABSENT": "NORMAL_A",
                "HEPATITIS_C_ANTIBODY_PRESENT": "DISEASE_SUSPECTED",
            }.get(reported_code)
            if not mapped:
                return self._unclassified(
                    record,
                    "SOURCE_RESULT_INDETERMINATE",
                    reported_code=reported_code,
                )
            return self._result(
                record,
                classification_status=mapped,
                decision_state="CLASSIFIED",
                reason_code="SOURCE_RESULT_CLASSIFIED",
                basis="SOURCE_REPORTED",
                reported_code=reported_code,
            )

        return self._unclassified(
            record,
            "UNSUPPORTED_SOURCE_REPORTED_ITEM",
            reported_code=reported_code,
        )

    def classify(self, record: dict[str, Any]) -> dict[str, Any]:
        item_code = str(record.get("item_code") or "").upper()
        record = {**record, "item_code": item_code or None}
        item = self.items.get(item_code)
        profile = self.profiles.get(item_code)
        if not item or not profile:
            return self._unclassified(record, "ITEM_UNMAPPED")

        report_verification = record.get(
            "report_verification_status",
            record.get("verification_status"),
        )
        observation_verification = record.get(
            "observation_verification_status",
            record.get("verification_status"),
        )
        if (
            report_verification not in ACCEPTED_VERIFICATION_STATUSES
            or observation_verification not in ACCEPTED_VERIFICATION_STATUSES
        ):
            return self._unclassified(record, "UNVERIFIED_RESULT")

        confidence = record.get("extraction_confidence")
        if (
            observation_verification != "USER_CONFIRMED"
            and confidence is not None
            and float(confidence) < 0.95
        ):
            return self._unclassified(record, "LOW_EXTRACTION_CONFIDENCE")

        try:
            screened_on = date.fromisoformat(str(record["screened_on"]))
        except (KeyError, TypeError, ValueError):
            return self._unclassified(record, "SCREENING_DATE_REQUIRED")
        if screened_on < self.effective_from:
            return self._unclassified(record, "HISTORICAL_RULE_NOT_AVAILABLE")

        if profile["interpretation_mode"] != "RULE_ENGINE":
            return self._classify_source_reported(record, profile)

        target = ITEM_TARGETS.get(item_code)
        if not target:
            return self._unclassified(record, "RULE_TARGET_NOT_CONFIGURED")
        rules = self.rules_by_target.get(target, [])
        if not rules:
            return self._unclassified(record, "RULE_NOT_AVAILABLE")

        requires_sex = any(
            "SEX_FOR_CLINICAL_USE" in expression_fields(rule["expression"])
            for rule in rules
        )
        sex = str(record.get("sex_for_clinical_use") or "UNKNOWN").upper()
        if requires_sex and sex not in {"MALE", "FEMALE"}:
            return self._unclassified(record, "SEX_FOR_CLINICAL_USE_REQUIRED")

        values: dict[str, Any] = {}
        normalized_value: Any
        if item["value_type"] == "NUMERIC":
            if record.get("value_numeric") is None:
                return self._unclassified(record, "NUMERIC_VALUE_REQUIRED")
            try:
                normalized_value = decimal_value(record["value_numeric"])
            except (InvalidOperation, TypeError, ValueError):
                return self._unclassified(record, "INVALID_NUMERIC_VALUE")
            canonical_unit = normalize_unit(item.get("canonical_unit"))
            supplied_unit = normalize_unit(
                record.get("normalized_unit")
                or record.get("unit")
                or record.get("raw_unit")
            )
            if canonical_unit and supplied_unit is None:
                return self._unclassified(record, "UNIT_REQUIRED")
            if canonical_unit != supplied_unit:
                return self._unclassified(record, "UNIT_MISMATCH")
            values[item_code] = normalized_value
        else:
            normalized_value = normalize_code_value(
                item_code,
                record.get("value_text"),
            )
            if normalized_value is None:
                return self._unclassified(record, "CODE_VALUE_UNRECOGNIZED")
            if normalized_value not in item.get("allowed_values", []):
                return self._unclassified(
                    record,
                    "CODE_VALUE_NOT_ALLOWED",
                    normalized_value=normalized_value,
                )
            values[item_code] = normalized_value

        if requires_sex:
            values["SEX_FOR_CLINICAL_USE"] = sex

        matches = [
            rule
            for rule in rules
            if evaluate_expression(rule["expression"], values)
        ]
        if not matches:
            return self._unclassified(
                record,
                "OUTSIDE_DEFINED_OFFICIAL_RANGE",
                normalized_value=str(normalized_value),
            )
        rule = max(
            matches,
            key=lambda row: (row["priority"], row["severity_rank"]),
        )
        computed_status = rule["normalized_status"]
        reported_code = normalize_reported_code(
            item_code,
            record.get("reported_interpretation_code"),
        )
        mismatch = (
            reported_code in GENERIC_REPORTED_STATUSES
            and reported_code != computed_status
        )
        if mismatch:
            return self._result(
                record,
                classification_status="UNCLASSIFIED",
                decision_state="REVIEW_REQUIRED",
                reason_code="SOURCE_COMPUTED_MISMATCH",
                basis="OFFICIAL_RULE",
                rule=rule,
                normalized_value=str(normalized_value),
                reported_code=reported_code,
                source_computed_mismatch=True,
            )

        return self._result(
            record,
            classification_status=computed_status,
            decision_state="CLASSIFIED",
            reason_code="OFFICIAL_RULE_MATCH",
            basis="OFFICIAL_RULE",
            rule=rule,
            normalized_value=str(normalized_value),
            reported_code=reported_code,
        )
