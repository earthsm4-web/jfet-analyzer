"""Transfer-characteristic plot for one N-channel JFET (self-bias-free).

This module only draws the DC transfer characteristic produced by
:mod:`jfet_model`, so the figure can never disagree with the numbers the
demo script prints. It does not import :mod:`self_bias`.

Units on the figure:
    x axis: ``V_GS`` in volts (V)
    y axis: ``I_D`` in milliamperes (mA)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: write files only, never open a window

import matplotlib.pyplot as plt  # noqa: E402  (must follow matplotlib.use)
from matplotlib.figure import Figure  # noqa: E402

from jfet_model import JfetParams, shockley_id, transfer_curve  # noqa: E402
from units import a_to_ma  # noqa: E402

CURVE_COLOR = "#0b6e4f"
MARKER_COLOR = "#c1121f"
GRID_ALPHA = 0.35
"""Transparency of the plot grid (dimensionless)."""

PLOT_DPI = 150
"""Raster resolution of the saved PNG in dots per inch (dpi)."""


def _marker_points(
    params: JfetParams,
) -> list[tuple[float, float, str, tuple[int, int]]]:
    """Return the highlighted bias points.

    Each entry is ``(vgs_v, id_ma, label, annotation_offset_points)``. The
    points are fixed by the model, not chosen by hand: pinch-off
    ``(V_P, 0)``, maximum current ``(0, I_DSS)`` and the midpoint
    ``(V_P/2, I_DSS/4)``.
    """
    midpoint_v = 0.5 * params.vp_v
    return [
        (params.vp_v, 0.0, "V_GS = V_P (cutoff)", (10, 12)),
        (0.0, a_to_ma(params.idss_a), "V_GS = 0 (I_DSS)", (-118, -16)),
        (
            midpoint_v,
            a_to_ma(shockley_id(midpoint_v, params)),
            "V_GS = V_P/2",
            (14, -22),
        ),
    ]


def build_transfer_figure(params: JfetParams, points: int = 101) -> Figure:
    """Build the transfer-characteristic figure without touching the filesystem.

    Args:
        params: JFET parameters; ``vp_v`` in V and ``idss_a`` in A.
        points: Number of transfer-curve samples in [11, 1001].

    Returns:
        A matplotlib :class:`Figure` with title, unit-labelled axes, legend
        and grid.

    Raises:
        InvalidParameterError: if ``points`` is outside the supported range.
    """
    curve = transfer_curve(params, points)
    vgs_v = [sample[0] for sample in curve]
    id_ma = [a_to_ma(sample[1]) for sample in curve]

    figure, axes = plt.subplots(figsize=(7.4, 4.8))
    axes.plot(vgs_v, id_ma, color=CURVE_COLOR, linewidth=2.2, label="Shockley transfer curve")

    for vgs_marker_v, id_marker_ma, label, offset in _marker_points(params):
        axes.plot(
            [vgs_marker_v],
            [id_marker_ma],
            marker="o",
            markersize=7,
            color=MARKER_COLOR,
            linestyle="none",
            label=label,
        )
        axes.annotate(
            f"({vgs_marker_v:.3f} V, {id_marker_ma:.3f} mA)",
            xy=(vgs_marker_v, id_marker_ma),
            xytext=offset,
            textcoords="offset points",
            fontsize=8,
            color=MARKER_COLOR,
        )

    axes.set_xlabel("V_GS (V)")
    axes.set_ylabel("I_D (mA)")
    axes.set_title("N-channel JFET transfer characteristic (Shockley model)")
    axes.grid(True, alpha=GRID_ALPHA)
    axes.legend(loc="upper left", fontsize=8)
    axes.set_xlim(params.vp_v, 0.0)
    axes.set_ylim(bottom=0.0)
    figure.tight_layout()
    return figure


def plot_transfer_curve(params: JfetParams, out_path: Path, points: int = 101) -> Path:
    """Draw and save the transfer characteristic as a PNG.

    Args:
        params: JFET parameters; ``vp_v`` in V and ``idss_a`` in A.
        out_path: Destination PNG path; missing parent directories are created.
        points: Number of transfer-curve samples in [11, 1001].

    Returns:
        The path written.
    """
    figure = build_transfer_figure(params, points)
    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=PLOT_DPI)
    plt.close(figure)
    return destination
