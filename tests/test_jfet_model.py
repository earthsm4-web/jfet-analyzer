"""Tests for the Shockley transfer model and JFET parameter validation."""

import math

import pytest

from jfet_model import (
    InvalidParameterError,
    JfetParams,
    ModelLimitError,
    shockley_id,
    transfer_curve,
    validate_jfet,
)

P = JfetParams(idss_a=8e-3, vp_v=-4.0)


def test_id_at_zero_vgs_equals_idss():
    assert abs(shockley_id(0.0, P) - 8e-3) <= 1e-9


def test_id_at_pinch_off_is_zero():
    assert shockley_id(-4.0, P) == 0.0


def test_id_below_pinch_off_is_zero():
    assert shockley_id(-100.0, P) == 0.0


def test_id_at_minus_two_volts():
    assert abs(shockley_id(-2.0, P) - 2e-3) <= 1e-9


def test_vgs_above_zero_is_model_limit():
    with pytest.raises(ModelLimitError):
        shockley_id(0.5, P)


@pytest.mark.parametrize("vgs", [math.nan, math.inf, -math.inf])
def test_non_finite_vgs_rejected(vgs):
    with pytest.raises(InvalidParameterError):
        shockley_id(vgs, P)


@pytest.mark.parametrize(
    "idss,vp",
    [
        (0.0, -4.0),
        (-1e-3, -4.0),
        (8e-3, 0.0),
        (8e-3, 1.0),
        (math.nan, -4.0),
        (1e-2, -30.0),
    ],
)
def test_invalid_jfet_parameters(idss, vp):
    with pytest.raises(InvalidParameterError):
        validate_jfet(idss, vp)


def test_max_idss_boundary_is_accepted():
    validate_jfet(0.1, -4.0)  # 100 mA is the inclusive documented maximum


def test_transfer_curve_endpoints_and_count():
    curve = transfer_curve(P, points=101)
    assert len(curve) == 101
    assert curve[0][0] == pytest.approx(-4.0)
    assert curve[-1][0] == pytest.approx(0.0)
    assert curve[-1][1] == pytest.approx(8e-3)


def test_transfer_curve_is_monotonic_increasing():
    currents = [current for _, current in transfer_curve(P, points=41)]
    assert all(b >= a for a, b in zip(currents, currents[1:]))


@pytest.mark.parametrize("points", [0, 10, 1002])
def test_transfer_curve_point_count_validated(points):
    with pytest.raises(InvalidParameterError):
        transfer_curve(P, points=points)
