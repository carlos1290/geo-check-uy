"""Reporte JSON machine-readable para scripts y CI."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .. import __version__
from ..models import ValidationReport
from . import build_summary, format_timestamp, json_safe


def build_report_dict(
    report: ValidationReport,
    *,
    input_file: str | Path,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Arma el dict del reporte (separado para poder testearlo sin reloj)."""
    timestamp = generated_at or datetime.now(UTC)
    return {
        "metadata": {
            "herramienta": "geo-check-uy",
            "version": __version__,
            "generado_en": format_timestamp(timestamp),
            "archivo": str(input_file),
        },
        "conteos": {
            "total_registros": report.total_records,
            "registros_limpios": report.clean_records,
            "registros_con_errores": report.records_with_errors,
            "errores": report.error_count,
            "advertencias": report.warning_count,
        },
        "resumen_por_regla": build_summary(report),
        "issues": [
            {
                "registro": issue.record_number,
                "id": issue.record_id,
                "campo": issue.field,
                "codigo": issue.code,
                "severidad": str(issue.severity),
                "mensaje": issue.message,
                "valor": json_safe(issue.value),
            }
            for issue in report.issues
        ],
    }


def render_json(
    report: ValidationReport,
    *,
    input_file: str | Path,
    generated_at: datetime | None = None,
) -> str:
    """Devuelve el reporte JSON como texto (terminado en salto de línea)."""
    data = build_report_dict(
        report, input_file=input_file, generated_at=generated_at
    )
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
