"""DC self-bias Q-point for a single N-channel JFET.

The Q-point is the intersection of the Shockley transfer curve with the
self-bias line ``V_GS = -I_D * R_S``. It is solved by bisection on

    f(I_D) = I_D - shockley_id(-I_D * R_S)

using the cutoff-aware current from :mod:`jfet_model`, and cross-checked
against the closed-form quadratic solution. Only roots inside the physical
window ``V_P <= V_GS <= 0`` are accepted.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from jfet_model import InvalidParameterError, JfetParams, shockley_id
from units import a_to_ma

REGION_SATURATION = "saturation"
REGION_OHMIC = "ohmic"
REGION_CUTOFF = "cutoff"

MIN_ITERATIONS = 50
"""Fewer bisection steps than this cannot resolve a milliamp-scale root."""

DEFAULT_ITERATIONS = 200

CUTOFF_CURRENT_A = 1e-12
"""Below this drain current the device is treated as cut off."""

VOLTAGE_TOLERANCE_V = 1e-12

MARGINAL_SATURATION_MARGIN_V = 0.5
"""Saturation margin (V) below which a marginal-saturation warning is raised.

The margin is ``V_DS - (V_GS - V_P)`` at the Q-point. A design constant
declared in docs/design.md decision D13, not a hidden value: below 0.5 V
the Q-point still counts as saturation, but a small supply or resistor
change can push the device into the ohmic region.
"""

MIN_VDD_V = 1.0
"""Contract minimum supply voltage (V)."""

MAX_VDD_V = 30.0
"""Contract maximum supply voltage (V)."""

MIN_RD_OHM = 0.0
"""Contract minimum drain resistor (ohm)."""

MAX_RD_OHM = 100e3
"""Contract maximum drain resistor (ohm) = 100 kOhm."""

MAX_RS_OHM = 100e3
"""Contract maximum source resistor (ohm) = 100 kOhm."""

ROOT_RELATIVE_TOLERANCE = 1e-9
"""Relative slack when accepting a closed-form root at the I_DSS boundary."""


@dataclass(frozen=True)
class SelfBiasCircuit:
    """Self-bias circuit: gate grounded through R_G (I_G ~ 0), source resistor R_S.

    Attributes:
        vdd_v: Supply voltage in V.
        rd_ohm: Drain resistor in ohm.
        rs_ohm: Source resistor in ohm; must be > 0.
        jfet: JFET parameters.
    """

    vdd_v: float
    rd_ohm: float
    rs_ohm: float
    jfet: JfetParams

    def __post_init__(self) -> None:
        _validate_circuit(self.vdd_v, self.rd_ohm, self.rs_ohm)


@dataclass(frozen=True)
class QPoint:
    """DC operating point and the evidence used to trust it."""

    id_q_a: float
    vgs_q_v: float
    vds_q_v: float
    vd_v: float
    vs_v: float
    region: str
    model_valid: bool
    residual_a: float
    cross_check_delta_a: float
    warnings: tuple[str, ...]

    @property
    def id_q_ma(self) -> float:
        """Drain current at the Q-point in mA."""
        return a_to_ma(self.id_q_a)


def _validate_circuit(vdd_v: float, rd_ohm: float, rs_ohm: float) -> None:
    """Validate the circuit against the ranges in docs/design.md §7.1."""
    for name, value in (("V_DD", vdd_v), ("R_D", rd_ohm), ("R_S", rs_ohm)):
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise InvalidParameterError(f"{name} must be a finite number (got {value!r})")
    if not MIN_VDD_V <= vdd_v <= MAX_VDD_V:
        raise InvalidParameterError(
            f"V_DD must be within [{MIN_VDD_V:.0f}, {MAX_VDD_V:.0f}] V "
            f"(got {vdd_v:.3f} V)"
        )
    if not MIN_RD_OHM <= rd_ohm <= MAX_RD_OHM:
        raise InvalidParameterError(
            f"R_D must be within [{MIN_RD_OHM:.0f}, {MAX_RD_OHM / 1e3:.0f}] kOhm "
            f"(got {rd_ohm / 1e3:.3f} kOhm)"
        )
    if not 0.0 < rs_ohm <= MAX_RS_OHM:
        raise InvalidParameterError(
            f"R_S must be greater than 0 and at most {MAX_RS_OHM / 1e3:.0f} kOhm; "
            f"self-bias needs R_S (got {rs_ohm / 1e3:.6f} kOhm)"
        )


def _bisect(objective, lo: float, hi: float, iterations: int) -> float:
    """Bisection on a sign-changing bracket ``[lo, hi]`` (A, A, dimensionless)."""
    f_lo = objective(lo)
    f_hi = objective(hi)
    if not f_lo < 0.0 < f_hi:
        raise InvalidParameterError(
            f"no sign change in bracket [{lo:.6g}, {hi:.6g}] A "
            f"(f(lo)={f_lo:.6g}, f(hi)={f_hi:.6g})"
        )
    for _ in range(iterations):
        mid = 0.5 * (lo + hi)
        if objective(mid) < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _valid_quadratic_roots(circuit: SelfBiasCircuit) -> list[float]:
    """Closed-form roots of the self-bias equation, filtered to physics."""
    jfet = circuit.jfet
    a = circuit.rs_ohm / jfet.vp_v  # negative for an N-channel JFET
    coeff_a = jfet.idss_a * a * a
    coeff_b = 2.0 * jfet.idss_a * a - 1.0
    coeff_c = jfet.idss_a
    if abs(coeff_a) < 1e-30:
        return []
    discriminant = coeff_b * coeff_b - 4.0 * coeff_a * coeff_c
    if discriminant < 0.0:
        return []
    root = math.sqrt(discriminant)
    # Stable form: avoids the catastrophic cancellation the textbook formula
    # suffers for small R_S, where the two roots differ by many orders of
    # magnitude and the small one loses all its significant digits.
    stable = -0.5 * (coeff_b + math.copysign(root, coeff_b))
    if stable == 0.0:
        candidates = [-coeff_b / (2.0 * coeff_a)]
    else:
        candidates = [stable / coeff_a, coeff_c / stable]
    valid: list[float] = []
    for current_a in candidates:
        if not math.isfinite(current_a):
            continue
        if 0.0 <= current_a <= jfet.idss_a * (1.0 + ROOT_RELATIVE_TOLERANCE):
            vgs_v = -current_a * circuit.rs_ohm
            if jfet.vp_v - VOLTAGE_TOLERANCE_V <= vgs_v <= 0.0:
                valid.append(current_a)
    return valid


def solve_q_point(circuit: SelfBiasCircuit, iterations: int = DEFAULT_ITERATIONS) -> QPoint:
    """Solve the DC self-bias operating point.

    Args:
        circuit: Supply and resistor values plus the JFET parameters.
        iterations: Bisection steps (>= 50).

    Returns:
        A :class:`QPoint` with the currents, voltages, region label and the
        residual / cross-check evidence.

    Raises:
        InvalidParameterError: for bad circuit values, too few iterations, or
            when the bracket has no sign change.
    """
    if isinstance(iterations, bool) or not isinstance(iterations, int):
        raise InvalidParameterError(f"iterations must be an integer (got {iterations!r})")
    if iterations < MIN_ITERATIONS:
        raise InvalidParameterError(
            f"iterations must be at least {MIN_ITERATIONS} (got {iterations})"
        )

    jfet = circuit.jfet
    rs = circuit.rs_ohm

    def objective(current_a: float) -> float:
        return current_a - shockley_id(-current_a * rs, jfet)

    id_q_a = _bisect(objective, 0.0, jfet.idss_a, iterations)
    vgs_q_v = -id_q_a * rs
    vd_v = circuit.vdd_v - id_q_a * circuit.rd_ohm
    vs_v = id_q_a * rs
    vds_q_v = vd_v - vs_v

    residual_a = id_q_a - shockley_id(vgs_q_v, jfet)

    warnings: list[str] = []
    roots = _valid_quadratic_roots(circuit)
    if roots:
        cross_check_delta_a = min(abs(id_q_a - root) for root in roots)
    else:
        cross_check_delta_a = math.nan
        warnings.append(
            "WARNING: closed-form cross-check found no valid root; bisection result only"
        )

    vds_required_v = vgs_q_v - jfet.vp_v
    if id_q_a < CUTOFF_CURRENT_A:
        region = REGION_CUTOFF
    elif vds_q_v >= vds_required_v - VOLTAGE_TOLERANCE_V:
        region = REGION_SATURATION
        margin_v = vds_q_v - vds_required_v
        if margin_v < MARGINAL_SATURATION_MARGIN_V:
            warnings.append(
                f"WARNING: marginal saturation - V_DS margin above V_GS - V_P "
                f"is only {margin_v:.3f} V (threshold "
                f"{MARGINAL_SATURATION_MARGIN_V:.3f} V); a small supply or "
                "resistor change can push the JFET into the ohmic region"
            )
    else:
        region = REGION_OHMIC
        warnings.append(
            f"WARNING: V_DS ({vds_q_v:.3f} V) < V_GS - V_P ({vds_required_v:.3f} V); "
            "the JFET is in the ohmic region, which the Shockley model in this lab does not cover"
        )

    return QPoint(
        id_q_a=id_q_a,
        vgs_q_v=vgs_q_v,
        vds_q_v=vds_q_v,
        vd_v=vd_v,
        vs_v=vs_v,
        region=region,
        model_valid=region == REGION_SATURATION,
        residual_a=residual_a,
        cross_check_delta_a=cross_check_delta_a,
        warnings=tuple(warnings),
    )
