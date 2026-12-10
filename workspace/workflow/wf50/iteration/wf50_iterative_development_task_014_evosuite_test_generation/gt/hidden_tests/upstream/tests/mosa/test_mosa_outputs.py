import importlib
import os
import sys

WORK_DIR = os.environ.get('WORK_DIR', '/workspace')
sys.path.insert(0, WORK_DIR)


def test_mosa_components_import():
    mosa = importlib.import_module('src.algorithms.mosa')
    pareto = importlib.import_module('src.algorithms.pareto_utils')
    archive = importlib.import_module('src.algorithms.mosa_archive')

    assert hasattr(mosa, 'MOSAFitnessEvaluator')
    assert hasattr(mosa, 'MOSAArchive')
    assert hasattr(pareto, 'pareto_dominates')
    assert hasattr(archive, 'MOSACoverageArchive')


def test_mosa_fitness_and_archive_smoke():
    from src.algorithms.mosa import MOSAFitnessEvaluator, MOSAArchive
    from src.benchmarks import ALL_PROGRAMS
    from src.test_case import TestCase, Statement

    program = ALL_PROGRAMS['Triangle']()
    evaluator = MOSAFitnessEvaluator(program)
    test = TestCase([
        Statement('Triangle', [3.0, 4.0, 5.0]),
        Statement('classify', []),
    ])

    fitness = evaluator.compute(test)
    assert isinstance(fitness, dict)
    assert set(fitness).issubset(set(program.get_all_branch_ids()))
    assert evaluator.get_target_count() == len(program.get_all_branch_ids())

    archive = MOSAArchive(set(program.get_all_branch_ids()))
    target = next(iter(program.get_all_branch_ids()))
    assert archive.update(target, test, 0.0) is True
    stored = archive.get_solution(target)
    assert stored is not None
    assert stored is not test
    assert stored.length() == test.length()
    assert archive.coverage_ratio() > 0.0
