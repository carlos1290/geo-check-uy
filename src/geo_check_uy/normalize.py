"""Normalización de registros: aliases de campos y texto en español.

La normalización convierte cada registro crudo en un dict con nombres de
campo canónicos, y expone las claves normalizadas que usan las reglas de
duplicados y de departamentos. No valida: eso es trabajo de ``validator``.
"""

from __future__ import annotations

import difflib
import math
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

CANONICAL_FIELDS = (
    "id",
    "nombre",
    "departamento",
    "localidad",
    "lat",
    "lon",
    "codigo_postal",
)

# Alias aceptados por campo canónico, en orden de preferencia.
ALIASES_BY_FIELD: dict[str, tuple[str, ...]] = {
    "lat": ("latitud", "latitude"),
    "lon": ("lng", "longitud", "longitude"),
    "departamento": ("dept",),
    "codigo_postal": ("cp",),
}

FIELD_ALIASES: dict[str, str] = {
    alias: canonical
    for canonical, aliases in ALIASES_BY_FIELD.items()
    for alias in aliases
}

DEPARTMENTS = (
    "Artigas",
    "Canelones",
    "Cerro Largo",
    "Colonia",
    "Durazno",
    "Flores",
    "Florida",
    "Lavalleja",
    "Maldonado",
    "Montevideo",
    "Paysandú",
    "Río Negro",
    "Rivera",
    "Rocha",
    "Salto",
    "San José",
    "Soriano",
    "Tacuarembó",
    "Treinta y Tres",
)


@dataclass(frozen=True)
class NormalizedRecord:
    """Registro con campos canónicos y notas de la normalización."""

    data: dict[str, Any]
    # Pares (campo canónico, alias conflictivo) cuando vienen ambos.
    alias_conflicts: list[tuple[str, str]] = field(default_factory=list)
    # Claves que no son ni canónicas ni alias conocidos (posibles typos).
    unknown_fields: list[str] = field(default_factory=list)


def normalize_text_key(value: str) -> str:
    """Clave comparable: sin tildes, en minúsculas y sin espacios de más."""
    decomposed = unicodedata.normalize("NFD", value)
    without_accents = "".join(
        char for char in decomposed if unicodedata.category(char) != "Mn"
    )
    return re.sub(r"\s+", " ", without_accents.lower()).strip()


_DEPARTMENT_KEYS: tuple[tuple[str, str], ...] = tuple(
    (normalize_text_key(name), name) for name in DEPARTMENTS
)
DEPARTMENT_BY_KEY: dict[str, str] = dict(_DEPARTMENT_KEYS)


def canonical_department(value: str) -> str | None:
    """Nombre canónico del departamento, o None si no existe."""
    return DEPARTMENT_BY_KEY.get(normalize_text_key(value))


def suggest_department(value: str) -> str | None:
    """Departamento más parecido si la similitud alcanza el umbral (0.75)."""
    key = normalize_text_key(value)
    best_name: str | None = None
    best_ratio = 0.0
    for candidate_key, display_name in _DEPARTMENT_KEYS:
        ratio = difflib.SequenceMatcher(None, key, candidate_key).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_name = display_name
    return best_name if best_ratio >= 0.75 else None


def normalize_record(record: Mapping[str, Any]) -> NormalizedRecord:
    """Mapea aliases a campos canónicos y separa conflictos/desconocidos.

    Si vienen el campo canónico y un alias, gana el canónico y el alias se
    reporta como conflicto. Si vienen varios aliases sin el canónico, gana
    el primero en orden de preferencia.
    """
    data: dict[str, Any] = {}
    conflicts: list[tuple[str, str]] = []

    for field_name in CANONICAL_FIELDS:
        if field_name in record:
            data[field_name] = record[field_name]

    for canonical, aliases in ALIASES_BY_FIELD.items():
        present_aliases = [alias for alias in aliases if alias in record]
        if not present_aliases:
            continue
        if canonical in data:
            conflicts.extend((canonical, alias) for alias in present_aliases)
        else:
            data[canonical] = record[present_aliases[0]]
            conflicts.extend((canonical, alias) for alias in present_aliases[1:])

    unknown = [
        key
        for key in record
        if key not in CANONICAL_FIELDS and key not in FIELD_ALIASES
    ]
    return NormalizedRecord(data=data, alias_conflicts=conflicts, unknown_fields=unknown)


def id_key(value: Any) -> str | None:
    """Clave de comparación para duplicados de id (string o entero válido)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def name_department_key(record: Mapping[str, Any]) -> tuple[str, str] | None:
    """Clave (nombre, departamento) normalizados, si ambos aplican."""
    nombre = record.get("nombre")
    departamento = record.get("departamento")
    if not isinstance(nombre, str) or not isinstance(departamento, str):
        return None
    nombre_key = normalize_text_key(nombre)
    departamento_key = normalize_text_key(departamento)
    if not nombre_key or not departamento_key:
        return None
    return (nombre_key, departamento_key)


def coordinates_key(record: Mapping[str, Any]) -> tuple[float, float] | None:
    """Clave (lat, lon) exacta, si ambas coordenadas son números finitos."""
    lat = record.get("lat")
    lon = record.get("lon")
    for value in (lat, lon):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if isinstance(value, float) and not math.isfinite(value):
            return None
    return (float(lat), float(lon))
