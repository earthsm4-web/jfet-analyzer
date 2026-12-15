"""Engineering-unit boundary conversions.

Every calculation in this project runs in SI base units (A, V, ohm). These
helpers exist so the engineering units used by the CLI and the lab handout
(mA, kOhm) are converted in exactly one place, at the input/output boundary.
"""

MA_PER_A = 1e3
"""Milliamperes in one ampere."""

OHM_PER_KOHM = 1e3
"""Ohms in one kilo-ohm."""


def ma_to_a(value_ma: float) -> float:
    """Convert a current in mA to A."""
    return value_ma / MA_PER_A


def a_to_ma(value_a: float) -> float:
    """Convert a current in A to mA."""
    return value_a * MA_PER_A


def kohm_to_ohm(value_kohm: float) -> float:
    """Convert a resistance in kOhm to ohm."""
    return value_kohm * OHM_PER_KOHM


def ohm_to_kohm(value_ohm: float) -> float:
    """Convert a resistance in ohm to kOhm."""
    return value_ohm / OHM_PER_KOHM
