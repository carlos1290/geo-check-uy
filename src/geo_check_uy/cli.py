"""Interfaz de línea de comandos de geo-check-uy.

Este módulo parsea los argumentos, lee JSON/CSV/GeoJSON, aplica las reglas
de validación vigentes, renderiza el reporte pedido y devuelve exit codes
(``0`` sin errores, ``1`` con errores de validación, ``2`` error de
entrada/uso).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .inputs import InputError, load_records
from .models import ValidationReport
from .reports.json_report import render_json
from .reports.markdown_report import render_markdown
from .validator import validate_records


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        records = load_records(args.input, args.input_format)
    except InputError as exc:
        print(f"geo-check-uy: error: {exc}", file=sys.stderr)
        return 2

    report = validate_records(
        records, nearby_threshold_m=args.nearby_threshold_m
    )
    if args.format == "json":
        text = render_json(report, input_file=args.input)
    elif args.format == "md":
        text = render_markdown(report, input_file=args.input)
    else:
        text = _render_console(report, args.input)

    if args.output is None:
        sys.stdout.write(text)
    else:
        try:
            args.output.write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"geo-check-uy: error: no se pudo escribir {args.output}: {exc}", file=sys.stderr)
            return 2
        print(f"Reporte {args.format} escrito en: {args.output}", file=sys.stderr)
    return report.exit_code(strict_warnings=args.strict_warnings)


def _render_console(report: ValidationReport, input_file: Path) -> str:
    """Detalle por consola de las incidencias y línea de resumen."""
    lines = [
        f"Archivo: {input_file}",
        f"Registros leídos: {report.total_records}",
    ]
    if not report.issues:
        lines.append("OK: sin incidencias encontradas.")
    else:
        for issue in report.issues:
            id_suffix = f" (id={issue.record_id})" if issue.record_id else ""
            value_suffix = f" (valor: {issue.value!r})" if issue.value is not None else ""
            field_label = issue.field if issue.field else "-"
            lines.append(
                f"Registro {issue.record_number}{id_suffix} [{issue.code}] "
                f"{field_label}: {issue.message}{value_suffix}"
            )
    lines.append(
        f"Resumen: {report.total_records} registros, "
        f"{report.clean_records} sin incidencias, "
        f"{report.records_with_errors} con errores, "
        f"{report.error_count} errores, {report.warning_count} advertencias"
    )
    return "\n".join(lines) + "\n"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="geo-check-uy",
        description=(
            "Valida datos geográficos de Uruguay en JSON, CSV o GeoJSON "
            "(campos, duplicados y coordenadas) y genera un reporte."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"geo-check-uy {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    validate = subparsers.add_parser(
        "validate",
        help="Lee un archivo geográfico y lo valida",
        description="Lee JSON, CSV o GeoJSON, lo valida y genera un reporte.",
    )
    validate.add_argument("input", type=Path, metavar="ARCHIVO", help="Archivo a validar")
    validate.add_argument(
        "--input-format",
        choices=("auto", "json", "csv", "geojson"),
        default="auto",
        help="Formato de entrada (por defecto: detectar por extensión/contenido)",
    )
    validate.add_argument(
        "--nearby-threshold-m",
        type=float,
        default=50.0,
        metavar="METROS",
        help="Distancia máxima para el warning GEO013 de duplicados cercanos (0 desactiva)",
    )
    validate.add_argument(
        "--format",
        choices=("console", "json", "md"),
        default="console",
        help="Formato del reporte",
    )
    validate.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Archivo donde escribir el reporte (por defecto: stdout)",
    )
    validate.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Que las advertencias también corten con código 1",
    )
    validate.set_defaults(func=_cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
