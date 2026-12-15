"""Command-line entry point for the N-channel JFET analyzer.

Run from the project root:

    python src/cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1

Exit codes: 0 = success, 2 = invalid input / model limit on input,
3 = the solved operating point falls outside the Shockley saturation model.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from jfet_model import (
    InvalidParameterError,
    JfetParams,
    ModelLimitError,
    shockley_id,
    validate_curve_points,
)
from plots import plot_transfer
from self_bias import QPoint, SelfBiasCircuit, solve_q_point
from units import a_to_ma, kohm_to_ohm, ma_to_a

EXIT_OK = 0
EXIT_INVALID_INPUT = 2
EXIT_MODEL_LIMIT = 3

DEFAULT_PLOT_PATH = Path("outputs") / "transfer_curve.png"
RESIDUAL_LIMIT_A = 1e-9
CROSS_CHECK_LIMIT_A = 1e-9


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the JFET analyzer CLI."""
    parser = argparse.ArgumentParser(
        description="N-channel JFET DC transfer characteristic and self-bias Q-point (Shockley model).",
    )
    parser.add_argument("--idss-mA", dest="idss_ma", type=float, default=8.0, help="I_DSS in mA (default 8.0)")
    parser.add_argument("--vp-V", dest="vp_v", type=float, default=-4.0, help="V_P = V_GS(off) in V, negative (default -4.0)")
    parser.add_argument("--vdd-V", dest="vdd_v", type=float, default=15.0, help="supply V_DD in V (default 15.0)")
    parser.add_argument("--rd-kohm", dest="rd_kohm", type=float, default=2.0, help="drain resistor R_D in kOhm (default 2.0)")
    parser.add_argument("--rs-kohm", dest="rs_kohm", type=float, default=1.0, help="source resistor R_S in kOhm (must be > 0)")
    parser.add_argument("--curve-points", dest="curve_points", type=int, default=101, help="transfer-curve samples (default 101)")
    parser.add_argument("--vgs-V", dest="vgs_v", type=float, default=None, help="optional single V_GS point to evaluate")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--save-plot", action="store_true", help="write outputs/transfer_curve.png")
    return parser


def _pass_fail(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def _print_report(
    args: argparse.Namespace,
    params: JfetParams,
    q_point: QPoint,
    single_id_a: float | None,
    plot_path: Path | None,
) -> None:
    """Print the human-readable report with units on every line."""
    required_vds_v = q_point.vgs_q_v - params.vp_v
    saturation_ok = q_point.model_valid
    residual_ok = abs(q_point.residual_a) <= RESIDUAL_LIMIT_A
    cross_check = q_point.cross_check_delta_a
    cross_check_ok = math.isfinite(cross_check) and abs(cross_check) <= CROSS_CHECK_LIMIT_A

    print("JFET Self-Bias Analysis")
    print("  Model        : N-channel JFET, Shockley square-law (lambda = 0)")
    print(f"  I_DSS        : {a_to_ma(params.idss_a):.3f} mA")
    print(f"  V_P          : {params.vp_v:.3f} V")
    print(f"  V_DD         : {args.vdd_v:.3f} V")
    print(f"  R_D          : {args.rd_kohm:.3f} kOhm")
    print(f"  R_S          : {args.rs_kohm:.3f} kOhm")
    print()
    print("Q-POINT")
    print(f"  I_DQ         : {q_point.id_q_ma:.3f} mA")
    print(f"  V_GSQ        : {q_point.vgs_q_v:.3f} V")
    print(f"  V_DSQ        : {q_point.vds_q_v:.3f} V")
    print(f"  V_D          : {q_point.vd_v:.3f} V")
    print(f"  V_S          : {q_point.vs_v:.3f} V")
    print()
    print("VERIFICATION")
    print(f"  Region       : {q_point.region}")
    print(
        f"  Saturation   : V_DS ({q_point.vds_q_v:.3f} V) >= V_GS - V_P ({required_vds_v:.3f} V)"
        f"  -> {_pass_fail(saturation_ok)}"
    )
    print(
        f"  Residual     : {q_point.residual_a:.1e} A  (limit {RESIDUAL_LIMIT_A:.0e} A)"
        f"  -> {_pass_fail(residual_ok)}"
    )
    if math.isfinite(cross_check):
        print(
            f"  Cross-check  : bisection vs quadratic delta = {cross_check:.1e} A "
            f"(limit {CROSS_CHECK_LIMIT_A:.0e} A)  -> {_pass_fail(cross_check_ok)}"
        )
    else:
        print("  Cross-check  : bisection vs quadratic delta = n/a  -> NOT CHECKED")

    if single_id_a is not None:
        print()
        cutoff_note = " (cutoff)" if single_id_a == 0.0 else ""
        print(f"I_D at V_GS = {args.vgs_v:.3f} V : {a_to_ma(single_id_a):.3f} mA{cutoff_note}")

    for warning in q_point.warnings:
        print(warning)

    if plot_path is not None:
        print(f"Plot saved   : {plot_path}")


def _print_json(
    args: argparse.Namespace,
    params: JfetParams,
    q_point: QPoint,
    single_id_a: float | None,
    plot_path: Path | None,
) -> None:
    """Print the same result as machine-readable JSON."""
    payload = {
        "inputs": {
            "idss_ma": a_to_ma(params.idss_a),
            "vp_v": params.vp_v,
            "vdd_v": args.vdd_v,
            "rd_kohm": args.rd_kohm,
            "rs_kohm": args.rs_kohm,
        },
        "id_q_a": q_point.id_q_a,
        "id_q_ma": q_point.id_q_ma,
        "vgs_q_v": q_point.vgs_q_v,
        "vds_q_v": q_point.vds_q_v,
        "vd_v": q_point.vd_v,
        "vs_v": q_point.vs_v,
        "region": q_point.region,
        "model_valid": q_point.model_valid,
        "residual_a": q_point.residual_a,
        "cross_check_delta_a": (
            q_point.cross_check_delta_a if math.isfinite(q_point.cross_check_delta_a) else None
        ),
        "warnings": list(q_point.warnings),
        "single_point_id_ma": None if single_id_a is None else a_to_ma(single_id_a),
        "plot_path": None if plot_path is None else str(plot_path),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, solve, print and return the process exit code."""
    args = build_parser().parse_args(argv)

    try:
        validate_curve_points(args.curve_points)
        params = JfetParams(idss_a=ma_to_a(args.idss_ma), vp_v=args.vp_v)
        circuit = SelfBiasCircuit(
            vdd_v=args.vdd_v,
            rd_ohm=kohm_to_ohm(args.rd_kohm),
            rs_ohm=kohm_to_ohm(args.rs_kohm),
            jfet=params,
        )
        q_point = solve_q_point(circuit)
        single_id_a = None if args.vgs_v is None else shockley_id(args.vgs_v, params)
    except (InvalidParameterError, ModelLimitError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    plot_path: Path | None = None
    if args.save_plot:
        try:
            plot_path = plot_transfer(params, circuit, q_point, DEFAULT_PLOT_PATH, points=args.curve_points)
        except (InvalidParameterError, ModelLimitError) as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return EXIT_INVALID_INPUT

    if args.json:
        _print_json(args, params, q_point, single_id_a, plot_path)
    else:
        _print_report(args, params, q_point, single_id_a, plot_path)

    verified = math.isfinite(q_point.cross_check_delta_a) and (
        abs(q_point.cross_check_delta_a) <= CROSS_CHECK_LIMIT_A
    )
    return EXIT_OK if q_point.model_valid and verified else EXIT_MODEL_LIMIT


if __name__ == "__main__":
    sys.exit(main())
