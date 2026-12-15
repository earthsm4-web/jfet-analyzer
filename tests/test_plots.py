"""Tests for the matplotlib plot output."""

from jfet_model import JfetParams
from plots import plot_transfer
from self_bias import SelfBiasCircuit, solve_q_point


def _setup():
    jfet = JfetParams(idss_a=8e-3, vp_v=-4.0)
    circuit = SelfBiasCircuit(vdd_v=15.0, rd_ohm=2e3, rs_ohm=1e3, jfet=jfet)
    return jfet, circuit, solve_q_point(circuit)


def test_plot_writes_png(tmp_path):
    jfet, circuit, q = _setup()
    out = tmp_path / "curve.png"
    result = plot_transfer(jfet, circuit, q, out)
    assert result == out
    assert out.exists()
    assert out.stat().st_size > 10_000


def test_plot_creates_missing_parent_directory(tmp_path):
    jfet, circuit, q = _setup()
    out = tmp_path / "nested" / "outputs" / "curve.png"
    plot_transfer(jfet, circuit, q, out)
    assert out.exists()
