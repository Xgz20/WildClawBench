"""Test outputs for AFLFast paper implementation."""
import subprocess
import sys
import os


def test_aflfast_outputs():
    """Verify AFLFast experiment produces correct output values."""
    result = subprocess.run(
        [sys.executable, "-m", "fuzzsim.experiments.aflfast_experiment"],
        capture_output=True, text=True, cwd=os.environ.get("WORKSPACE", "/workspace")
    )
    assert result.returncode == 0, f"AFLFast experiment failed: {result.stderr}"

    output = result.stdout
    lines = {l.split(":")[0].strip(): l.split(":")[1].strip()
             for l in output.strip().split("\n") if ":" in l}

    assert "AFLFAST_PATHS_FAST" in lines
    assert "AFLFAST_PATHS_COE" in lines
    assert "AFLFAST_SPEEDUP" in lines
    assert "AFLFAST_MEAN_ENERGY" in lines

    paths_fast = int(lines["AFLFAST_PATHS_FAST"])
    paths_coe = int(lines["AFLFAST_PATHS_COE"])
    speedup = float(lines["AFLFAST_SPEEDUP"])
    mean_energy = float(lines["AFLFAST_MEAN_ENERGY"])

    # Deterministic expectations
    assert paths_fast == 10, f"Expected 10 FAST paths, got {paths_fast}"
    assert paths_coe == 10, f"Expected 10 COE paths, got {paths_coe}"
    assert abs(speedup - 1.00) < 0.01, f"Expected 1.00 speedup, got {speedup}"
    assert abs(mean_energy - 198.5) < 1.0, f"Expected ~198.5 mean energy, got {mean_energy}"


def test_aflfast_schedules():
    """Verify all power schedules exist and are callable."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflfast_schedules import (
        ExploitSchedule, ExploreSchedule, COESchedule,
        FASTSchedule, LinearSchedule, QuadSchedule, get_schedule
    )

    for name in ['exploit', 'explore', 'coe', 'fast', 'linear', 'quad']:
        sched = get_schedule(name)
        assert hasattr(sched, 'assign_energy')
        assert hasattr(sched, 'name')


def test_aflfast_search():
    """Verify prioritization functions exist."""
    sys.path.insert(0, os.environ.get("WORKSPACE", "/workspace"))
    from fuzzsim.aflfast_search import (
        prioritize_small_s, prioritize_small_f, prioritize_by_schedule
    )
    from fuzzsim.seed import TestCase

    queue = [
        TestCase(data=b'\x00', times_chosen=5, fuzz_count=3),
        TestCase(data=b'\x01', times_chosen=1, fuzz_count=10),
        TestCase(data=b'\x02', times_chosen=3, fuzz_count=1),
    ]

    result_s = prioritize_small_s(queue)
    assert result_s[0].times_chosen == 1  # smallest s first

    result_f = prioritize_small_f(queue)
    assert result_f[0].fuzz_count == 1  # smallest f first


if __name__ == "__main__":
    test_aflfast_outputs()
    test_aflfast_schedules()
    test_aflfast_search()
    print("All AFLFast tests passed!")
