"""Tests de normalización: aliases, texto y departamentos."""

from geo_check_uy.normalize import (
    canonical_department,
    normalize_record,
    normalize_text_key,
    suggest_department,
)


def test_aliases_se_mapean_a_canonicos():
    result = normalize_record(
        {
            "id": "1",
            "nombre": "X",
            "dept": "Salto",
            "latitud": -31.38,
            "lng": -57.97,
            "cp": "50000",
        }
    )
    assert result.data["departamento"] == "Salto"
    assert result.data["lat"] == -31.38
    assert result.data["lon"] == -57.97
    assert result.data["codigo_postal"] == "50000"
    assert result.unknown_fields == []
    assert result.alias_conflicts == []


def test_canonico_gana_sobre_alias_y_marca_conflicto():
    result = normalize_record({"lat": -34.9, "latitud": -99.0, "latitude": -98.0})
    assert result.data["lat"] == -34.9
    assert result.alias_conflicts == [("lat", "latitud"), ("lat", "latitude")]


def test_sin_canonico_gana_el_primer_alias():
    result = normalize_record({"longitud": -56.0, "lng": -57.0})
    assert result.data["lon"] == -57.0  # lng va primero en orden de preferencia
    assert result.alias_conflicts == [("lon", "longitud")]


def test_campos_desconocidos_se_detectan():
    result = normalize_record({"id": "1", "deparamento": "Salto", "extra": 1})
    assert result.unknown_fields == ["deparamento", "extra"]
    assert "deparamento" not in result.data


def test_normalize_text_key_saca_tildes_espacios_y_mayusculas():
    assert normalize_text_key("  SáN   JOSÉ ") == "san jose"
    assert normalize_text_key("RÍO\tNEGRO") == "rio negro"
    assert normalize_text_key("Paysandú") == "paysandu"


def test_canonical_department_acepta_variantes():
    assert canonical_department("montevideo") == "Montevideo"
    assert canonical_department("  PAYSANDU ") == "Paysandú"
    assert canonical_department("rio negro") == "Río Negro"
    assert canonical_department("Treinta Y Tres") == "Treinta y Tres"


def test_canonical_department_rechaza_inventados():
    assert canonical_department("Atlántida") is None
    assert canonical_department("Montevideoo") is None


def test_suggest_department_sugiere_typos_cercanos():
    assert suggest_department("Montevideoo") == "Montevideo"
    assert suggest_department("duraznoo") == "Durazno"


def test_suggest_department_no_sugiere_si_no_hay_cercania():
    assert suggest_department("Atlántida") is None
