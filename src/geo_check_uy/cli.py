"""Interfaz de línea de comandos de geo-check-uy.

Fase 1: esqueleto instalable. Este módulo parsea los argumentos, lee el
JSON de entrada y devuelve exit codes (``0`` lectura OK, ``2`` error de
entrada/uso). Las reglas de validación llegan en la Fase 2 (exit ``1``) y
los reportes JSON/Markdown en la Fase 4.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__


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
    if args.format != "console" or args.output is not None:
        print(
            "geo-check-uy: error: los reportes JSON/Markdown llegan en la Fase 4; "
            "por ahora usá la consola (sin --format/--output)",
            file=sys.stderr,
        )
        return 2

    try:
        records = _load_records(args.input)
    except InputError as exc:
        print(f"geo-check-uy: error: {exc}", file=sys.stderr)
        return 2

    print(f"Archivo: {args.input}")
    print(f"Registros leídos: {len(records)}")
    print("Lectura OK. La validación de campos/coordenadas llega en la Fase 2.")
    return 0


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
        description="Lee un archivo JSON geográfico y lo valida (reglas desde la Fase 2).",
    )
    validate.add_argument("input", type=Path, metavar="ARCHIVO", help="JSON a validar")
    validate.add_argument(
        "--format",
        choices=("console", "json", "md"),
        default="console",
        help="Formato del reporte (json/md desde la Fase 4)",
    )
    validate.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Archivo donde escribir el reporte (desde la Fase 4)",
    )
    validate.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Que los warnings también corten con código 1 (desde la Fase 2)",
    )
    validate.set_defaults(func=_cmd_validate)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
