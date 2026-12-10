"""Test outputs for AFL++ paper implementation."""
import subprocess
import sys
import os


def test_aflpp_outputs():
    """Verify AFL++ experiment produces correct output values."""
    result = subprocess.run(
        [sys.executable, "-m", "fuzzsim.experiments.aflpp_experiment"],
        capture_output=True, text=True, cwd=os.environ.get("WORKSPACE", "/workspace")
    )
    assert result.returncode == 0, f"AFL++ experiment failed: {result.stderr}"

    output = result.stdout
    lines = {l.split(":")[0].strip(): l.split(":")[1].strip()
             for l in output.strip().split("\n") if ":" in l}

    assert "AFLPP_CUSTOM_MUTATOR_PATHS" in lines
    assert "AFLPP_MOPT_PATHS" in lines
    assert "AFLPP_MOPT_IMPROVEMENT" in lines
    assert "AFLPP_TOTAL_COVERAGE" in lines

    custom_paths = int(lines["AFLPP_CUSTOM_MUTATOR_PATHS"])
    mopt_paths = int(lines["AFLPP_MOPT_PATHS"])
    mopt_improvement = float(lines["AFLPP_MOPT_IMPROVEMENT"])
    total_coverage = float(lines["AFLPP_TOTAL_COVERAGE"])

    # Deterministic expectations
    assert custom_paths == 10, f"Expected 10 custom paths, got {custom_paths}"
    assert mopt_paths == 10, f"Expected 10 MOpt paths, got {mopt_paths}"
    assert abs(mopt_improvement - 0.0) < 0.01, f"Expected 0.0 improvement, got {mopt_improvement}"
    assert abs(total_coverage - 86.7) < 0.1, f"Expected 86.7% coverage, got {total_coverage}"


def test_aflpp_custom_mutator():
    """Verify custom mutator framework."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflpp_custom_mutator import (
        CustomMutator, GrammarMutator, MutatorRegistry
    )

    # Test GrammarMutator
    gm = GrammarMutator(seed=42)
    gm.init()
    result = gm.fuzz(b'\x00' * 8)
    assert len(result) > 0
    assert result != b'\x00' * 8  # should be different

    # Test registry
    registry = MutatorRegistry(seed=42)
    registry.register(gm, weight=1.0)
    selected = registry.select_mutator()
    assert selected is gm


def test_aflpp_mopt():
    """Verify MOpt PSO scheduler."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflpp_mopt import MOptScheduler, NUM_OPERATORS
    import numpy as np

    mopt = MOptScheduler(seed=42)

    # Test operator selection
    op = mopt.select_operator()
    assert 0 <= op < NUM_OPERATORS

    # Test probabilities sum to 1
    probs = mopt.get_probabilities()
    assert abs(probs.sum() - 1.0) < 1e-6

    # Test apply operator
    data = b'\x00' * 8
    mutated = mopt.apply_operator(0, data)
    assert isinstance(mutated, bytes)


if __name__ == "__main__":
    test_aflpp_outputs()
    test_aflpp_custom_mutator()
    test_aflpp_mopt()
    print("All AFL++ tests passed!")
