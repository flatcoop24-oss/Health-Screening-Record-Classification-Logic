"""Evaluate normalized official-rule expressions deterministically."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def expression_fields(expression: dict[str, Any]) -> set[str]:
    if "field" in expression:
        return {expression["field"]}
    fields: set[str] = set()
    for key in ("all", "any"):
        for child in expression.get(key, []):
            fields.update(expression_fields(child))
    if "not" in expression:
        fields.update(expression_fields(expression["not"]))
    return fields


def decimal_value(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise InvalidOperation
    return Decimal(str(value))


def evaluate_expression(
    expression: dict[str, Any],
    values: dict[str, Any],
) -> bool:
    if "all" in expression:
        return all(evaluate_expression(child, values) for child in expression["all"])
    if "any" in expression:
        return any(evaluate_expression(child, values) for child in expression["any"])
    if "not" in expression:
        return not evaluate_expression(expression["not"], values)

    field = expression["field"]
    if field not in values or values[field] is None:
        return False
    actual = values[field]
    expected = expression["value"]
    op = expression["op"]

    if op == "eq":
        return actual == expected
    if op == "in":
        return actual in expected

    try:
        left = decimal_value(actual)
        right = decimal_value(expected)
    except (InvalidOperation, TypeError, ValueError):
        return False
    return {
        "lt": left < right,
        "lte": left <= right,
        "gt": left > right,
        "gte": left >= right,
    }[op]
