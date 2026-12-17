"""Tests por regla de GEO001-GEO005 (Fase 2)."""

import math

import pytest

from geo_check_uy.models import Severity
from geo_check_uy.validator import validate_records


def _valid(**overrides):
    record = {
        "id": "MV-001",
        "nombre": "Pocitos",
        "departamento": "Montevideo",
        "localidad": "Montevideo",
        "lat": -34.9067,
        "lon": -56.1623,
        "codigo_postal": "11300",
    }
    record.update(overrides)
    return record


def _issues(record):
    return validate_records([record]).issues


def _codes(record):
    return [(issue.field, issue.code) for issue in _issues(record)]


def test_registro_valido_sin_incidencias():
    assert _issues(_valid()) == []


def test_campos_opcionales_ausentes_no_dan_error():
    record = _valid()
    del record["localidad"]
    del record["codigo_postal"]
    assert _issues(record) == []


def test_campos_opcionales_null_se_tratan_como_ausentes():
    assert _issues(_valid(localidad=None, codigo_postal=None)) == []


# --- GEO001: obligatorios ausentes o null ---------------------------------


@pytest.mark.parametrize("field", ["id", "nombre", "departamento", "lat", "lon"])
def test_geo001_campo_ausente(field):
    record = _valid()
    del record[field]
    assert _codes(record) == [(field, "GEO001")]


@pytest.mark.parametrize("field", ["id", "nombre", "departamento", "lat", "lon"])
def test_geo001_campo_null(field):
    assert _codes(_valid(**{field: None})) == [(field, "GEO001")]


# --- GEO002: tipos inválidos ------------------------------------------------


@pytest.mark.parametrize(
    "override,field",
    [
        ({"lat": "-34.9067"}, "lat"),
        ({"lon": "-56.1623"}, "lon"),
        ({"lat": True}, "lat"),  # bool es subclase de int: debe rechazarse
        ({"lon": False}, "lon"),
        ({"nombre": 123}, "nombre"),
        ({"departamento": ["Montevideo"]}, "departamento"),
        ({"localidad": 11300}, "localidad"),
        ({"codigo_postal": 11300}, "codigo_postal"),
        ({"id": ["MV-001"]}, "id"),
        ({"id": 1.5}, "id"),
        ({"id": True}, "id"),
    ],
)
def test_geo002_tipo_invalido(override, field):
    assert _codes(_valid(**override)) == [(field, "GEO002")]


@pytest.mark.parametrize("field", ["lat", "lon"])
def test_geo002_numero_no_finito(field):
    assert _codes(_valid(**{field: math.nan})) == [(field, "GEO002")]
    assert _codes(_valid(**{field: math.inf})) == [(field, "GEO002")]


def test_id_entero_es_valido():
    assert _issues(_valid(id=7)) == []


# --- GEO003: strings vacíos ---------------------------------------------------


@pytest.mark.parametrize(
    "override,field",
    [
        ({"nombre": ""}, "nombre"),
        ({"nombre": "   "}, "nombre"),
        ({"departamento": " "}, "departamento"),
        ({"localidad": ""}, "localidad"),
        ({"id": ""}, "id"),
        ({"id": "  "}, "id"),
    ],
)
def test_geo003_string_vacio(override, field):
    assert _codes(_valid(**override)) == [(field, "GEO003")]


# --- GEO004: rango global -----------------------------------------------------


def test_geo004_lat_fuera_de_rango():
    assert _codes(_valid(lat=91)) == [("lat", "GEO004")]


def test_geo004_lon_fuera_de_rango():
    assert _codes(_valid(lon=-181)) == [("lon", "GEO004")]


def test_geo004_no_emite_tambien_geo005():
    # Fuera del rango global: solo GEO004, no se duplica con el bbox.
    assert [code for _, code in _codes(_valid(lat=-91))] == ["GEO004"]


# --- GEO005: bounding box de Uruguay ------------------------------------------


def test_geo005_lat_fuera_de_uruguay():
    assert _codes(_valid(lat=-40.0)) == [("lat", "GEO005")]


def test_geo005_lon_fuera_de_uruguay():
    assert _codes(_valid(lon=-60.5)) == [("lon", "GEO005")]


def test_geo005_bordes_del_bbox_son_validos():
    assert _issues(_valid(lat=-35.20, lon=-58.70)) == []
    assert _issues(_valid(lat=-29.90, lon=-53.00)) == []


def test_geo005_apenas_fuera_del_bbox():
    assert _codes(_valid(lat=-35.21)) == [("lat", "GEO005")]
    assert _codes(_valid(lon=-52.99)) == [("lon", "GEO005")]


# --- Campos del modelo --------------------------------------------------------


def test_issue_lleva_registro_id_severidad_y_valor():
    report = validate_records([_valid(), _valid(id="CA-002", lat="-34.7")])
    (issue,) = report.issues
    assert issue.record_number == 2
    assert issue.record_id == "CA-002"
    assert issue.field == "lat"
    assert issue.code == "GEO002"
    assert issue.severity is Severity.ERROR
    assert issue.value == "-34.7"
    assert report.error_count == 1
    assert report.clean_records == 1
    assert report.exit_code() == 1
