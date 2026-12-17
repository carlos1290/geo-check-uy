"""Tests de CLI: lectura de JSON, reglas de Fase 2 y exit codes."""

import json
from pathlib import Path

import pytest

from geo_check_uy.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]


def _valid(record_id="1", **overrides):
    record = {
        "id": record_id,
        "nombre": "Pocitos",
        "departamento": "Montevideo",
        "lat": -34.9067,
        "lon": -56.1623,
    }
    record.update(overrides)
    return record


def _write(tmp_path, content, name="datos.json"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_validate_ok(tmp_path, capsys):
    path = _write(tmp_path, json.dumps([_valid("1"), _valid("2")]))
    assert main(["validate", str(path)]) == 0
    out = capsys.readouterr().out
    assert "Registros leídos: 2" in out
    assert "OK: sin incidencias" in out


def test_validate_acepta_objeto_data(tmp_path):
    path = _write(tmp_path, json.dumps({"data": [_valid()]}))
    assert main(["validate", str(path)]) == 0


def test_validate_archivo_inexistente(tmp_path, capsys):
    assert main(["validate", str(tmp_path / "nope.json")]) == 2
    assert "error" in capsys.readouterr().err.lower()


def test_validate_json_roto(tmp_path, capsys):
    path = _write(tmp_path, "{esto no es json")
    assert main(["validate", str(path)]) == 2
    assert "json inválido" in capsys.readouterr().err.lower()


def test_validate_raiz_invalida(tmp_path):
    path = _write(tmp_path, json.dumps({"foo": 1}))
    assert main(["validate", str(path)]) == 2


def test_validate_registro_no_objeto(tmp_path):
    path = _write(tmp_path, json.dumps([{"id": "1"}, 42]))
    assert main(["validate", str(path)]) == 2


def test_format_json_todavia_no(capsys):
    assert main(["validate", "x.json", "--format", "json"]) == 2
    assert "fase 4" in capsys.readouterr().err.lower()


def test_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "geo-check-uy" in capsys.readouterr().out


def test_sin_comando_da_error_de_uso():
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 2


# --- Fase 2: reglas GEO001-GEO005 por consola ---------------------------------


def test_validate_detecta_errores_y_corta_con_1(tmp_path, capsys):
    record = _valid(lat="-34.9067")
    del record["nombre"]
    path = _write(tmp_path, json.dumps([record]))
    assert main(["validate", str(path)]) == 1
    out = capsys.readouterr().out
    assert "[GEO001] nombre:" in out
    assert "[GEO002] lat:" in out
    assert "Resumen: 1 registros, 0 sin incidencias, 1 con errores, 2 errores" in out


def test_ejemplo_valido_sin_incidencias(capsys):
    assert main(["validate", str(REPO_ROOT / "examples" / "uy-valido.json")]) == 0
    assert "OK: sin incidencias" in capsys.readouterr().out


def test_ejemplo_con_errores_parcial_fase2(capsys):
    # Fase 2 cubre GEO001-GEO005; GEO006-GEO012 llegan en la Fase 3.
    assert main(["validate", str(REPO_ROOT / "examples" / "uy-con-errores.json")]) == 1
    out = capsys.readouterr().out
    assert out.count("[GEO001]") == 1  # registro 3: falta nombre
    assert out.count("[GEO002]") == 1  # registro 3: lat como string
    assert out.count("[GEO003]") == 1  # registro 6: nombre vacío
    assert out.count("[GEO005]") == 3  # reg. 4 (lat y lon) y reg. 5 (lon)
    assert "6 errores" in out
    assert "2 sin incidencias" in out
