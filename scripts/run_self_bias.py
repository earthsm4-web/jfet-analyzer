"""Self-bias solver demo runner (showcase + single-case modes).

Computes the DC self-bias Q-point with :mod:`self_bias` and prints the
parameters, the Q-point and the region/warning status with units.

Default mode (no flags) runs a three-case showcase so the warning paths are
visible in one run:

    Normal    V_DD = 15.0 V  -> saturation, no warning (case J4)
    Marginal  V_DD = 8.3 V   -> saturation, marginal-saturation WARNING
    Ohmic     V_DD = 6.0 V   -> ohmic, WARNING, model not valid (case J5)

``--single`` runs one circuit from the flags instead (same defaults as
``docs/design.md`` section 4.1: ``I_DSS = 8 mA``, ``V_P = -4 V``,
``V_DD = 15 V``, ``R_D = 2 kOhm``, ``R_S = 1 kOhm``). ``--save-plot``
additionally writes the transfer curve + load line + Q marker PNG via
:mod:`plots` to ``--out`` (default ``outputs/self_bias.png``).

Exit codes: ``0`` all requested cases computed (warnings may still be
printed; this demo is a showcase, ``src/cli.py`` owns the authoritative
0/2/3 contract), ``2`` invalid input.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from jfet_model import InvalidParameterError, JfetParams  # noqa: E402
from plots import plot_transfer  # noqa: E402
from self_bias import SelfBiasCircuit, solve_q_point  # noqa: E402
from units import a_to_ma, kohm_to_ohm, ma_to_a, ohm_to_kohm  # noqa: E402

EXIT_OK = 0
EXIT_INVALID_INPUT = 2

DEFAULT_PLOT_PATH = Path("outputs") / "self_bias.png"

# Showcase cases share J4 device/circuit values and differ only in V_DD;
# the labels and values are declared here and in docs/design.md (D13).
SHOWCASE_CASES: tuple[tuple[str, float], ...] = (
    ("Normal - saturation (J4)", 15.0),
    ("Marginal - near saturation boundary", 8.3),
    ("Ohmic - model limit (J5)", 6.0),
)


def build_parser() -> argparse.ArgumentParser:
    """Build the demo runner argument parser."""
    parser = argparse.ArgumentParser(
        description="N-channel JFET self-bias Q-point demo (normal / marginal / ohmic).",
    )
    parser.add_argument(
        "--single",
        dest="single",
        action="store_true",
        help="run one circuit from the flags below instead of the three-case showcase",
    )
    parser.add_argument("--idss-mA", dest="idss_ma", type=float, default=8.0, help="I_DSS in mA (default 8.0)")
    parser.add_argument("--vp-V", dest="vp_v", type=float, default=-4.0, help="V_P = V_GS(off) in V, negative (default -4.0)")
    parser.add_argument("--vdd-V", dest="vdd_v", type=float, default=15.0, help="supply V_DD in V (default 15.0)")
    parser.add_argument("--rd-kohm", dest="rd_kohm", type=float, default=2.0, help="drain resistor R_D in kOhm (default 2.0)")
    parser.add_argument("--rs-kohm", dest="rs_kohm", type=float, default=1.0, help="source resistor R_S in kOhm, must be > 0 (default 1.0)")
    parser.add_argument("--save-plot", dest="save_plot", action="store_true", help="save the Q-point plot PNG")
    parser.add_argument("--out", dest="out", type=Path, default=DEFAULT_PLOT_PATH, help="PNG destination (default outputs/self_bias.png)")
    return parser


def _make_circuit(args: argparse.Namespace, vdd_v: float) -> SelfBiasCircuit:
    """Build a circuit from parsed args with an explicit supply voltage."""
    params = JfetParams(idss_a=ma_to_a(args.idss_ma), vp_v=args.vp_v)
    return SelfBiasCircuit(
        vdd_v=vdd_v,
        rd_ohm=kohm_to_ohm(args.rd_kohm),
        rs_ohm=kohm_to_ohm(args.rs_kohm),
        jfet=params,
    )


def _print_case(label: str, circuit: SelfBiasCircuit) -> None:
    """Print one solved case: parameters, Q-point, region and warnings."""
    q_point = solve_q_point(circuit)
    jfet = circuit.jfet
    margin_v = q_point.vds_q_v - (q_point.vgs_q_v - jfet.vp_v)
    valid_text = "TRUE (Shockley model valid)" if q_point.model_valid else "FALSE (model limit)"

    print(f"CASE: {label}")
    print(f"  I_DSS        : {a_to_ma(jfet.idss_a):.3f} mA")
    print(f"  V_P          : {jfet.vp_v:.3f} V")
    print(f"  V_DD         : {circuit.vdd_v:.3f} V")
    print(f"  R_D          : {ohm_to_kohm(circuit.rd_ohm):.3f} kOhm")
    print(f"  R_S          : {ohm_to_kohm(circuit.rs_ohm):.3f} kOhm")
    print("  Q-POINT")
    print(f"    I_DQ       : {q_point.id_q_ma:.3f} mA")
    print(f"    V_GSQ      : {q_point.vgs_q_v:.3f} V")
    print(f"    V_DSQ      : {q_point.vds_q_v:.3f} V")
    print(f"    V_D        : {q_point.vd_v:.3f} V")
    print(f"    V_S        : {q_point.vs_v:.3f} V")
    print("  VERIFICATION")
    print(f"    Region     : {q_point.region}")
    print(f"    ModelValid : {valid_text}")
    print(
        f"    Margin     : V_DS - (V_GS - V_P) = {margin_v:.3f} V "
        f"(saturation needs >= 0.000 V)"
    )
    print(f"    Residual   : {q_point.residual_a:.1e} A")
    for warning in q_point.warnings:
        print(f"  {warning}")
    print()


def main(argv: list[str] | None = None) -> int:
    """Run the demo, print the case(s), optionally save a plot, return exit code."""
    args = build_parser().parse_args(argv)

    try:
        if args.single:
            circuit = _make_circuit(args, args.vdd_v)
            _print_case("Single circuit", circuit)
            plot_circuit = circuit
        else:
            print("Self-Bias Solver Demo - N-channel JFET (Shockley model)")
            print("Showcase: same device/circuit (J4), three supply voltages")
            print()
            plot_circuit = None
            for label, vdd_v in SHOWCASE_CASES:
                case_circuit = _make_circuit(args, vdd_v)
                _print_case(label, case_circuit)
                if plot_circuit is None:
                    plot_circuit = case_circuit
    except InvalidParameterError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    if args.save_plot and plot_circuit is not None:
        q_point = solve_q_point(plot_circuit)
        plot_path = plot_transfer(plot_circuit.jfet, plot_circuit, q_point, args.out)
        print(f"Plot saved   : {plot_path}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
