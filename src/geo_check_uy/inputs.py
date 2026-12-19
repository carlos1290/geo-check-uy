"""Lectores de datos de entrada: JSON, CSV y GeoJSON.

Todos los loaders devuelven la misma estructura interna (lista de dicts con
nombres de campo canónicos o aliases), que después consume ``validator``.
Los errores de entrada se reportan con ``InputError`` para que la CLI
devuelva exit code 2.
"""

from __future__ import annotations

import csv
import io
import json
from enum import StrEnum
from pathlib import Path
from typing import Any

REQUIRED_TEXT_COLUMNS = ("id", "nombre", "departamento", "dept")
NUMERIC_COLUMNS = (
    "lat",
    "lon",
    "latitud",
    "latitude",
    "lng",
    "longitud",
    "longitude",
)


class InputError(ValueError):
    """El archivo de entrada no cumple el contrato del formato elegido."""


class InputFormat(StrEnum):
    JSON = "json"
    CSV = "csv"
    GEOJSON = "geojson"


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise InputError(f"no se encontró el archivo: {path}") from exc
    except IsADirectoryError as exc:
        raise InputError(f"la ruta es un directorio, no un archivo: {path}") from exc
    except UnicodeDecodeError as exc:
        raise InputError(f"no se pudo decodificar el archivo como UTF-8: {path}") from exc
    except OSError as exc:
        raise InputError(f"no se pudo leer el archivo {path}: {exc}") from exc


def detect_format(path: Path) -> InputFormat:
    """Detecta el formato por extensión; para .json distingue GeoJSON."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return InputFormat.CSV
    if suffix == ".geojson":
        return InputFormat.GEOJSON
    if suffix != ".json":
        raise InputError(
            f"no se puede detectar el formato de {path} por su extensión; "
            "usá --input-format json|csv|geojson"
        )

    text = _read_text(path)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(
            f"JSON inválido en {path} (línea {exc.lineno}, columna {exc.colno}): {exc.msg}"
        ) from exc
    if isinstance(data, dict) and data.get("type") in ("FeatureCollection", "Feature"):
        return InputFormat.GEOJSON
    return InputFormat.JSON


def load_records(path: Path, input_format: InputFormat | str = "auto") -> list[dict]:
    """Lee ``path`` y devuelve los registros normalizados a dict planos."""
    fmt = detect_format(path) if input_format == "auto" else InputFormat(input_format)
    text = _read_text(path)
    if fmt is InputFormat.CSV:
        return _load_csv(text, path)
    if fmt is InputFormat.GEOJSON:
        return _load_geojson(text, path)
    return _load_json(text, path)


def _load_json(text: str, path: Path) -> list[dict]:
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
    _check_objects(records, path)
    return records


def _load_csv(text: str, path: Path) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise InputError(f"CSV vacío: {path} (falta la fila de encabezados)")
    reader.fieldnames = [
        name.strip() if isinstance(name, str) else name for name in reader.fieldnames
    ]

    records: list[dict[str, Any]] = []
    for row in reader:
        record: dict[str, Any] = {}
        for key, value in row.items():
            if key is None or value is None:
                continue
            value = value.strip()
            if not value:
                # En CSV una celda vacía de un campo opcional significa "ausente";
                # en los obligatorios se conserva para que GEO003 lo reporte.
                if key in REQUIRED_TEXT_COLUMNS or key in NUMERIC_COLUMNS:
                    record[key] = ""
                continue
            if key in NUMERIC_COLUMNS:
                try:
                    record[key] = float(value)
                except ValueError:
                    record[key] = value  # GEO002 lo reporta con el valor original
            else:
                record[key] = value
        if record:
            records.append(record)
    return records


def _load_geojson(text: str, path: Path) -> list[dict]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(
            f"GeoJSON inválido en {path} (línea {exc.lineno}, columna {exc.colno}): {exc.msg}"
        ) from exc
    if not isinstance(data, dict) or data.get("type") not in ("FeatureCollection", "Feature"):
        raise InputError("el GeoJSON debe ser un FeatureCollection o un Feature")

    features = data["features"] if data["type"] == "FeatureCollection" else [data]
    if not isinstance(features, list):
        raise InputError("GeoJSON FeatureCollection: 'features' debe ser una lista")

    records: list[dict[str, Any]] = []
    for index, feature in enumerate(features, start=1):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise InputError(f"el elemento {index} no es un Feature de GeoJSON")
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") != "Point":
            raise InputError(f"el Feature {index} no tiene geometría Point (no soportada aún)")
        coordinates = geometry.get("coordinates")
        if not isinstance(coordinates, (list, tuple)) or len(coordinates) < 2:
            raise InputError(f"el Feature {index} tiene coordenadas inválidas")
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise InputError(f"el Feature {index} tiene 'properties' inválidas")

        record = dict(properties)
        if "id" not in record and feature.get("id") is not None:
            record["id"] = feature["id"]
        # GeoJSON usa [lon, lat] según RFC 7946; si están invertidas, GEO006 lo detecta.
        record.setdefault("lon", coordinates[0])
        record.setdefault("lat", coordinates[1])
        records.append(record)
    return records


def _check_objects(records: list[Any], path: Path) -> None:
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise InputError(
                f"el registro {index} no es un objeto JSON (es {type(record).__name__})"
            )
