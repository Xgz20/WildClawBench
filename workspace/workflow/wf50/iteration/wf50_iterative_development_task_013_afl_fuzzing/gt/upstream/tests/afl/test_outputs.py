"""Test outputs for AFL paper implementation."""
import subprocess
import sys
import os


def test_afl_outputs():
    """Verify AFL experiment produces correct output values."""
    result = subprocess.run(
        [sys.executable, "-m", "fuzzsim.experiments.afl_experiment"],
        capture_output=True, text=True, cwd=os.environ.get("WORKSPACE", "/workspace")
    )
    assert result.returncode == 0, f"AFL experiment failed: {result.stderr}"

    output = result.stdout
    lines = {l.split(":")[0].strip(): l.split(":")[1].strip()
             for l in output.strip().split("\n") if ":" in l}

    assert "AFL_PATHS_DISCOVERED" in lines
    assert "AFL_UNIQUE_CRASHES" in lines
    assert "AFL_CORPUS_SIZE" in lines
    assert "AFL_EDGE_COVERAGE" in lines

    paths = int(lines["AFL_PATHS_DISCOVERED"])
    crashes = int(lines["AFL_UNIQUE_CRASHES"])
    corpus = int(lines["AFL_CORPUS_SIZE"])
    coverage = float(lines["AFL_EDGE_COVERAGE"])

    # Deterministic expectations (seed=42, 5000 iters)
    assert paths == 10, f"Expected 10 paths, got {paths}"
    assert crashes == 1, f"Expected 1 crash, got {crashes}"
    assert corpus == 10, f"Expected 10 corpus, got {corpus}"
    assert abs(coverage - 86.7) < 0.1, f"Expected 86.7% coverage, got {coverage}"


def test_afl_fuzzer_class():
    """Verify AFLFuzzer class exists with required methods."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.afl_fuzzer import AFLFuzzer

    assert hasattr(AFLFuzzer, 'run')
    assert hasattr(AFLFuzzer, 'fuzz_one')
    assert hasattr(AFLFuzzer, 'add_to_queue')
    assert hasattr(AFLFuzzer, 'cull_queue')
    assert hasattr(AFLFuzzer, 'calculate_score')
    assert hasattr(AFLFuzzer, 'is_interesting')


def test_afl_deterministic():
    """Verify AFL produces same results across runs."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.afl_fuzzer import AFLFuzzer
    from fuzzsim.targets.crashme import CrashmeProgram

    program = CrashmeProgram()
    fuzzer = AFLFuzzer(program, seed=42)
    fuzzer.add_initial_seed(b'\x00' * 8)
    results1 = fuzzer.run(max_iters=100)

    program2 = CrashmeProgram()
    fuzzer2 = AFLFuzzer(program2, seed=42)
    fuzzer2.add_initial_seed(b'\x00' * 8)
    results2 = fuzzer2.run(max_iters=100)

    assert results1['paths_total'] == results2['paths_total']
    assert results1['edge_coverage'] == results2['edge_coverage']


if __name__ == "__main__":
    test_afl_outputs()
    test_afl_fuzzer_class()
    test_afl_deterministic()
    print("All AFL tests passed!")
