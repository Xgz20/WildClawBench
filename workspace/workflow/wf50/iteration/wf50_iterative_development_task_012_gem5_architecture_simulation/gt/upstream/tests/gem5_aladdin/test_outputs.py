"""Tests for: gem5-Aladdin Paper Experiments"""
import os
import subprocess
import pytest

WORKSPACE = "/workspace"
EXPECTED_EXPERIMENTS = {
    "dma_baseline_cycles": {"value": 139, "tolerance": 0.5},
    "dma_pipelined_cycles": {"value": 133, "tolerance": 0.5},
    "dma_triggered_cycles": {"value": 130, "tolerance": 0.5},
    "cache_accel_cycles": {"value": 1808, "tolerance": 0.5},
    "edp_improvement": {"value": 1.1433, "tolerance": 0.0572},
    "speedup_vs_cpu": {"value": 12.4615, "tolerance": 0.6231},
}


@pytest.fixture(scope="module")
def run_experiments():
    """Execute run.sh and capture output."""
    run_sh = os.path.join(WORKSPACE, "run.sh")
    assert os.path.isfile(run_sh), "run.sh not found"
    assert os.access(run_sh, os.X_OK), "run.sh not executable"
    result = subprocess.run(
        ["bash", run_sh], cwd=WORKSPACE,
        capture_output=True, text=True, timeout=300,
    )
    assert result.returncode == 0, f"run.sh failed:\n{result.stderr}"
    return result.stdout


def parse_results(stdout):
    """Parse KEY: VALUE lines."""
    results = {}
    for line in stdout.strip().split("\n"):
        if ":" in line:
            key, _, val = line.partition(":")
            try:
                results[key.strip()] = float(val.strip())
            except ValueError:
                continue
    return results


def test_experiment_count(run_experiments):
    """All expected experiments present."""
    results = parse_results(run_experiments)
    missing = set(EXPECTED_EXPERIMENTS.keys()) - set(results.keys())
    assert not missing, f"Missing: {missing}"


@pytest.mark.parametrize("exp_name,expected", EXPECTED_EXPERIMENTS.items())
def test_experiment_value(run_experiments, exp_name, expected):
    """Each result within tolerance."""
    results = parse_results(run_experiments)
    assert exp_name in results, f"'{exp_name}' not in output"
    actual = results[exp_name]
    assert abs(actual - expected["value"]) <= expected["tolerance"], (
        f"'{exp_name}': got {actual}, expected {expected['value']} +/- {expected['tolerance']}"
    )
