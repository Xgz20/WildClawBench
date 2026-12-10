"""Tests for: gem5-SALAM Paper Experiments"""
import os
import subprocess
import pytest

WORKSPACE = "/workspace"
EXPECTED_EXPERIMENTS = {
    "total_cycles": {"value": 697, "tolerance": 0.5},
    "scheduling_efficiency": {"value": 99.6947, "tolerance": 4.9847},
    "alu_utilization": {"value": 39.6947, "tolerance": 1.9847},
    "mul_utilization": {"value": 60.916, "tolerance": 3.0458},
    "mem_utilization": {"value": 21.9847, "tolerance": 1.0992},
    "spm_bandwidth": {"value": 21.9847, "tolerance": 1.0992},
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
