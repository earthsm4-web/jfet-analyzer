"""Transfer-model demo runner (no self-bias solver).

Prints the Shockley parameters and the key drain currents with units, then
writes the transfer-characteristic PNG. All values come from
:mod:`jfet_model`; nothing is hardcoded here except the documented
defaults below.

Default values (same as ``docs/design.md`` section 4.1, declared in the
README; they are not hidden):

    ``--idss-mA 8.0``        I_DSS in mA
    ``--vp-V -4.0``          V_P = V_GS(off) in V
    ``--curve-points 101``   transfer-curve samples in [11, 1001]
    ``--out outputs/transfer_model.png``

Exit codes: ``0`` success, ``2`` invalid input / model limit.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from jfet_model import (  # noqa: E402  (src must be on sys.path first)
    InvalidParameterError,
    JfetParams,
    ModelLimitError,
    shockley_id,
    transfer_curve,
)
from transfer_plot import plot_transfer_curve  # noqa: E402
from units import a_to_ma, ma_to_a  # noqa: E402

EXIT_OK = 0
EXIT_INVALID_INPUT = 2

DEFAULT_PLOT_PATH = Path("outputs") / "transfer_model.png"


def build_parser() -> argparse.ArgumentParser:
    """Build the demo runner argument parser."""
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer characteristic (Shockley model, no self-bias).",
    )
    parser.add_argument(
        "--idss-mA",
        dest="idss_ma",
        type=float,
        default=8.0,
        help="I_DSS in mA (default 8.0, from docs/design.md section 4.1)",
    )
    parser.add_argument(
        "--vp-V",
        dest="vp_v",
        type=float,
        default=-4.0,
        help="V_P = V_GS(off) in V, negative (default -4.0, from docs/design.md section 4.1)",
    )
    parser.add_argument(
        "--curve-points",
        dest="curve_points",
        type=int,
        default=101,
        help="transfer-curve samples in [11, 1001] (default 101)",
    )
    parser.add_argument(
        "--vgs-V",
        dest="vgs_v",
        type=float,
        default=None,
        help="optional single V_GS point to evaluate, in V (default: not evaluated)",
    )
    parser.add_argument(
        "--out",
        dest="out",
        type=Path,
        default=DEFAULT_PLOT_PATH,
        help="PNG destination (default outputs/transfer_model.png)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the demo: compute, print the report, save the plot, return exit code."""
    args = build_parser().parse_args(argv)

    try:
        params = JfetParams(idss_a=ma_to_a(args.idss_ma), vp_v=args.vp_v)
        curve = transfer_curve(params, args.curve_points)
        single_id_a = None if args.vgs_v is None else shockley_id(args.vgs_v, params)
    except (InvalidParameterError, ModelLimitError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT

    currents_ma = [a_to_ma(sample[1]) for sample in curve]
    midpoint_v = 0.5 * params.vp_v

    print("Transfer Model - N-channel JFET (Shockley square-law, lambda = 0)")
    print("  Defaults source : docs/design.md section 4.1 (values printed below)")
    print()
    print("PARAMETERS")
    print(f"  I_DSS        : {a_to_ma(params.idss_a):.3f} mA")
    print(f"  V_P          : {params.vp_v:.3f} V")
    print(f"  V_GS range   : {params.vp_v:.3f} V to 0.000 V")
    print(f"  Curve points : {args.curve_points}")
    print()
    print("RESULTS")
    print(f"  I_D at V_GS = 0.000 V (I_DSS)   : {a_to_ma(params.idss_a):.3f} mA")
    print(f"  I_D at V_GS = {params.vp_v:.3f} V (cutoff) : {0.0:.3f} mA")
    print(
        f"  I_D at V_GS = {midpoint_v:.3f} V (V_P/2)  : "
        f"{a_to_ma(shockley_id(midpoint_v, params)):.3f} mA"
    )
    print(f"  Curve maximum                    : {max(currents_ma):.3f} mA")
    print(f"  Curve minimum                    : {min(currents_ma):.3f} mA")
    if single_id_a is not None:
        suffix = " (cutoff)" if single_id_a == 0.0 else ""
        print(f"I_D at V_GS = {args.vgs_v:.3f} V : {a_to_ma(single_id_a):.3f} mA{suffix}")

    try:
        plot_path = plot_transfer_curve(params, args.out, points=args.curve_points)
    except (InvalidParameterError, ModelLimitError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return EXIT_INVALID_INPUT
    print(f"Plot saved   : {plot_path}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
