"""Unit tests for the engineering-unit boundary conversions."""

from units import a_to_ma, kohm_to_ohm, ma_to_a, ohm_to_kohm


def test_ma_to_a():
    assert ma_to_a(8.0) == 0.008


def test_round_trip():
    assert a_to_ma(ma_to_a(2.0)) == 2.0


def test_kohm_to_ohm():
    assert kohm_to_ohm(1.0) == 1000.0
    assert ohm_to_kohm(kohm_to_ohm(2.2)) == 2.2
