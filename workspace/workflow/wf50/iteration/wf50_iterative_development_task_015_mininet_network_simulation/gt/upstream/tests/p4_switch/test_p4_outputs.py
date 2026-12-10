import importlib
import os
import sys

WORK_DIR = os.environ.get('WORK_DIR', '/workspace')
sys.path.insert(0, WORK_DIR)


def test_p4_components_import():
    p4 = importlib.import_module('netsim.p4.p4_switch')
    tables = importlib.import_module('netsim.p4.tables')
    parser = importlib.import_module('netsim.p4.parser')

    assert hasattr(p4, 'P4Switch')
    assert hasattr(tables, 'P4MatchActionTable')
    assert hasattr(parser, 'P4Parser')
