"""Tests de humo de la Fase 1: CLI, lectura de JSON y exit codes."""

import json

import pytest

from geo_check_uy.cli import main


def _write(tmp_path, content, name="datos.json"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_validate_ok(tmp_path, capsys):
    path = _write(tmp_path, json.dumps([{"id": "1"}, {"id": "2"}]))
    assert main(["validate", str(path)]) == 0
    out = capsys.readouterr().out
    assert "Registros leídos: 2" in out


def test_validate_acepta_objeto_data(tmp_path):
    path = _write(tmp_path, json.dumps({"data": [{"id": "1"}]}))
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
