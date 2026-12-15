"""Tests for the transfer-only plot module (no self-bias involved)."""

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

from jfet_model import JfetParams
from transfer_plot import build_transfer_figure, plot_transfer_curve

PARAMS = JfetParams(idss_a=8e-3, vp_v=-4.0)
SRC = Path(__file__).resolve().parents[1] / "src"


def test_figure_has_title_axes_units_legend_and_grid():
    figure = build_transfer_figure(PARAMS)
    axes = figure.axes[0]
    assert "transfer" in axes.get_title().lower()
    assert axes.get_xlabel() == "V_GS (V)"
    assert axes.get_ylabel() == "I_D (mA)"
    assert axes.get_legend() is not None
    assert all(line.get_visible() for line in axes.get_xgridlines())
    assert all(line.get_visible() for line in axes.get_ygridlines())
    plt.close(figure)


def test_curve_covers_pinch_off_to_zero():
    figure = build_transfer_figure(PARAMS)
    curve = figure.axes[0].get_lines()[0]
    vgs_v = list(curve.get_xdata())
    id_ma = list(curve.get_ydata())
    assert vgs_v[0] == pytest.approx(-4.0)
    assert vgs_v[-1] == pytest.approx(0.0)
    assert id_ma[0] == 0.0
    assert id_ma[-1] == pytest.approx(8.0)
    plt.close(figure)


def test_markers_match_shockley_points():
    figure = build_transfer_figure(PARAMS)
    lines = {line.get_label(): line for line in figure.axes[0].get_lines()}
    assert list(lines["V_GS = V_P (cutoff)"].get_ydata()) == [0.0]
    assert list(lines["V_GS = 0 (I_DSS)"].get_ydata()) == [8.0]
    assert list(lines["V_GS = V_P/2"].get_ydata()) == pytest.approx([2.0])
    plt.close(figure)


def test_plot_writes_png_and_creates_parents(tmp_path):
    out = tmp_path / "nested" / "transfer_model.png"
    result = plot_transfer_curve(PARAMS, out)
    assert result == out
    assert out.exists()
    assert out.stat().st_size > 10_000


def test_module_does_not_import_self_bias():
    text = (SRC / "transfer_plot.py").read_text(encoding="utf-8")
    assert re.search(r"^\s*(from|import)\s+self_bias\b", text, re.M) is None
