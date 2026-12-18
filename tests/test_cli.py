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
    path = _write(
        tmp_path,
        json.dumps(
            [_valid("1"), _valid("2", nombre="Salto", departamento="Salto",
                                   lat=-31.3833, lon=-57.9667)]
        ),
    )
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


def test_formato_json_a_stdout(capsys):
    assert main([
        "validate",
        str(REPO_ROOT / "examples" / "uy-con-errores.json"),
        "--format",
        "json",
    ]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["conteos"]["errores"] == 7
    assert data["conteos"]["advertencias"] == 4
    assert len(data["issues"]) == 11


def test_formato_md_a_archivo(tmp_path, capsys):
    output = tmp_path / "reporte.md"
    assert main([
        "validate", str(REPO_ROOT / "examples" / "uy-valido.json"),
        "--format", "md", "--output", str(output),
    ]) == 0
    text = output.read_text(encoding="utf-8")
    assert "# Reporte geo-check-uy" in text
    assert "Sin incidencias." in text
    assert "escrito en" in capsys.readouterr().err


def test_output_consola_a_archivo(tmp_path):
    output = tmp_path / "consola.txt"
    assert main([
        "validate", str(REPO_ROOT / "examples" / "uy-valido.json"),
        "--output", str(output),
    ]) == 0
    assert "OK: sin incidencias" in output.read_text(encoding="utf-8")


def test_output_ruta_invalida_devuelve_2(capsys):
    assert main([
        "validate", str(REPO_ROOT / "examples" / "uy-valido.json"),
        "--format", "json",
        "--output", str(REPO_ROOT / "no-existe" / "reporte.json"),
    ]) == 2
    assert "no se pudo escribir" in capsys.readouterr().err.lower()


def test_reportes_respetan_strict_warnings(tmp_path, capsys):
    path = _write(
        tmp_path,
        json.dumps([_valid("1"), _valid("2", nombre="Otro nombre")]),
    )
    assert main(["validate", str(path), "--format", "json"]) == 0
    assert main(["validate", str(path), "--format", "md", "--strict-warnings"]) == 1
    capsys.readouterr()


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


def test_ejemplo_con_errores_matriz_completa_fase3(capsys):
    # Matriz completa de docs/fase-0.md: 7 errores y 4 advertencias.
    assert main(["validate", str(REPO_ROOT / "examples" / "uy-con-errores.json")]) == 1
    out = capsys.readouterr().out
    for code in ("GEO001", "GEO002", "GEO003", "GEO006", "GEO007",
                 "GEO008", "GEO009", "GEO010", "GEO011", "GEO012"):
        assert out.count(f"[{code}]") == 1, code
    assert out.count("[GEO005]") == 1  # solo el registro 5; el 4 ahora es GEO006
    assert "7 errores" in out
    assert "4 advertencias" in out
    assert "1 sin incidencias" in out
    assert "5 con errores" in out


def test_validate_strict_warnings_con_solo_advertencias(tmp_path):
    path = _write(
        tmp_path,
        json.dumps(
            [
                _valid("1"),
                _valid("2", nombre="Otro nombre"),  # GEO009: mismas coordenadas
            ]
        ),
    )
    assert main(["validate", str(path)]) == 0
    assert main(["validate", str(path), "--strict-warnings"]) == 1
