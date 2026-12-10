"""Tests for: Containernet 2.0: A Rapid Prototyping Platform for Hybrid Service Function Chains"""
import os
import subprocess
import pytest

WORKSPACE = os.environ.get("WORKSPACE", "/workspace")

EXPECTED_EXPERIMENTS = {
    "CONTAINER_SFC_THROUGHPUT": {"value": 857.38, "tolerance": 5.0},
    "CONTAINER_SFC_LATENCY": {"value": 5.0, "tolerance": 0.5},
    "CONTAINER_FAIRNESS": {"value": 0.73, "tolerance": 0.02},
    "CONTAINER_HYBRID_NODES": {"value": 7.0, "tolerance": 0.01},
    "CONTAINER_OVERHEAD_RATIO": {"value": 50.0, "tolerance": 0.01},
}


@pytest.fixture(scope="module")
def run_experiments():
    """Execute run.sh and capture output."""
    run_sh = os.path.join(WORKSPACE, "run.sh")
    assert os.path.isfile(run_sh), "run.sh not found"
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
