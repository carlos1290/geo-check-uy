"""Reporte Markdown listo para issues/PRs de GitHub."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from .. import __version__
from ..models import ValidationReport
from . import build_summary, format_timestamp, json_safe


def _cell(value: object) -> str:
    """Valor apto para una celda de tabla Markdown."""
    if value is None:
        return ""
    text = str(value).replace("|", "\\|").replace("\n", "<br>").strip()
    return text if text else ""


def render_markdown(
    report: ValidationReport,
    *,
    input_file: str | Path,
    generated_at: datetime | None = None,
) -> str:
    """Devuelve el reporte Markdown como texto (terminado en salto de línea)."""
    timestamp = generated_at or datetime.now(UTC)
    lines = [
        "# Reporte geo-check-uy",
        "",
        f"- Archivo: `{input_file}`",
        f"- Generado: {format_timestamp(timestamp)}",
        f"- Versión: {__version__}",
        "",
        "## Resumen",
        "",
        "| Métrica | Valor |",
        "| --- | --- |",
        f"| Registros | {report.total_records} |",
        f"| Sin incidencias | {report.clean_records} |",
        f"| Con errores | {report.records_with_errors} |",
        f"| Errores | {report.error_count} |",
        f"| Advertencias | {report.warning_count} |",
        "",
        "## Resumen por regla",
        "",
    ]

    summary = build_summary(report)
    if summary:
        lines.extend(["| Código | Severidad | Cantidad |", "| --- | --- | --- |"])
        lines.extend(
            f"| `{item['codigo']}` | {item['severidad']} | {item['cantidad']} |"
            for item in summary
        )
    else:
        lines.append("Sin incidencias.")

    lines.extend(["", "## Incidencias", ""])
    if report.issues:
        lines.extend(
            [
                "| Registro | ID | Código | Campo | Severidad | Mensaje | Valor |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for issue in report.issues:
            value = "" if issue.value is None else json.dumps(
                json_safe(issue.value), ensure_ascii=False
            )
            lines.append(
                f"| {issue.record_number} | {_cell(issue.record_id)} | `{issue.code}` | "
                f"{_cell(issue.field)} | {issue.severity} | {_cell(issue.message)} | "
                f"{_cell(value)} |"
            )
    else:
        lines.append("Sin incidencias.")

    return "\n".join(lines) + "\n"
