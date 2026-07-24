#!/usr/bin/env python3
"""Classify health-screening JSONL with the integration-ready service layer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.domain.health_screening.classifier import DEFAULT_DATASET_PATH  # noqa: E402
from app.services.health_screening_service import (  # noqa: E402
    HealthScreeningService,
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def render_jsonl(records: list[dict[str, Any]]) -> str:
    return (
        "\n".join(
            json.dumps(record, ensure_ascii=False, separators=(",", ":"))
            for record in records
        )
        + "\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="User record JSONL")
    parser.add_argument("--output", type=Path, required=True, help="Classified JSONL")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET_PATH)
    args = parser.parse_args()

    service = HealthScreeningService.from_dataset(args.dataset)
    results = [
        result.model_dump(mode="json")
        for result in service.classify_many(load_jsonl(args.input))
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_jsonl(results), encoding="utf-8")
    classified = sum(
        result["decision_state"] == "CLASSIFIED" for result in results
    )
    review = sum(result["requires_review"] for result in results)
    print(
        "classified user screening records: "
        f"input={len(results)}, classified={classified}, review_required={review}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
