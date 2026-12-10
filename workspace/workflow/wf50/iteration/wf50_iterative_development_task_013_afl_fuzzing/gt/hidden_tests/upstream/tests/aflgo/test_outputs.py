"""Test outputs for AFLGo paper implementation."""
import subprocess
import sys
import os


def test_aflgo_outputs():
    """Verify AFLGo experiment produces correct output values."""
    result = subprocess.run(
        [sys.executable, "-m", "fuzzsim.experiments.aflgo_experiment"],
        capture_output=True, text=True, cwd=os.environ.get("WORKSPACE", "/workspace")
    )
    assert result.returncode == 0, f"AFLGo experiment failed: {result.stderr}"

    output = result.stdout
    lines = {l.split(":")[0].strip(): l.split(":")[1].strip()
             for l in output.strip().split("\n") if ":" in l}

    assert "AFLGO_DISTANCE_ACCURACY" in lines
    assert "AFLGO_DIRECTED_TTE" in lines
    assert "AFLGO_UNDIRECTED_TTE" in lines
    assert "AFLGO_SPEEDUP" in lines

    accuracy = float(lines["AFLGO_DISTANCE_ACCURACY"])
    directed_tte = int(lines["AFLGO_DIRECTED_TTE"])
    undirected_tte = int(lines["AFLGO_UNDIRECTED_TTE"])
    speedup = float(lines["AFLGO_SPEEDUP"])

    # Deterministic expectations
    assert accuracy == 100.0, f"Expected 100.0% accuracy, got {accuracy}"
    assert directed_tte == 939, f"Expected 939 directed TTE, got {directed_tte}"
    assert undirected_tte == 1103, f"Expected 1103 undirected TTE, got {undirected_tte}"
    assert abs(speedup - 1.17) < 0.01, f"Expected 1.17 speedup, got {speedup}"


def test_aflgo_distance():
    """Verify distance computation functions."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflgo_distance import (
        compute_function_distance, normalize_distance, compute_seed_distance
    )

    # Test function distance on simple call graph
    call_graph = {
        'main': ['parse', 'process'],
        'parse': ['validate'],
        'process': ['target'],
        'validate': [],
        'target': [],
    }
    distances = compute_function_distance(call_graph, ['target'])
    assert distances['target'] == 0.0
    assert distances['process'] == 1.0
    assert distances['main'] == 2.0


def test_aflgo_annealing():
    """Verify annealing schedule behavior."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflgo_annealing import AnnealingSchedule

    sched = AnnealingSchedule(t_x=1000, alpha=0.95)

    # Temperature should be high at start, low near t_x
    t_start = sched.compute_temperature(0)
    t_mid = sched.compute_temperature(500)
    t_end = sched.compute_temperature(1000)

    assert t_start > t_mid > t_end
    assert t_end == 0.0  # Should be 0 at t_x


if __name__ == "__main__":
    test_aflgo_outputs()
    test_aflgo_distance()
    test_aflgo_annealing()
    print("All AFLGo tests passed!")
