"""Reglas de validación de registros geográficos (catálogo GEO001–GEO013).

Cada registro crudo se normaliza primero (aliases → campos canónicos, ver
``normalize``) y después se le aplican las reglas por registro y las
reglas entre registros (duplicados). Las incidencias se devuelven ordenadas
por registro y código, de forma determinista.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from .geo import haversine_m
from .models import Issue, Severity, ValidationReport
from .normalize import (
    canonical_department,
    coordinates_key,
    id_key,
    name_department_key,
    normalize_record,
    suggest_department,
)

REQUIRED_FIELDS = ("id", "nombre", "departamento", "lat", "lon")
REQUIRED_TEXT_FIELDS = ("nombre", "departamento")
OPTIONAL_TEXT_FIELDS = ("localidad",)

GLOBAL_LAT_RANGE = (-90.0, 90.0)
GLOBAL_LON_RANGE = (-180.0, 180.0)
# Bounding box aproximado de Uruguay (heurística, no límite político).
URUGUAY_LAT_RANGE = (-35.20, -29.90)
URUGUAY_LON_RANGE = (-58.70, -53.00)

_POSTAL_CODE_RE = re.compile(r"[0-9]{5}")

# Distancia por defecto para el warning de duplicados cercanos (GEO013).
DEFAULT_NEARBY_THRESHOLD_M = 50.0


def validate_records(
    records: Sequence[Mapping[str, Any]],
    *,
    nearby_threshold_m: float = DEFAULT_NEARBY_THRESHOLD_M,
) -> ValidationReport:
    """Normaliza y valida un dataset completo.

    ``nearby_threshold_m=0`` desactiva GEO013 (duplicados por cercanía).
    """
    issues: list[Issue] = []
    normalized: list[dict[str, Any]] = []

    for record_number, raw_record in enumerate(records, start=1):
        result = normalize_record(raw_record)
        normalized.append(result.data)
        issues.extend(_validate_record(record_number, result.data))
        issues.extend(
            _normalization_issues(record_number, result.data, raw_record, result)
        )

    issues.extend(_check_duplicates(normalized))
    if nearby_threshold_m > 0:
        issues.extend(_check_nearby_duplicates(normalized, nearby_threshold_m))
    issues.sort(key=lambda issue: (issue.record_number, issue.code, issue.field or ""))
    return ValidationReport(total_records=len(records), issues=issues)


def _validate_record(record_number: int, record: Mapping[str, Any]) -> list[Issue]:
    record_id = _extract_record_id(record)
    issues: list[Issue] = []

    def add(
        field_name: str | None,
        code: str,
        message: str,
        value: Any = None,
        severity: Severity = Severity.ERROR,
    ) -> None:
        issues.append(
            Issue(
                record_number=record_number,
                field=field_name,
                code=code,
                severity=severity,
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

    # GEO010: departamento inexistente (solo si el tipo ya pasó GEO002/GEO003).
    if present("departamento"):
        _check_department(record["departamento"], add)

    # Coordenadas: invertidas (GEO006), tipo, rango global y bbox (GEO002/004/005).
    inverted = _looks_inverted(record.get("lat"), record.get("lon"))
    if inverted:
        add(
            None,
            "GEO006",
            f"lat/lon parecen estar invertidas (lat={record['lat']}, "
            f"lon={record['lon']}); probablemente deben intercambiarse",
        )
    if present("lat"):
        _check_coordinate(
            "lat",
            record["lat"],
            GLOBAL_LAT_RANGE,
            URUGUAY_LAT_RANGE,
            add,
            suppress_bbox=inverted,
        )
    if present("lon"):
        _check_coordinate(
            "lon",
            record["lon"],
            GLOBAL_LON_RANGE,
            URUGUAY_LON_RANGE,
            add,
            suppress_bbox=inverted,
        )

    # Código postal opcional: tipo (GEO002) y formato de 5 dígitos (GEO011).
    if present("codigo_postal"):
        _check_postal_code(record["codigo_postal"], add)

    return issues


def _normalization_issues(
    record_number: int,
    normalized: dict[str, Any],
    raw_record: Mapping[str, Any],
    result,
) -> list[Issue]:
    """GEO012: campos desconocidos y conflictos campo/alias."""
    record_id = _extract_record_id(normalized)
    issues: list[Issue] = []
    for field_name in result.unknown_fields:
        issues.append(
            Issue(
                record_number=record_number,
                field=field_name,
                code="GEO012",
                severity=Severity.WARNING,
                message=f"campo desconocido: {field_name}",
                record_id=record_id,
                value=raw_record.get(field_name),
            )
        )
    for canonical, alias in result.alias_conflicts:
        issues.append(
            Issue(
                record_number=record_number,
                field=canonical,
                code="GEO012",
                severity=Severity.WARNING,
                message=(
                    f"campo y alias presentes ({canonical} y {alias}); "
                    "se usa el campo canónico"
                ),
                record_id=record_id,
            )
        )
    return issues


def _check_duplicates(records: list[dict[str, Any]]) -> list[Issue]:
    """GEO007 (id), GEO008 (nombre+departamento) y GEO009 (coordenadas)."""
    issues: list[Issue] = []
    seen_ids: dict[str, int] = {}
    seen_names: dict[tuple[str, str], int] = {}
    seen_coordinates: dict[tuple[float, float], int] = {}

    for record_number, record in enumerate(records, start=1):
        record_id = _extract_record_id(record)

        key_id = id_key(record.get("id"))
        if key_id is not None:
            if key_id in seen_ids:
                issues.append(
                    Issue(
                        record_number=record_number,
                        field="id",
                        code="GEO007",
                        severity=Severity.ERROR,
                        message=(
                            f"id duplicado (primero en el registro {seen_ids[key_id]})"
                        ),
                        record_id=record_id,
                        value=record.get("id"),
                    )
                )
            else:
                seen_ids[key_id] = record_number

        key_name = name_department_key(record)
        if key_name is not None:
            if key_name in seen_names:
                issues.append(
                    Issue(
                        record_number=record_number,
                        field="nombre",
                        code="GEO008",
                        severity=Severity.WARNING,
                        message=(
                            "nombre+departamento duplicado "
                            f"(primero en el registro {seen_names[key_name]})"
                        ),
                        record_id=record_id,
                        value=record.get("nombre"),
                    )
                )
            else:
                seen_names[key_name] = record_number

        key_coordinates = coordinates_key(record)
        if key_coordinates is not None:
            if key_coordinates in seen_coordinates:
                lat, lon = key_coordinates
                issues.append(
                    Issue(
                        record_number=record_number,
                        field=None,
                        code="GEO009",
                        severity=Severity.WARNING,
                        message=(
                            f"coordenadas duplicadas ({lat:g}, {lon:g}) "
                            f"(primero en el registro {seen_coordinates[key_coordinates]})"
                        ),
                        record_id=record_id,
                    )
                )
            else:
                seen_coordinates[key_coordinates] = record_number

    return issues


def _check_nearby_duplicates(
    records: list[dict[str, Any]], threshold_m: float
) -> list[Issue]:
    """GEO013: coord. muy cercanas pero no idénticas (warning).

    Las coords exactas ya las cubre GEO009; acá solo se compara cada par
    con distancia > 0. Cada registro se reporta como máximo una vez.
    """
    points: list[tuple[int, str | None, float, float]] = []
    for number, record in enumerate(records, start=1):
        key = coordinates_key(record)
        if key is not None:
            points.append((number, _extract_record_id(record), *key))

    issues: list[Issue] = []
    reported: set[int] = set()
    for index, (number, record_id, lat, lon) in enumerate(points):
        for other_number, other_id, other_lat, other_lon in points[index + 1 :]:
            if other_number in reported or (lat, lon) == (other_lat, other_lon):
                continue
            distance = haversine_m(lat, lon, other_lat, other_lon)
            if distance <= threshold_m:
                issues.append(
                    Issue(
                        record_number=other_number,
                        field=None,
                        code="GEO013",
                        severity=Severity.WARNING,
                        message=(
                            f"coordenadas a {distance:.0f} m del registro {number} "
                            f"(≤ {threshold_m:.0f} m); revisar posible duplicado"
                        ),
                        record_id=other_id,
                    )
                )
                reported.add(other_number)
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


def _check_department(value: Any, add) -> None:
    if not isinstance(value, str) or not value.strip():
        return  # GEO002/GEO003 ya lo cubren.
    if canonical_department(value) is None:
        message = f"departamento inexistente: {value!r}"
        suggestion = suggest_department(value)
        if suggestion is not None:
            message += f"; ¿quisiste decir {suggestion}?"
        add("departamento", "GEO010", message, value)


def _check_postal_code(value: Any, add) -> None:
    if not isinstance(value, str):
        add("codigo_postal", "GEO002", "codigo_postal debe ser un string", value)
    elif _POSTAL_CODE_RE.fullmatch(value) is None:
        add(
            "codigo_postal",
            "GEO011",
            "codigo_postal debe tener exactamente 5 dígitos",
            value,
            severity=Severity.WARNING,
        )


def _looks_inverted(lat: Any, lon: Any) -> bool:
    """True si (lat, lon) encaja en los rangos uruguayos intercambiados."""
    for value in (lat, lon):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if isinstance(value, float) and not math.isfinite(value):
            return False
    lat_in_lon_range = URUGUAY_LON_RANGE[0] <= lat <= URUGUAY_LON_RANGE[1]
    lon_in_lat_range = URUGUAY_LAT_RANGE[0] <= lon <= URUGUAY_LAT_RANGE[1]
    return lat_in_lon_range and lon_in_lat_range


def _check_coordinate(field_name, value, global_range, bbox_range, add, *, suppress_bbox=False) -> None:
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
    if suppress_bbox:
        return  # GEO006 (lat/lon invertidas) ya reportó el problema.
    bbox_lo, bbox_hi = bbox_range
    if not bbox_lo <= value <= bbox_hi:
        add(
            field_name,
            "GEO005",
            f"{field_name}={value} está fuera de Uruguay (bbox aprox. "
            f"[{bbox_lo:g}, {bbox_hi:g}])",
            value,
        )
