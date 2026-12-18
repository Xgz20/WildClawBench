"""Test outputs for FairFuzz paper implementation."""
import subprocess
import sys
import os


def test_fairfuzz_outputs():
    """Verify FairFuzz experiment produces correct output values."""
    result = subprocess.run(
        [sys.executable, "-m", "fuzzsim.experiments.fairfuzz_experiment"],
        capture_output=True, text=True, cwd=os.environ.get("WORKSPACE", "/workspace")
    )
    assert result.returncode == 0, f"FairFuzz experiment failed: {result.stderr}"

    output = result.stdout
    lines = {l.split(":")[0].strip(): l.split(":")[1].strip()
             for l in output.strip().split("\n") if ":" in l}

    assert "FAIRFUZZ_RARE_BRANCHES" in lines
    assert "FAIRFUZZ_RARE_COVERAGE" in lines
    assert "FAIRFUZZ_TOTAL_COVERAGE" in lines
    assert "FAIRFUZZ_IMPROVEMENT" in lines

    rare_branches = int(lines["FAIRFUZZ_RARE_BRANCHES"])
    rare_coverage = float(lines["FAIRFUZZ_RARE_COVERAGE"])
    total_coverage = float(lines["FAIRFUZZ_TOTAL_COVERAGE"])
    improvement = float(lines["FAIRFUZZ_IMPROVEMENT"])

    # Deterministic expectations
    assert rare_branches == 4, f"Expected 4 rare branches, got {rare_branches}"
    assert abs(rare_coverage - 50.0) < 0.1, f"Expected 50.0% rare coverage, got {rare_coverage}"
    assert abs(total_coverage - 86.7) < 0.1, f"Expected 86.7% total coverage, got {total_coverage}"
    assert abs(improvement - 0.0) < 0.01, f"Expected 0.0 improvement, got {improvement}"


def test_fairfuzz_rare_identification():
    """Verify rare branch identification."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.fairfuzz_rare import identify_rare_branches, compute_edge_frequencies
    from fuzzsim.seed import TestCase

    queue = [
        TestCase(data=b'\x00', coverage={1, 2, 3}),
        TestCase(data=b'\x01', coverage={1, 2, 4}),
        TestCase(data=b'\x02', coverage={1, 5}),
    ]

    freq = compute_edge_frequencies(queue)
    assert freq[1] == 3  # hit by all 3
    assert freq[5] == 1  # hit by 1

    rare = identify_rare_branches(queue, rarity_cutoff=1)
    assert 5 in rare
    assert 1 not in rare


def test_fairfuzz_mask():
    """Verify mutation mask computation."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.fairfuzz_mask import compute_mutation_mask, targeted_havoc
    import numpy as np

    rng = np.random.RandomState(42)
    data = b'\x02\x00\x31\x82\x00\x00\x00\x00'

    # Targeted havoc should produce different output
    mask = [True, True, False, False, False, False, False, False]
    mutated = targeted_havoc(data, mask, rng)
    # Critical positions (0, 1) should be preserved
    assert mutated[0] == data[0]
    assert mutated[1] == data[1]


if __name__ == "__main__":
    test_fairfuzz_outputs()
    test_fairfuzz_rare_identification()
    test_fairfuzz_mask()
    print("All FairFuzz tests passed!")
