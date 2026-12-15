"""Tests for the N-channel JFET self-bias Q-point solver."""

import math

import pytest

from jfet_model import InvalidParameterError, JfetParams
from self_bias import SelfBiasCircuit, solve_q_point

J = JfetParams(idss_a=8e-3, vp_v=-4.0)


def _circuit(vdd: float = 15.0, rd: float = 2e3, rs: float = 1e3) -> SelfBiasCircuit:
    return SelfBiasCircuit(vdd_v=vdd, rd_ohm=rd, rs_ohm=rs, jfet=J)


def test_j4_q_point_matches_hand_calculation():
    q = solve_q_point(_circuit())
    assert q.id_q_a == pytest.approx(2e-3, abs=1e-9)
    assert q.vgs_q_v == pytest.approx(-2.0, abs=1e-6)
    assert q.vds_q_v == pytest.approx(9.0, abs=1e-6)
    assert q.vd_v == pytest.approx(11.0, abs=1e-6)
    assert q.vs_v == pytest.approx(2.0, abs=1e-6)
    assert q.region == "saturation"
    assert q.model_valid is True
    assert q.warnings == ()


def test_j4_residual_and_cross_check_within_tolerance():
    q = solve_q_point(_circuit())
    assert abs(q.residual_a) <= 1e-9
    assert abs(q.cross_check_delta_a) <= 1e-9


def test_j5_low_supply_reports_ohmic_warning():
    q = solve_q_point(_circuit(vdd=6.0))
    assert q.vds_q_v == pytest.approx(0.0, abs=1e-6)
    assert q.region == "ohmic"
    assert q.model_valid is False
    assert any("V_DS" in warning for warning in q.warnings)


def test_spurious_quadratic_root_is_not_returned():
    # I_DSS * R_S = 8 V > |V_P| = 4 V, so the algebra also has a root at
    # I_D = I_DSS with V_GS < V_P. It must never be reported as the Q-point.
    q = solve_q_point(_circuit())
    assert q.vgs_q_v >= J.vp_v


@pytest.mark.parametrize("rs", [0.0, -1e3])
def test_non_positive_rs_rejected(rs):
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(rs=rs))


@pytest.mark.parametrize("vdd", [0.0, -5.0, float("nan")])
def test_invalid_supply_rejected(vdd):
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(vdd=vdd))


def test_negative_rd_rejected():
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(rd=-1.0))


def test_too_few_iterations_rejected():
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(), iterations=10)


def test_id_q_ma_property():
    assert solve_q_point(_circuit()).id_q_ma == pytest.approx(2.0, abs=1e-6)

def test_small_source_resistor_cross_check_stays_accurate():
    # Reviewer regression: tiny R_S makes the naive quadratic formula lose
    # precision, so the cross-check must not degrade or disappear.
    tiny_rs = SelfBiasCircuit(
        vdd_v=15.0, rd_ohm=0.0, rs_ohm=2e-5, jfet=JfetParams(idss_a=5e-4, vp_v=-10.0)
    )
    q = solve_q_point(tiny_rs)
    assert math.isfinite(q.cross_check_delta_a)
    assert abs(q.cross_check_delta_a) <= 1e-9


@pytest.mark.parametrize("vdd", [0.5, 50.0])
def test_supply_outside_contract_range_rejected(vdd):
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(vdd=vdd))


def test_rd_above_contract_range_rejected():
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(rd=500e3))


def test_rs_above_contract_range_rejected():
    with pytest.raises(InvalidParameterError):
        solve_q_point(_circuit(rs=1e9))


def test_marginal_saturation_warns_but_stays_valid():
    # V_DD = 8.3 V -> V_DSQ = 2.3 V, margin above V_GS - V_P (= 2.0 V) is
    # only 0.3 V: still saturation, but close enough to the boundary to warn.
    q = solve_q_point(_circuit(vdd=8.3))
    assert q.region == "saturation"
    assert q.model_valid is True
    assert q.vds_q_v == pytest.approx(2.3, abs=1e-6)
    joined = " ".join(q.warnings)
    assert "marginal" in joined
    assert "0.300 V" in joined


def test_saturation_at_margin_threshold_has_no_warning():
    # V_DD = 8.5 V -> margin exactly 0.5 V, the declared threshold -> no warn.
    q = solve_q_point(_circuit(vdd=8.5))
    assert q.region == "saturation"
    assert q.model_valid is True
    assert q.warnings == ()
