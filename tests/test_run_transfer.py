"""Integration tests for the transfer-model demo script."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/run_transfer.py", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_demo_prints_parameters_results_and_units(tmp_path):
    out = tmp_path / "transfer_model.png"
    result = _run("--out", str(out))

    assert result.returncode == 0, result.stderr
    combined = result.stdout
    for expected in (
        "I_DSS",
        "8.000 mA",
        "V_P",
        "-4.000 V",
        "-2.000 V",
        "2.000 mA",
        "101",
        "Plot saved",
    ):
        assert expected in combined
    assert out.exists()
    assert out.stat().st_size > 10_000


def test_demo_evaluates_single_vgs_point(tmp_path):
    out = tmp_path / "transfer_model.png"
    result = _run("--vgs-V", "-1", "--out", str(out))

    assert result.returncode == 0, result.stderr
    assert "I_D at V_GS = -1.000 V : 4.500 mA" in result.stdout


def test_demo_rejects_positive_vp(tmp_path):
    result = _run("--vp-V", "1", "--out", str(tmp_path / "x.png"))

    assert result.returncode == 2
    assert "V_P" in result.stderr
    assert "Traceback" not in result.stderr


def test_demo_rejects_forward_bias_vgs(tmp_path):
    result = _run("--vgs-V", "0.5", "--out", str(tmp_path / "x.png"))

    assert result.returncode == 2
    assert "V_GS" in result.stderr
    assert "Traceback" not in result.stderr


def test_demo_rejects_bad_curve_points(tmp_path):
    result = _run("--curve-points", "5", "--out", str(tmp_path / "x.png"))

    assert result.returncode == 2
    assert "points" in result.stderr
