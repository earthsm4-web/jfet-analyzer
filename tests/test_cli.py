"""Integration tests for the command-line interface (exit codes, output, plot)."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
J4 = ("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "15", "--rd-kohm", "2", "--rs-kohm", "1")


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "src/cli.py", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_success_prints_units_and_q_point():
    result = _run(*J4)
    assert result.returncode == 0
    assert "2.000 mA" in result.stdout
    assert "9.000 V" in result.stdout
    assert "saturation" in result.stdout


def test_json_output_is_valid():
    result = _run(*J4, "--json")
    data = json.loads(result.stdout)
    assert data["region"] == "saturation"
    assert abs(data["id_q_ma"] - 2.0) < 1e-6


def test_positive_vp_exits_2():
    result = _run("--vp-V", "1")
    assert result.returncode == 2
    assert "V_P" in (result.stdout + result.stderr)
    assert "Traceback" not in result.stderr


def test_zero_rs_exits_2():
    result = _run("--rs-kohm", "0")
    assert result.returncode == 2
    assert "R_S" in (result.stdout + result.stderr)
    assert "Traceback" not in result.stderr


def test_non_numeric_argument_exits_2():
    result = _run("--idss-mA", "abc")
    assert result.returncode == 2
    assert "Traceback" not in result.stderr


def test_low_supply_exits_3_with_warning():
    result = _run("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "6", "--rd-kohm", "2", "--rs-kohm", "1")
    assert result.returncode == 3
    assert "WARNING" in result.stdout


def test_single_vgs_point_is_reported():
    result = _run(*J4, "--vgs-V", "-2")
    assert result.returncode == 0
    assert "2.000 mA" in result.stdout
    assert "V_GS" in result.stdout


def test_forward_bias_vgs_exits_2():
    result = _run(*J4, "--vgs-V", "0.5")
    assert result.returncode == 2
    assert "Traceback" not in result.stderr


def test_save_plot_creates_file():
    result = _run(*J4, "--save-plot")
    assert result.returncode == 0
    plot = ROOT / "outputs" / "transfer_curve.png"
    assert plot.exists()
    assert plot.stat().st_size > 10_000
