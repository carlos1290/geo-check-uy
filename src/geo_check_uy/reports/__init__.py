"""Renderizado de reportes (consola, JSON y Markdown)."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any

from ..models import ValidationReport

SEVERITY_LABELS = {"error": "error", "warning": "warning"}


def build_summary(report: ValidationReport) -> list[dict[str, Any]]:
    """Conteo por código, ordenado por código (salida determinista)."""
    counts: dict[str, int] = {}
    severities: dict[str, str] = {}
    for issue in report.issues:
        counts[issue.code] = counts.get(issue.code, 0) + 1
        severities[issue.code] = str(issue.severity)
    return [
        {
            "codigo": code,
            "severidad": SEVERITY_LABELS.get(severities[code], severities[code]),
            "cantidad": counts[code],
        }
        for code in sorted(counts)
    ]


def format_timestamp(value: datetime) -> str:
    """ISO 8601 en UTC con sufijo Z y resolución de segundos."""
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def json_safe(value: Any) -> Any:
    """Convierte valores crudos en algo serializable por JSON estricto.

    ``json.loads`` acepta ``NaN``/``Infinity`` pero ``json.dumps`` con
    ``allow_nan=False`` no: los numéricos no finitos se convierten a string.
    """
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, bool)):
        return value
    return str(value)


__all__ = ["build_summary", "format_timestamp", "json_safe"]
