"""Tests de los loaders de JSON, CSV y GeoJSON."""

import json
from pathlib import Path

import pytest

from geo_check_uy.inputs import InputError, InputFormat, detect_format, load_records
from geo_check_uy.validator import validate_records

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def _point(lon, lat, nombre="Punto", record_id="1"):
    return {
        "type": "Feature",
        "id": record_id,
        "properties": {"nombre": nombre, "departamento": "Montevideo"},
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
    }


# --- JSON (comportamiento de v0.1 sin cambios) ---------------------------------


def test_json_array_y_objeto_data(tmp_path):
    assert load_records(_write(tmp_path, "a.json", '[{"id": "1"}]')) == [{"id": "1"}]
    assert load_records(_write(tmp_path, "b.json", '{"data": [{"id": "2"}]}')) == [
        {"id": "2"}
    ]


def test_json_registro_no_objeto(tmp_path):
    with pytest.raises(InputError, match="no es un objeto"):
        load_records(_write(tmp_path, "x.json", "[42]"))


def test_json_roto_con_formato_explicito(tmp_path):
    path = _write(tmp_path, "x.json", "{roto")
    with pytest.raises(InputError, match="JSON inválido"):
        load_records(path, "json")


def test_detect_format_por_extension(tmp_path):
    assert detect_format(_write(tmp_path, "a.csv", "id\n1\n")) is InputFormat.CSV
    assert detect_format(_write(tmp_path, "a.geojson", "{}")) is InputFormat.GEOJSON
    assert detect_format(_write(tmp_path, "a.json", "[]")) is InputFormat.JSON


def test_detect_format_geojson_dentro_de_json(tmp_path):
    path = _write(tmp_path, "a.json", json.dumps(_point(-56.16, -34.90)))
    assert detect_format(path) is InputFormat.GEOJSON


def test_extension_desconocida(tmp_path):
    with pytest.raises(InputError, match="no se puede detectar"):
        detect_format(_write(tmp_path, "a.txt", "id\n1\n"))


# --- CSV -----------------------------------------------------------------------


def test_csv_convierte_coordenadas_a_numero(tmp_path):
    path = _write(
        tmp_path,
        "a.csv",
        "id,nombre,departamento,lat,lon\n1,Pocitos,Montevideo,-34.9067,-56.1623\n",
    )
    records = load_records(path)
    assert records[0]["lat"] == -34.9067
    assert records[0]["lon"] == -56.1623
    assert validate_records(records).issues == []


def test_csv_acepta_alias_en_encabezados(tmp_path):
    path = _write(
        tmp_path,
        "a.csv",
        "id,nombre,dept,latitud,lng,cp\n1,Salto,Salto,-31.38,-57.97,50000\n",
    )
    records = load_records(path)
    assert validate_records(records).issues == []


def test_csv_celda_opcional_vacia_se_omite(tmp_path):
    path = _write(
        tmp_path,
        "a.csv",
        "id,nombre,departamento,lat,lon,localidad,codigo_postal\n"
        "1,Pocitos,Montevideo,-34.9067,-56.1623,,\n",
    )
    records = load_records(path)
    assert "localidad" not in records[0]
    assert "codigo_postal" not in records[0]
    assert validate_records(records).issues == []


def test_csv_obligatorio_vacio_se_reporta(tmp_path):
    path = _write(tmp_path, "a.csv", "id,nombre,departamento,lat,lon\n1,,Montevideo,-34.9,-56.2\n")
    codes = [i.code for i in validate_records(load_records(path)).issues]
    assert "GEO003" in codes


def test_csv_coordenada_no_numerica_queda_como_string(tmp_path):
    path = _write(
        tmp_path,
        "a.csv",
        "id,nombre,departamento,lat,lon\n1,X,Montevideo,no-numero,-56.2\n",
    )
    records = load_records(path)
    assert records[0]["lat"] == "no-numero"
    assert [i.code for i in validate_records(records).issues] == ["GEO002"]


def test_csv_con_bom(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_bytes(
        b"\xef\xbb\xbf" + b"id,nombre,departamento,lat,lon\n1,X,Montevideo,-34.9,-56.2\n"
    )
    assert load_records(path)[0]["id"] == "1"


def test_csv_sin_encabezados(tmp_path):
    with pytest.raises(InputError, match="CSV vacío"):
        load_records(_write(tmp_path, "vacio.csv", ""))


def test_csv_columnas_sobrantes_se_ignoran(tmp_path):
    path = _write(tmp_path, "extra.csv", "id,nombre\n1,Pocitos,sobra1,sobra2\n")
    assert load_records(path) == [{"id": "1", "nombre": "Pocitos"}]


def test_ejemplo_csv_valido():
    records = load_records(REPO_ROOT / "examples" / "uy-valido.csv")
    assert len(records) == 4
    assert validate_records(records).issues == []


# --- GeoJSON -------------------------------------------------------------------


def test_geojson_feature_collection(tmp_path):
    data = {
        "type": "FeatureCollection",
        "features": [_point(-56.1623, -34.9067), _point(-55.85, -34.72, "Otro", "2")],
    }
    records = load_records(_write(tmp_path, "a.geojson", json.dumps(data)))
    assert records[0]["lon"] == -56.1623
    assert records[0]["lat"] == -34.9067
    assert records[0]["id"] == "1"
    assert len(records) == 2


def test_geojson_feature_unico(tmp_path):
    records = load_records(_write(tmp_path, "a.geojson", json.dumps(_point(-56.16, -34.9))))
    assert len(records) == 1


def test_geojson_properties_ganan_a_coordenadas(tmp_path):
    feature = _point(-56.16, -34.9)
    feature["properties"]["lat"] = -34.8
    records = load_records(_write(tmp_path, "a.geojson", json.dumps(feature)))
    assert records[0]["lat"] == -34.8


def test_geojson_invertidas_se_detectan_despues(tmp_path):
    # GeoJSON es [lon, lat]; si llegan al revés, el validador lo marca (GEO006).
    records = load_records(_write(tmp_path, "a.geojson", json.dumps(_point(-34.9, -56.16))))
    assert [i.code for i in validate_records(records).issues] == ["GEO006"]


@pytest.mark.parametrize(
    "data,error",
    [
        ({"type": "Nada"}, "FeatureCollection o un Feature"),
        ({"type": "FeatureCollection", "features": "no-lista"}, "'features' debe ser una lista"),
        (
            {"type": "FeatureCollection", "features": [{"type": "Nada"}]},
            "no es un Feature",
        ),
    ],
)
def test_geojson_estructuras_invalidas(tmp_path, data, error):
    with pytest.raises(InputError, match=error):
        load_records(_write(tmp_path, "a.geojson", json.dumps(data)))


def test_geojson_solo_point(tmp_path):
    feature = _point(-56.16, -34.9)
    feature["geometry"] = {"type": "Polygon", "coordinates": [[[-56, -34]]]}
    with pytest.raises(InputError, match="Point"):
        load_records(_write(tmp_path, "a.geojson", json.dumps(feature)))


def test_geojson_coordenadas_invalidas(tmp_path):
    feature = _point(-56.16, -34.9)
    feature["geometry"]["coordinates"] = [-56.16]
    with pytest.raises(InputError, match="coordenadas inválidas"):
        load_records(_write(tmp_path, "a.geojson", json.dumps(feature)))


def test_geojson_properties_invalidas(tmp_path):
    feature = _point(-56.16, -34.9)
    feature["properties"] = "no-dict"
    with pytest.raises(InputError, match="properties"):
        load_records(_write(tmp_path, "a.geojson", json.dumps(feature)))


def test_geojson_roto_con_formato_explicito(tmp_path):
    path = _write(tmp_path, "x.geojson", "{roto")
    with pytest.raises(InputError, match="GeoJSON inválido"):
        load_records(path, "geojson")


def test_ejemplo_geojson_valido():
    records = load_records(REPO_ROOT / "examples" / "uy-valido.geojson")
    assert len(records) == 4
    assert validate_records(records).issues == []


def test_input_format_explicito_gana_a_la_extension(tmp_path):
    path = _write(tmp_path, "raro.txt", "id,nombre,departamento,lat,lon\n1,X,Montevideo,-34.9,-56.2\n")
    records = load_records(path, "csv")
    assert records[0]["id"] == "1"
