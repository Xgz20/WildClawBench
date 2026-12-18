import importlib
import os
import sys

WORK_DIR = os.environ.get('WORK_DIR', '/workspace')
sys.path.insert(0, WORK_DIR)


def test_sdn_components_import():
    controller = importlib.import_module('netsim.sdn.controller')
    apps = importlib.import_module('netsim.sdn.sdn_apps')

    assert hasattr(controller, 'SDNController')
    assert hasattr(controller, 'FlowTable')
    assert hasattr(apps, 'ReactiveController')
