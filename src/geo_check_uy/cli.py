"""Interfaz de línea de comandos de geo-check-uy.

Este módulo parsea los argumentos, lee el JSON de entrada, aplica las
reglas de validación vigentes, renderiza el reporte pedido y devuelve
exit codes (``0`` sin errores, ``1`` con errores de validación, ``2``
error de entrada/uso).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .models import ValidationReport
from .reports.json_report import render_json
from .reports.markdown_report import render_markdown
from .validator import validate_records


class InputError(ValueError):
    """El archivo de entrada no cumple el contrato de Fase 0."""


def _load_records(path: Path) -> list[dict]:
    """Lee el JSON y devuelve la lista de registros (dicts)."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise InputError(f"no se encontró el archivo: {path}") from exc
    except IsADirectoryError as exc:
        raise InputError(f"la ruta es un directorio, no un archivo: {path}") from exc
    except UnicodeDecodeError as exc:
        raise InputError(f"no se pudo decodificar el archivo como UTF-8: {path}") from exc
    except OSError as exc:
        raise InputError(f"no se pudo leer el archivo {path}: {exc}") from exc

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(
            f"JSON inválido en {path} (línea {exc.lineno}, columna {exc.colno}): {exc.msg}"
        ) from exc

    if isinstance(data, list):
        records = data
    elif isinstance(data, dict) and isinstance(data.get("data"), list):
        records = data["data"]
    else:
        raise InputError(
            "la raíz del JSON debe ser un array de registros o un objeto {\"data\": [...]}"
        )

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise InputError(
                f"el registro {index} no es un objeto JSON (es {type(record).__name__})"
            )
    return records


def _cmd_validate(args: argparse.Namespace) -> int:
    try:
        records = _load_records(args.input)
    except InputError as exc:
        print(f"geo-check-uy: error: {exc}", file=sys.stderr)
        return 2

    report = validate_records(records)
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
            "Valida datos geográficos de Uruguay en JSON "
            "(campos, duplicados y coordenadas) y genera un reporte."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"geo-check-uy {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    validate = subparsers.add_parser(
        "validate",
        help="Lee un JSON geográfico y lo valida",
        description="Lee un archivo JSON geográfico, lo valida y genera un reporte.",
    )
    validate.add_argument("input", type=Path, metavar="ARCHIVO", help="JSON a validar")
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
