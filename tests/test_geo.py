"""Tests de haversine."""

import pytest

from geo_check_uy.geo import haversine_m


def test_mismo_punto():
    assert haversine_m(-34.9067, -56.1623, -34.9067, -56.1623) == 0.0


def test_un_grado_de_longitud_en_el_ecuador():
    assert haversine_m(0.0, 0.0, 0.0, 1.0) == pytest.approx(111_194.9, rel=1e-3)


def test_media_latitud_es_la_mitad():
    assert haversine_m(-34.9, -56.16, -34.4, -56.16) == pytest.approx(55_597, rel=1e-3)


def test_simetria():
    a = haversine_m(-34.9067, -56.1623, -31.3833, -57.9667)
    b = haversine_m(-31.3833, -57.9667, -34.9067, -56.1623)
    assert a == pytest.approx(b)
