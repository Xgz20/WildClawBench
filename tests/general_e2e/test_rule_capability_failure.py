import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


class RuleCapabilityFailureTests(unittest.TestCase):
    def test_worker_serializes_capability_failure_without_a_zero_score(self):
        script=Path(__file__).resolve().parents[2]/'tools/report/skills/general-e2e/score-general-e2e/scripts/rule_worker.py'
        spec=importlib.util.spec_from_file_location('_capability_worker_test',script)
        worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);request=root/'request.json';result=root/'result.json'
            request.write_text(json.dumps({'schema_version':worker.REQUEST_SCHEMA,
                'workspace_path':str(root),'transcript':[],
                'automated_checks':'def grade(**kwargs):\n    raise RuntimeError("RULE_EVALUATOR_UNSUPPORTED: pure string method")'}))
            self.assertNotEqual(worker.execute(request,result),0)
            value=json.loads(result.read_text())
            self.assertIsNone(value['result']);self.assertFalse(value['ok'])
            self.assertEqual(value['error']['code'],'RULE_EVALUATOR_UNSUPPORTED')
            self.assertNotIn('overall_score',value)


if __name__=='__main__':unittest.main()
