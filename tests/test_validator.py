"""Tests por regla de GEO001-GEO005 (Fase 2)."""

import math

import pytest

from geo_check_uy.models import Severity
from geo_check_uy.validator import validate_records


def _valid(record_id="MV-001", **overrides):
    record = {
        "id": record_id,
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
    report = validate_records(
        [
            _valid(),
            _valid(
                id="CA-002",
                nombre="Ciudad de la Costa",
                departamento="Canelones",
                lat="-34.7",
            ),
        ]
    )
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


# --- GEO006: lat/lon invertidas -------------------------------------------------


def test_geo006_coordenadas_invertidas():
    # lat tiene pinta de lon uruguaya y viceversa: un solo GEO006, sin GEO005.
    assert _codes(_valid(lat=-56.1623, lon=-34.9067)) == [(None, "GEO006")]


def test_geo006_no_aplica_a_coordenada_simplemente_fuera():
    assert _codes(_valid(lon=-60.5)) == [("lon", "GEO005")]


# --- Aliases (normalización) -----------------------------------------------------


def test_aliases_completos_validan_sin_incidencias():
    record = {
        "id": "SA-001",
        "nombre": "Salto",
        "dept": "Salto",
        "latitud": -31.3833,
        "lng": -57.9667,
        "cp": "50000",
    }
    assert validate_records([record]).issues == []


def test_alias_con_tipo_malo_reporta_el_campo_canonico():
    record = _valid()
    del record["lat"]
    record["latitud"] = "-34.9067"
    assert [(i.field, i.code) for i in _issues(record)] == [("lat", "GEO002")]


def test_conflicto_canonico_alias_es_warning_y_gana_el_canonico():
    (issue,) = _issues(_valid(latitud=-99.0))
    assert issue.code == "GEO012"
    assert issue.field == "lat"
    assert issue.severity is Severity.WARNING


# --- GEO010: departamentos ---------------------------------------------------------


def test_geo010_departamento_inexistente():
    assert _codes(_valid(departamento="Atlántida")) == [("departamento", "GEO010")]


def test_geo010_sugiere_el_mas_cercano():
    (issue,) = _issues(_valid(departamento="Montevideoo"))
    assert issue.code == "GEO010"
    assert "Montevideo" in issue.message


def test_geo010_acepta_minusculas_y_sin_tildes():
    assert _issues(_valid(departamento="paysandu")) == []
    assert _issues(_valid(departamento="  RIO NEGRO ")) == []


# --- GEO011: formato de código postal ------------------------------------------------


@pytest.mark.parametrize("cp", ["ABC", "123", "123456", "1130a", ""])
def test_geo011_codigo_postal_mal_formateado(cp):
    (issue,) = _issues(_valid(codigo_postal=cp))
    assert issue.code == "GEO011"
    assert issue.field == "codigo_postal"
    assert issue.severity is Severity.WARNING


# --- GEO012: campos desconocidos -------------------------------------------------------


def test_geo012_campo_desconocido():
    (issue,) = _issues(_valid(deparamento="Montevideo"))
    assert issue.code == "GEO012"
    assert issue.field == "deparamento"
    assert issue.severity is Severity.WARNING
    assert issue.value == "Montevideo"


# --- Duplicados entre registros (GEO007/008/009) ---------------------------------------


def _segundo(**overrides):
    """Segundo registro válido y distinto, salvo lo que pida el test."""
    record = _valid(
        "OTRO-1",
        nombre="Salto",
        departamento="Salto",
        lat=-31.3833,
        lon=-57.9667,
    )
    record.update(overrides)
    return record


def test_geo007_id_duplicado():
    report = validate_records([_valid("A"), _segundo(id="A")])
    assert [(i.record_number, i.code) for i in report.issues] == [(2, "GEO007")]
    assert report.issues[0].severity is Severity.ERROR


def test_geo007_id_entero_y_string_duplican():
    report = validate_records([_valid(id=7), _segundo(id="7")])
    assert [i.code for i in report.issues] == ["GEO007"]


def test_geo008_nombre_departamento_duplicado_normalizado():
    report = validate_records(
        [_valid("A"), _segundo(nombre="  PÓCITOS ", departamento="montevideo")]
    )
    (issue,) = report.issues
    assert issue.code == "GEO008"
    assert issue.severity is Severity.WARNING
    assert issue.record_number == 2


def test_geo008_mismo_nombre_en_otro_departamento_no_duplica():
    report = validate_records([_valid("A"), _segundo(nombre="Pocitos")])
    assert report.issues == []


def test_geo009_coordenadas_exactas_duplicadas():
    report = validate_records([_valid("A"), _segundo(lat=-34.9067, lon=-56.1623)])
    (issue,) = report.issues
    assert issue.code == "GEO009"
    assert issue.severity is Severity.WARNING


def test_geo009_coordenadas_cercanas_no_duplican():
    report = validate_records([_valid("A"), _segundo(lat=-34.9068)])
    assert report.issues == []


def test_geo009_no_aplica_si_las_coordenadas_no_son_numeros():
    report = validate_records([_valid("A", lat="x"), _segundo(lat="x")])
    assert [i.code for i in report.issues] == ["GEO002", "GEO002"]


def test_strict_warnings_corta_con_warning_solo():
    report = validate_records([_valid("A"), _segundo(lat=-34.9067, lon=-56.1623)])
    assert report.warning_count == 1
    assert report.error_count == 0
    assert report.exit_code() == 0
    assert report.exit_code(strict_warnings=True) == 1


# --- GEO013: duplicados por cercanía (haversine) ---------------------------------


def test_geo013_fuera_del_umbral():
    # 0.002° de latitud ≈ 222 m, por encima del umbral por defecto de 50 m.
    report = validate_records([_valid("A"), _segundo(lat=-34.9047, lon=-56.1623)])
    assert report.issues == []


def test_geo013_dentro_del_umbral():
    # 0.0004° de latitud ≈ 44 m < 50 m.
    report = validate_records([_valid("A"), _segundo(lat=-34.9063, lon=-56.1623)])
    (issue,) = report.issues
    assert issue.code == "GEO013"
    assert issue.record_number == 2
    assert issue.severity is Severity.WARNING
    assert "del registro 1" in issue.message


def test_geo013_no_duplica_geo009_en_coordenadas_exactas():
    report = validate_records([_valid("A"), _segundo(lat=-34.9067, lon=-56.1623)])
    assert [i.code for i in report.issues] == ["GEO009"]


def test_geo013_umbral_personalizado():
    record = _segundo(lat=-34.9047, lon=-56.1623)  # ≈ 222 m
    assert validate_records([_valid("A"), record]).issues == []
    issues = validate_records([_valid("A"), record], nearby_threshold_m=300).issues
    assert [i.code for i in issues] == ["GEO013"]


def test_geo013_umbral_cero_desactiva():
    near = _segundo(lat=-34.9063, lon=-56.1623)
    assert validate_records([_valid("A"), near], nearby_threshold_m=0).issues == []


def test_geo013_un_warning_por_registro():
    report = validate_records(
        [
            _valid("A"),
            _segundo(id="B", lat=-34.9063, lon=-56.1623),
            _segundo(id="C", lat=-34.9064, lon=-56.1623),
        ]
    )
    assert [i.record_number for i in report.issues if i.code == "GEO013"] == [2, 3]
