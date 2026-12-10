import importlib
import os
import sys

WORK_DIR = os.environ.get('WORK_DIR', '/workspace')
sys.path.insert(0, WORK_DIR)


def test_whole_suite_archive_components_import():
    whole = importlib.import_module('src.algorithms.whole_suite_archive')
    secondary = importlib.import_module('src.algorithms.secondary_objectives')
    minimization = importlib.import_module('src.algorithms.minimization')

    assert hasattr(whole, 'GoalArchive')
    assert hasattr(secondary, 'SecondaryObjective')
    assert hasattr(minimization, 'GreedySetCover')


def test_archive_updater_prefers_better_fitness_and_secondary_objective():
    from src.algorithms.whole_suite_archive import GoalArchive, ArchiveUpdater, TestLengthObjective
    from src.benchmarks import ALL_PROGRAMS
    from src.test_case import TestCase, Statement

    program = ALL_PROGRAMS['Triangle']()
    archive = GoalArchive(program)
    updater = ArchiveUpdater(archive, [TestLengthObjective()])

    target = next(iter(program.get_all_branch_ids()))
    long_case = TestCase([
        Statement('Triangle', [3.0, 4.0, 5.0]),
        Statement('classify', []),
        Statement('Triangle', [1.0, 2.0, 3.0]),
    ])
    short_case = TestCase([
        Statement('Triangle', [3.0, 4.0, 5.0]),
        Statement('classify', []),
    ])

    assert updater.try_update(target, short_case, 0.5) is True
    assert updater.try_update(target, long_case, 0.5) is False
    assert updater.try_update(target, short_case, 0.0) is True
    stored = archive.get_best(target)
    assert stored is not None
    assert stored.length() == short_case.length()
