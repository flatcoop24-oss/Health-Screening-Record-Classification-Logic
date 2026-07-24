"""Normalize source units and categorical health-screening values."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from .constants import GENERIC_REPORTED_STATUSES


UNIT_ALIASES = {
    "g/dl": "g/dl",
    "mg/dl": "mg/dl",
    "u/l": "u/l",
    "iu/l": "u/l",
    "ml/min/1.73m2": "ml/min/1.73m2",
    "ml/min/1.73㎡": "ml/min/1.73m2",
}

URINE_PROTEIN_ALIASES = {
    "negative": "NEGATIVE",
    "neg": "NEGATIVE",
    "음성": "NEGATIVE",
    "-": "NEGATIVE",
    "trace": "TRACE",
    "약양성": "TRACE",
    "±": "TRACE",
    "+-": "TRACE",
    "positive1": "POSITIVE_1",
    "1+": "POSITIVE_1",
    "+1": "POSITIVE_1",
    "+": "POSITIVE_1",
    "양성": "POSITIVE_1",
    "positive2": "POSITIVE_2",
    "2+": "POSITIVE_2",
    "+2": "POSITIVE_2",
    "positive3": "POSITIVE_3",
    "3+": "POSITIVE_3",
    "+3": "POSITIVE_3",
    "positive4": "POSITIVE_4",
    "4+": "POSITIVE_4",
    "+4": "POSITIVE_4",
}

HEPATITIS_C_ALIASES = {
    "negative": "HEPATITIS_C_ANTIBODY_ABSENT",
    "neg": "HEPATITIS_C_ANTIBODY_ABSENT",
    "음성": "HEPATITIS_C_ANTIBODY_ABSENT",
    "항체없음": "HEPATITIS_C_ANTIBODY_ABSENT",
    "없음": "HEPATITIS_C_ANTIBODY_ABSENT",
    "hepatitiscantibodyabsent": "HEPATITIS_C_ANTIBODY_ABSENT",
    "positive": "HEPATITIS_C_ANTIBODY_PRESENT",
    "pos": "HEPATITIS_C_ANTIBODY_PRESENT",
    "양성": "HEPATITIS_C_ANTIBODY_PRESENT",
    "항체있음": "HEPATITIS_C_ANTIBODY_PRESENT",
    "있음": "HEPATITIS_C_ANTIBODY_PRESENT",
    "hepatitiscantibodypresent": "HEPATITIS_C_ANTIBODY_PRESENT",
    "indeterminate": "INDETERMINATE",
    "판정보류": "INDETERMINATE",
}

HEPATITIS_B_ALIASES = {
    "hepatitisbcarriersuspected": "HEPATITIS_B_CARRIER_SUSPECTED",
    "b형간염보유자의심": "HEPATITIS_B_CARRIER_SUSPECTED",
    "hepatitisbantibodypresent": "HEPATITIS_B_ANTIBODY_PRESENT",
    "항체있음": "HEPATITIS_B_ANTIBODY_PRESENT",
    "hepatitisbantibodyabsent": "HEPATITIS_B_ANTIBODY_ABSENT",
    "항체없음": "HEPATITIS_B_ANTIBODY_ABSENT",
    "hepatitisbpending": "HEPATITIS_B_PENDING",
    "판정보류": "HEPATITIS_B_PENDING",
}


def normalize_token(value: Any) -> str:
    if value is None:
        return ""
    normalized = unicodedata.normalize("NFKC", str(value)).strip().lower()
    return re.sub(r"[\s_()\[\]{}·.,:/-]+", "", normalized)


def normalize_unit(value: Any) -> str | None:
    if value is None:
        return None
    normalized = unicodedata.normalize("NFKC", str(value)).strip().lower()
    normalized = re.sub(r"\s+", "", normalized)
    normalized = normalized.replace("㎎", "mg").replace("㎗", "dl")
    normalized = normalized.replace("㎡", "m2")
    return UNIT_ALIASES.get(normalized, normalized)


def normalize_reported_code(item_code: str, value: Any) -> str | None:
    if value is None:
        return None
    raw = str(value).strip().upper()
    if raw in GENERIC_REPORTED_STATUSES:
        return raw
    token = normalize_token(value)
    if item_code == "HEPATITIS_C_ANTIBODY":
        return HEPATITIS_C_ALIASES.get(token)
    if item_code in {
        "HEPATITIS_B_SURFACE_ANTIGEN",
        "HEPATITIS_B_SURFACE_ANTIBODY",
    }:
        return HEPATITIS_B_ALIASES.get(token)
    return raw if re.fullmatch(r"[A-Z][A-Z0-9_]*", raw) else None


def normalize_code_value(item_code: str, value: Any) -> str | None:
    if value is None:
        return None
    if item_code == "URINE_PROTEIN":
        raw_display = unicodedata.normalize("NFKC", str(value)).strip()
        raw = raw_display.upper()
        if raw in {
            "NEGATIVE",
            "TRACE",
            "POSITIVE_1",
            "POSITIVE_2",
            "POSITIVE_3",
            "POSITIVE_4",
        }:
            return raw
        symbols = {
            "-",
            "±",
            "+-",
            "+",
            "1+",
            "+1",
            "2+",
            "+2",
            "3+",
            "+3",
            "4+",
            "+4",
        }
        if raw_display in symbols:
            return URINE_PROTEIN_ALIASES[raw_display]
        return URINE_PROTEIN_ALIASES.get(normalize_token(value))
    return str(value).strip().upper()
