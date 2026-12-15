"""Integration tests for the self-bias solver demo script."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/run_self_bias.py", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_showcase_prints_normal_marginal_and_ohmic_cases():
    result = _run()

    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "Normal" in out
    assert "Marginal" in out
    assert "Ohmic" in out
    assert "2.000 mA" in out
    assert "9.000 V" in out
    assert "marginal" in out
    assert "0.300 V" in out
    assert "ohmic" in out
    assert "WARNING" in out


def test_single_mode_reports_j4_q_point_without_warning():
    result = _run("--single")

    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "2.000 mA" in out
    assert "-2.000 V" in out
    assert "9.000 V" in out
    assert "saturation" in out
    assert "WARNING" not in out


def test_single_mode_rejects_positive_vp():
    result = _run("--single", "--vp-V", "1")

    assert result.returncode == 2
    assert "V_P" in result.stderr
    assert "Traceback" not in result.stderr


def test_save_plot_writes_png(tmp_path):
    out = tmp_path / "self_bias.png"
    result = _run("--single", "--save-plot", "--out", str(out))

    assert result.returncode == 0, result.stderr
    assert out.exists()
    assert out.stat().st_size > 10_000
