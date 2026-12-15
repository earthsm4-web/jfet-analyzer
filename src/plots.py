"""Transfer-characteristic plot: Shockley curve, self-bias line and Q-point.

Only data already computed by :mod:`jfet_model` and :mod:`self_bias` is drawn,
so the figure never disagrees with the numbers printed by the CLI.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: write files only, never open a window

import matplotlib.pyplot as plt  # noqa: E402  (must follow matplotlib.use)

from jfet_model import JfetParams, transfer_curve  # noqa: E402
from self_bias import QPoint, SelfBiasCircuit  # noqa: E402
from units import a_to_ma, ohm_to_kohm  # noqa: E402


def plot_transfer(
    params: JfetParams,
    circuit: SelfBiasCircuit,
    q_point: QPoint,
    out_path: Path,
    points: int = 101,
) -> Path:
    """Draw the transfer curve, the self-bias load line and the Q-point.

    Args:
        params: JFET parameters.
        circuit: Self-bias circuit (supplies R_S for the load line).
        q_point: Operating point to mark.
        out_path: Destination PNG path; parent directories are created.
        points: Number of transfer-curve samples.

    Returns:
        The path written.
    """
    curve = transfer_curve(params, points)
    vgs_v = [sample[0] for sample in curve]
    id_ma = [a_to_ma(sample[1]) for sample in curve]

    line_vgs_v = [params.vp_v, 0.0]
    line_id_ma = [a_to_ma(-voltage / circuit.rs_ohm) for voltage in line_vgs_v]

    figure, axes = plt.subplots(figsize=(7.4, 4.8))
    axes.plot(vgs_v, id_ma, color="#0b6e4f", linewidth=2.2, label="Shockley transfer curve")
    axes.plot(
        line_vgs_v,
        line_id_ma,
        color="#a65a2c",
        linewidth=1.8,
        linestyle="--",
        label=f"Self-bias line: I_D = -V_GS / R_S (R_S = {ohm_to_kohm(circuit.rs_ohm):.3f} kOhm)",
    )
    axes.plot(
        [q_point.vgs_q_v],
        [q_point.id_q_ma],
        marker="o",
        markersize=8,
        color="#c1121f",
        linestyle="none",
        label="Q-point",
    )
    axes.annotate(
        f"Q  ({q_point.vgs_q_v:.3f} V, {q_point.id_q_ma:.3f} mA)\n{q_point.region}",
        xy=(q_point.vgs_q_v, q_point.id_q_ma),
        xytext=(10, 14),
        textcoords="offset points",
        fontsize=9,
        color="#7f1010",
    )

    axes.set_xlabel("V_GS (V)")
    axes.set_ylabel("I_D (mA)")
    axes.set_title("N-channel JFET transfer characteristic and DC self-bias Q-point")
    axes.grid(True, alpha=0.35)
    axes.legend(loc="upper left", fontsize=8)
    axes.set_xlim(params.vp_v, 0.0)
    axes.set_ylim(bottom=0.0)

    destination = Path(out_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination
