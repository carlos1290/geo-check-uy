"""Reglas de validación de registros geográficos (GEO001–GEO005 en Fase 2).

Los registros llegan ya normalizados por el lector de JSON (dicts). Las
reglas GEO006–GEO012 (invertidas, duplicados, departamentos, formato de
código postal, campos desconocidos) se suman en la Fase 3.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from .models import Issue, Severity, ValidationReport

REQUIRED_FIELDS = ("id", "nombre", "departamento", "lat", "lon")
REQUIRED_TEXT_FIELDS = ("nombre", "departamento")
OPTIONAL_TEXT_FIELDS = ("localidad",)

GLOBAL_LAT_RANGE = (-90.0, 90.0)
GLOBAL_LON_RANGE = (-180.0, 180.0)
# Bounding box aproximado de Uruguay (heurística, no límite político).
URUGUAY_LAT_RANGE = (-35.20, -29.90)
URUGUAY_LON_RANGE = (-58.70, -53.00)


def validate_records(records: Sequence[Mapping[str, Any]]) -> ValidationReport:
    """Aplica todas las reglas vigentes y devuelve el reporte completo."""
    issues: list[Issue] = []
    for record_number, record in enumerate(records, start=1):
        issues.extend(_validate_record(record_number, record))
    return ValidationReport(total_records=len(records), issues=issues)


def _validate_record(record_number: int, record: Mapping[str, Any]) -> list[Issue]:
    record_id = _extract_record_id(record)
    issues: list[Issue] = []

    def add(field_name: str | None, code: str, message: str, value: Any = None) -> None:
        issues.append(
            Issue(
                record_number=record_number,
                field=field_name,
                code=code,
                severity=Severity.ERROR,
                message=message,
                record_id=record_id,
                value=value,
            )
        )

    def present(field_name: str) -> bool:
        """True si el campo está y no es null (GEO001 ya lo reportó si falta)."""
        return field_name in record and record[field_name] is not None

    # GEO001: campos obligatorios ausentes o null.
    for field_name in REQUIRED_FIELDS:
        if not present(field_name):
            add(field_name, "GEO001", "campo obligatorio ausente")

    # `id`: string o entero (GEO002/GEO003).
    if present("id"):
        _check_id(record["id"], add)

    # Campos de texto obligatorios y opcionales (GEO002/GEO003).
    for field_name in REQUIRED_TEXT_FIELDS:
        if present(field_name):
            _check_text(field_name, record[field_name], add)
    for field_name in OPTIONAL_TEXT_FIELDS:
        if present(field_name):
            _check_text(field_name, record[field_name], add)

    # Coordenadas: tipo, rango global y bbox de Uruguay (GEO002/GEO004/GEO005).
    if present("lat"):
        _check_coordinate("lat", record["lat"], GLOBAL_LAT_RANGE, URUGUAY_LAT_RANGE, add)
    if present("lon"):
        _check_coordinate("lon", record["lon"], GLOBAL_LON_RANGE, URUGUAY_LON_RANGE, add)

    # Código postal opcional: en Fase 2 solo se chequea el tipo (GEO011 va en Fase 3).
    if present("codigo_postal") and not isinstance(record["codigo_postal"], str):
        add(
            "codigo_postal",
            "GEO002",
            "codigo_postal debe ser un string",
            record["codigo_postal"],
        )

    return issues


def _extract_record_id(record: Mapping[str, Any]) -> str | None:
    value = record.get("id")
    if isinstance(value, bool):
        return None
    if isinstance(value, (str, int)):
        return str(value)
    return None


def _check_id(value: Any, add) -> None:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        add("id", "GEO002", "id debe ser un string o un número entero", value)
    elif isinstance(value, str) and not value.strip():
        add("id", "GEO003", "id está vacío o solo tiene espacios", value)


def _check_text(field_name: str, value: Any, add) -> None:
    if not isinstance(value, str):
        add(field_name, "GEO002", f"{field_name} debe ser un string", value)
    elif not value.strip():
        add(field_name, "GEO003", f"{field_name} está vacío o solo tiene espacios", value)


def _check_coordinate(field_name, value, global_range, bbox_range, add) -> None:
    # bool es subclase de int en Python: True/False no son coordenadas válidas.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        add(field_name, "GEO002", f"{field_name} debe ser un número JSON", value)
        return
    if isinstance(value, float) and not math.isfinite(value):
        add(field_name, "GEO002", f"{field_name} debe ser un número finito", value)
        return
    global_lo, global_hi = global_range
    if not global_lo <= value <= global_hi:
        add(
            field_name,
            "GEO004",
            f"{field_name}={value} está fuera del rango global [{global_lo:g}, {global_hi:g}]",
            value,
        )
        return
    bbox_lo, bbox_hi = bbox_range
    if not bbox_lo <= value <= bbox_hi:
        add(
            field_name,
            "GEO005",
            f"{field_name}={value} está fuera de Uruguay (bbox aprox. "
            f"[{bbox_lo:g}, {bbox_hi:g}])",
            value,
        )
