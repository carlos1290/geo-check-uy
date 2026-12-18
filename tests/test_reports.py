"""Tests de los reportes JSON y Markdown con timestamp fijo (golden tests)."""

import json
from datetime import UTC, datetime
from pathlib import Path

from geo_check_uy.models import Issue, Severity, ValidationReport
from geo_check_uy.reports import json_safe
from geo_check_uy.reports.json_report import build_report_dict, render_json
from geo_check_uy.reports.markdown_report import render_markdown
from geo_check_uy.validator import validate_records

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXED_TIME = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _fixture_report():
    records = json.loads(
        (REPO_ROOT / "examples" / "uy-con-errores.json").read_text(encoding="utf-8")
    )
    return validate_records(records)


def test_json_schema_y_conteos():
    data = build_report_dict(
        _fixture_report(), input_file="datos.json", generated_at=FIXED_TIME
    )
    assert set(data) == {"metadata", "conteos", "resumen_por_regla", "issues"}
    assert data["metadata"] == {
        "herramienta": "geo-check-uy",
        "version": data["metadata"]["version"],
        "generado_en": "2026-12-18T12:00:00Z",
        "archivo": "datos.json",
    }
    assert data["conteos"] == {
        "total_registros": 6,
        "registros_limpios": 1,
        "registros_con_errores": 5,
        "errores": 7,
        "advertencias": 4,
    }


def test_json_resumen_por_regla_ordenado_y_estable():
    data = build_report_dict(
        _fixture_report(), input_file="datos.json", generated_at=FIXED_TIME
    )
    assert data["resumen_por_regla"] == [
        {"codigo": "GEO001", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO002", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO003", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO005", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO006", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO007", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO008", "severidad": "warning", "cantidad": 1},
        {"codigo": "GEO009", "severidad": "warning", "cantidad": 1},
        {"codigo": "GEO010", "severidad": "error", "cantidad": 1},
        {"codigo": "GEO011", "severidad": "warning", "cantidad": 1},
        {"codigo": "GEO012", "severidad": "warning", "cantidad": 1},
    ]


def test_json_issues_campos_y_orden():
    data = build_report_dict(
        _fixture_report(), input_file="datos.json", generated_at=FIXED_TIME
    )
    assert [issue["registro"] for issue in data["issues"]] == [
        2, 2, 2, 3, 3, 4, 5, 6, 6, 6, 6
    ]
    first = data["issues"][0]
    assert set(first) == {
        "registro", "id", "campo", "codigo", "severidad", "mensaje", "valor"
    }
    assert first["registro"] == 2
    assert first["id"] == "MV-001"
    assert first["campo"] == "id"
    assert first["codigo"] == "GEO007"
    assert first["severidad"] == "error"
    assert "id duplicado" in first["mensaje"]
    assert first["valor"] == "MV-001"


def test_json_salida_determinista():
    report = _fixture_report()
    first = render_json(report, input_file="datos.json", generated_at=FIXED_TIME)
    second = render_json(report, input_file="datos.json", generated_at=FIXED_TIME)
    assert first == second
    assert first.endswith("\n")


def test_json_unicode_no_se_escapa():
    text = render_json(
        ValidationReport(total_records=1, issues=[
            Issue(1, "departamento", "GEO010", Severity.ERROR, "Atlántida inexistente")
        ]),
        input_file="datos.json",
        generated_at=FIXED_TIME,
    )
    assert "Atlántida" in text
    assert "\\u00e1" not in text


def test_json_valores_no_finitos_se_serializan_como_string():
    report = ValidationReport(total_records=1, issues=[
        Issue(1, "lat", "GEO002", Severity.ERROR, "no finito", value=float("nan")),
        Issue(1, "lon", "GEO002", Severity.ERROR, "no finito", value=float("inf")),
    ])
    text = render_json(report, input_file="x.json", generated_at=FIXED_TIME)
    data = json.loads(text)  # JSON estricto: sin NaN/Infinity sueltos
    assert [issue["valor"] for issue in data["issues"]] == ["nan", "inf"]


def test_json_safe_anida_listas_y_dicts():
    assert json_safe({"a": [1, True, None, float("-inf")]}) == {
        "a": [1, True, None, "-inf"]
    }


def test_markdown_estructura_y_escape():
    report = ValidationReport(total_records=2, issues=[
        Issue(
            1,
            "campo|raro",
            "GEO012",
            Severity.WARNING,
            "campo con | pipe",
            record_id="A|B",
        )
    ])
    text = render_markdown(report, input_file="datos.json", generated_at=FIXED_TIME)
    assert text.startswith("# Reporte geo-check-uy\n")
    assert "| Registros | 2 |" in text
    assert "| `GEO012` | warning | 1 |" in text
    assert "campo con \\| pipe" in text
    assert "A\\|B" in text
    assert "2026-12-18T12:00:00Z" in text
    assert text.endswith("\n")


def test_markdown_sin_incidencias():
    text = render_markdown(
        ValidationReport(total_records=1),
        input_file="datos.json",
        generated_at=FIXED_TIME,
    )
    assert text.count("Sin incidencias.") == 2
