"""Modelos de datos del proceso de validación."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    """Severidad de una incidencia."""

    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Issue:
    """Una incidencia detectada en un registro del dataset."""

    record_number: int  # Posición 1-based en el array de entrada (decisión Fase 0)
    field: str | None  # Campo afectado, o None si la incidencia no es de un campo
    code: str  # Código estable del catálogo (GEO001, GEO002, ...)
    severity: Severity
    message: str  # Mensaje legible en español
    record_id: str | None = None  # `id` del registro, si se pudo extraer
    value: Any = None  # Valor crudo que disparó la regla, si aplica


@dataclass(frozen=True)
class ValidationReport:
    """Resultado de validar un dataset completo."""

    total_records: int
    issues: list[Issue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity is Severity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity is Severity.WARNING)

    @property
    def records_with_errors(self) -> int:
        return len(
            {i.record_number for i in self.issues if i.severity is Severity.ERROR}
        )

    @property
    def records_with_issues(self) -> int:
        return len({i.record_number for i in self.issues})

    @property
    def clean_records(self) -> int:
        """Registros sin ninguna incidencia."""
        return self.total_records - self.records_with_issues

    def exit_code(self, strict_warnings: bool = False) -> int:
        """0 si no hay errores (ni warnings en modo estricto); 1 en caso contrario."""
        if self.error_count > 0:
            return 1
        if strict_warnings and self.warning_count > 0:
            return 1
        return 0
