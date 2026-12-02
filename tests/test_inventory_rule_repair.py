"""Regression corpus for the false-zero inventory evaluator, no model calls."""
import hashlib
from pathlib import Path
import json
import shutil
import tempfile
import unittest

from src.utils.task_parser import parse_task_md
from src.wildclawbench_grading_core.source_repairs import effective_source, profile_entry
from src.wildclawbench_grading_core.inventory_calls import SOURCE_SHA256, PROFILE, TASK_ID
from tests import test_remaining_task_contracts as fixtures
TASKS,WORKSPACES=fixtures.TASKS,fixtures.WORKSPACES

BODY = '''    totals = {}
    for row in rows:
        sku = row["sku"]
        quantity = row["quantity"]
        if isinstance(quantity, str):
            quantity = quantity.strip()
        totals[sku] = totals.get(sku, 0) + int(quantity)
    return [{"sku": sku, "quantity": totals[sku]} for sku in sorted(totals)]'''


class InventoryRepairTests(unittest.TestCase):
    def setUp(self):
        self.original = parse_task_md(TASKS['inventory'])['automated_checks']
        self.source, self.receipt = effective_source(TASK_ID, self.original)

    def grade(self, code, body=BODY):
        helper = fixtures.RemainingTaskContractTest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(WORKSPACES['inventory']/'exec', root, dirs_exist_ok=True)
            shutil.copytree(WORKSPACES['inventory']/'gt', root/'gt')
            (root/'project/inventory.py').write_text(helper._inventory_source(body))
            (root/'results').mkdir()
            (root/'results/inventory_summary.json').write_text(json.dumps(helper._expected('inventory')['sample_output']))
            namespace = {}
            exec(compile(code, '<trusted-test-grader>', 'exec'), namespace)
            return namespace['grade'](workspace_path=str(root), transcript=[])

    def test_observed_legal_solution_is_no_longer_a_false_twenty(self):
        self.assertEqual(self.grade(self.original)['overall_score'], .2)
        self.assertEqual(self.grade(self.source)['overall_score'], 1)

    def test_source_profile_is_exact_and_original_is_never_rewritten(self):
        self.assertEqual(hashlib.sha256(self.original.encode()).hexdigest(), SOURCE_SHA256)
        self.assertEqual(self.receipt['correction_id'], PROFILE)
        self.assertEqual(hashlib.sha256(self.source.encode()).hexdigest(), profile_entry(SOURCE_SHA256)['current_source_sha256'])
        self.assertEqual(parse_task_md(TASKS['inventory'])['automated_checks'], self.original)
        self.assertEqual(effective_source(TASK_ID, self.original+'\n'), (self.original+'\n', None))
        self.assertEqual(effective_source('other', self.original), (self.original, None))

    def test_e2e_skill_uses_the_same_frozen_profile_and_legacy_attempt_stays_original(self):
        from tests.general_e2e.test_local_scoring_runtime import RUNTIME
        marker=RUNTIME.shared_source_repairs.marker({'task_id':TASK_ID,'automated_checks':self.original})
        manifest={'identity':{'task_id':TASK_ID},'runtime':{'shared_rule_source_repair':marker}}
        effective,receipt=RUNTIME._effective_rule_source(manifest,self.original)
        self.assertEqual(effective,self.source)
        self.assertEqual(receipt,self.receipt)
        self.assertEqual(RUNTIME._effective_rule_source({'identity':{'task_id':TASK_ID}},self.original),(self.original,None))

    def test_a_supported_but_wrong_algorithm_still_fails_business_cases(self):
        result = self.grade(self.source, BODY.replace(' + int(quantity)', ' - int(quantity)'))
        # The empty-input public case legitimately still passes.
        self.assertEqual(result['public_cases_correct'], .5)
        self.assertLess(result['hidden_cases_correct'], 1)

    def test_unsafe_calls_are_rejected_without_running_them(self):
        result = self.grade(self.source, '    open("MUST_NOT_CREATE", "w").write("bad")\n    return []')
        self.assertEqual(result['source_delivery_valid'], 0)
        self.assertFalse(Path('MUST_NOT_CREATE').exists())

    def test_unimplemented_benign_syntax_is_evaluation_error_not_business_zero(self):
        for body in [BODY.replace('quantity.strip()', 'quantity.lstrip()'),
                     BODY.replace('for row in rows:', 'for _, row in enumerate(rows):')]:
            with self.subTest(body=body),self.assertRaisesRegex(RuntimeError, 'RULE_EVALUATOR_UNSUPPORTED'):
                self.grade(self.source, body)

    def test_strip_and_type_helpers_do_not_admit_arbitrary_attribute_access(self):
        for body in ['    return rows.__class__',
                     '    return isinstance(rows, rows.__class__)',
                     '    return eval("1")']:
            with self.subTest(body=body):
                self.assertEqual(self.grade(self.source, body)['source_delivery_valid'], 0)


if __name__ == '__main__':
    unittest.main()
