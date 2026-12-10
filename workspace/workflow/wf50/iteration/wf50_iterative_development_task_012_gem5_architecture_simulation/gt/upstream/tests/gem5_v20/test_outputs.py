"""Tests for: gem5 v20 Paper Experiments"""
import os
import subprocess
import pytest

WORKSPACE = "/workspace"
EXPECTED_EXPERIMENTS = {
    "l1d_hit_rate": {"value": 68.5185, "tolerance": 3.4259},
    "l1i_hit_rate": {"value": 81.3953, "tolerance": 4.0698},
    "l2_hit_rate": {"value": 68.1319, "tolerance": 3.4066},
    "branch_pred_accuracy": {"value": 71.7647, "tolerance": 3.5882},
    "ipc": {"value": 0.2328, "tolerance": 0.0116},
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
