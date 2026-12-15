"""Shockley square-law model for a single N-channel JFET (DC, saturation only).

Model assumptions (see docs/design.md §3.2):
    I_D = I_DSS * (1 - V_GS / V_P)**2      for  V_P <= V_GS <= 0,  V_P < 0
    I_D = 0                               for  V_GS <= V_P   (cutoff)
    V_GS > 0 is outside this lab's model  -> ModelLimitError

No channel-length modulation (lambda = 0), no temperature dependence, no
gate current, and no ohmic-region model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MIN_IDSS_A = 0.0
"""Exclusive lower bound for I_DSS (A); zero current is not a usable JFET."""

MAX_IDSS_A = 0.1
"""Inclusive upper bound for I_DSS (A) = 100 mA, matching the I/O contract."""

MIN_VP_V = -20.0
"""Inclusive lower bound for V_P (V)."""

MAX_VP_V = -0.1
"""Inclusive upper bound for V_P (V); V_P must be negative for an N-channel JFET."""

MIN_CURVE_POINTS = 11
MAX_CURVE_POINTS = 1001


class InvalidParameterError(ValueError):
    """A parameter is outside the range this project supports."""


class ModelLimitError(ValueError):
    """The Shockley model does not cover the requested bias point."""


@dataclass(frozen=True)
class JfetParams:
    """Small-signal identity of one N-channel JFET.

    Attributes:
        idss_a: Saturation current at V_GS = 0, in A.
        vp_v: Pinch-off voltage V_GS(off), in V. Must be negative.
    """

    idss_a: float
    vp_v: float

    def __post_init__(self) -> None:
        validate_jfet(self.idss_a, self.vp_v)


def validate_jfet(idss_a: float, vp_v: float) -> None:
    """Validate JFET parameters.

    Args:
        idss_a: I_DSS in A.
        vp_v: V_P in V (negative for N-channel).

    Raises:
        InvalidParameterError: if a value is non-finite or out of range.
    """
    if not isinstance(idss_a, (int, float)) or not math.isfinite(idss_a):
        raise InvalidParameterError(f"I_DSS must be a finite number (got {idss_a!r})")
    if not isinstance(vp_v, (int, float)) or not math.isfinite(vp_v):
        raise InvalidParameterError(f"V_P must be a finite number (got {vp_v!r})")
    if not MIN_IDSS_A < idss_a <= MAX_IDSS_A:
        raise InvalidParameterError(
            f"I_DSS must be in (0, {MAX_IDSS_A * 1e3:.0f}] mA (got {idss_a * 1e3:.3f} mA)"
        )
    if not MIN_VP_V <= vp_v <= MAX_VP_V:
        raise InvalidParameterError(
            f"V_P must be negative and within [{MIN_VP_V:.0f}, {MAX_VP_V:.1f}] V "
            f"(got {vp_v:.3f} V); use the V_GS(off) sign convention, not the positive magnitude"
        )


def shockley_id(vgs_v: float, params: JfetParams) -> float:
    """Drain current at a given gate-source voltage.

    Args:
        vgs_v: Gate-source voltage in V.
        params: JFET parameters.

    Returns:
        Drain current in A (0.0 in cutoff).

    Raises:
        InvalidParameterError: if ``vgs_v`` is not finite.
        ModelLimitError: if ``vgs_v`` is positive (forward gate bias).
    """
    if not isinstance(vgs_v, (int, float)) or not math.isfinite(vgs_v):
        raise InvalidParameterError(f"V_GS must be a finite number (got {vgs_v!r})")
    if vgs_v > 0.0:
        raise ModelLimitError(
            f"V_GS = {vgs_v:.3f} V is above 0 V; outside the Shockley model range "
            "for an N-channel JFET in this lab"
        )
    if vgs_v <= params.vp_v:
        return 0.0
    return params.idss_a * (1.0 - vgs_v / params.vp_v) ** 2


def validate_curve_points(points: int) -> None:
    """Validate the number of transfer-curve samples.

    Args:
        points: Requested sample count.

    Raises:
        InvalidParameterError: if ``points`` is not an integer in [11, 1001].
    """
    if isinstance(points, bool) or not isinstance(points, int):
        raise InvalidParameterError(f"points must be an integer (got {points!r})")
    if not MIN_CURVE_POINTS <= points <= MAX_CURVE_POINTS:
        raise InvalidParameterError(
            f"points must be within [{MIN_CURVE_POINTS}, {MAX_CURVE_POINTS}] (got {points})"
        )


def transfer_curve(params: JfetParams, points: int = 101) -> list[tuple[float, float]]:
    """Sample the transfer characteristic from pinch-off to V_GS = 0.

    Args:
        params: JFET parameters.
        points: Number of samples, inclusive of both endpoints.

    Returns:
        List of ``(vgs_v, id_a)`` pairs in (V, A) with ``points`` entries.

    Raises:
        InvalidParameterError: if ``points`` is outside [11, 1001].
    """
    validate_curve_points(points)

    span_v = 0.0 - params.vp_v
    step_v = span_v / (points - 1)
    curve: list[tuple[float, float]] = []
    for index in range(points):
        vgs_v = 0.0 if index == points - 1 else params.vp_v + index * step_v
        curve.append((vgs_v, shockley_id(vgs_v, params)))
    return curve
