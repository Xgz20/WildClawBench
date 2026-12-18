import copy
import contextlib
import io
import json
import threading
from pathlib import Path
import unittest
from unittest.mock import patch
import zipfile

from src.e2e.common import E2EError, atomic_json, digest, file_sha256
from src.e2e.custom_models import REASONING_TEMPLATE, WORKBUDDY_REPAIR_BINDING
from src.e2e.backend import WorkBuddySandboxDriver
from src.e2e.engine import run_batch
from src.e2e.packages import export_package
from src.e2e.protocol import execution_histories, execution_history, snapshot
from src.e2e.store import BatchStore
from tests.e2e import test_scheduler


class CaseRerunTests(unittest.TestCase):
    def test_rerun_can_exceed_frozen_first_run_concurrency(self):
        from src import dispatch_control
        from src.e2e import rerun_intents
        from src.e2e.preparation import _revision

        keys = ["unit/run-0001/t0", "unit/run-0002/t0"]
        revision = _revision(Path(__file__).resolve().parents[2])
        for scheduled in (False, True):
            with self.subTest(scheduled=scheduled):
                attempts = {}
                for key in keys:
                    result = self.store.update(key, "FAILED", resource_held=False)
                    attempts[key] = result["attempt_id"]
                request = {"execution_keys": keys, "expected_attempts": attempts, "request_id": f"parallel-{scheduled}",
                           "executor_revision": revision, "run_options": {"concurrency": 2}}
                barrier = threading.Barrier(2, timeout=6)

                class ParallelDriver(test_scheduler.FakeDriver):
                    def execute(self):
                        barrier.wait()
                        return super().execute()

                def factory(**kwargs):
                    return ParallelDriver(provider=self.fixture.provider, **kwargs)

                if scheduled:
                    rerun_intents.register(self.store, self.manifest, {**request, "only_unsuccessful": True},
                                           dispatch_control.read(self.root), self.fixture.config)
                run_batch(self.root, self.fixture.config, driver_factory=factory,
                          rerun_selection=None if scheduled else request)
                self.assertTrue(all(self.store.get(key)["phase"] == "COMPLETED" for key in keys))

    def test_public_cli_rerun_without_repo_root_can_cancel_before_dispatch(self):
        from src.e2e import cli
        workspace = self.root.parent / 'cli-workspace'
        (workspace / 'batches').mkdir(parents=True)
        moved = workspace / 'batches' / self.root.name
        self.root.rename(moved)
        self.root = moved
        self.store = BatchStore(moved)
        calls = len(self.fixture.provider.calls)
        output = io.StringIO()
        with patch('src.e2e.agentcube.AgentCubeConfig.load', return_value=self.fixture.config), contextlib.redirect_stdout(output):
            cli.main(['--api-version', '1', 'rerun-case', '--workspace-root', str(workspace),
                      '--batch-id', moved.name, '--unit-id', 'unit', '--task-id', 't0', '--run-index', '1',
                      '--request-id', 'public-cli-cancelled', '--cancel-before-dispatch'])
        envelope = json.loads(output.getvalue().strip().split('\n')[-1])
        self.assertEqual(envelope['type'], 'result')
        current = self.store.get('unit/run-0001/t0')
        self.assertEqual((current['phase'], current['execution_version']), ('CANCELLED', 2))
        self.assertEqual(len(self.fixture.provider.calls), calls)

    def test_scheduled_public_command_drains_only_one_paused_round(self):
        from src import dispatch_control
        from src.e2e import cli

        workspace = self.root.parent / 'intent-workspace'
        (workspace / 'batches').mkdir(parents=True)
        moved = workspace / 'batches' / self.root.name
        self.root.rename(moved)
        store = BatchStore(moved)
        key = 'unit/run-0002/t0'
        chosen = store.update(key, 'FAILED', resource_held=False)
        other_key = 'other/run-0001/t1'
        other = store.update(other_key, 'PENDING', resource_held=False)
        dispatch_control.request(moved, 'pause')
        expected = workspace / 'expected.json'
        atomic_json(expected, {key: chosen['attempt_id']})
        args = ['--workspace-root', str(workspace), '--batch-id', moved.name, '--request-id', 'public-plan']
        confirmed = workspace / 'confirmed-completed.json'
        command = ['--api-version', '1', 'rerun-selected', *args, '--execution-key', key,
                   '--expected-attempts', str(expected), '--confirmed-completed', str(confirmed),
                   '--schedule', '--start-selected-only', '--rerun-concurrency', '1', '--rerun-timeout', '120']
        with patch('src.e2e.agentcube.AgentCubeConfig.load', return_value=self.fixture.config):
            atomic_json(confirmed, {"execution_keys": []})
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main(command), 2)
            self.assertEqual(json.loads(output.getvalue())['data']['message'], 'RERUN_CONFIRMED_COMPLETED_INVALID')
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main(['--api-version', '1', 'rerun-registration-status', *args]), 0)
            self.assertIs(json.loads(output.getvalue())['data']['registered'], False)
            atomic_json(confirmed, [])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(command), 0)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main(['--api-version', '1', 'rerun-registration-status', *args]), 0)
            self.assertIs(json.loads(output.getvalue())['data']['registered'], True)
        self.assertEqual(store.get(key)['attempt_id'], chosen['attempt_id'])
        calls = len(self.fixture.provider.calls)
        run_batch(moved, self.fixture.config, driver_factory=self.fixture.factory, drain_request='public-plan')
        final = store.get(key)
        self.assertEqual((final['phase'], final['execution_version'], final['run_options']['timeout_seconds']),
                         ('COMPLETED', 2, 120))
        self.assertEqual(len(self.fixture.provider.calls), calls + 1)
        self.assertEqual(store.get(other_key), other)
        self.assertEqual(dispatch_control.read(moved)['desired'], 'paused')

    def setUp(self):
        self.fixture = test_scheduler.SchedulerTests()
        self.fixture.setUp()
        self.root = Path(self.fixture.temp.name) / "versioned"
        self.root.mkdir()
        self.manifest = copy.deepcopy(self.fixture.manifest)
        self.manifest["plan"].update(batch_id="versioned", execution_concurrency=1)
        self.manifest["tasks"] = self.manifest["tasks"][:2]
        first = self.manifest["units"][0]
        first.update(task_ids=["t0", "t1"], max_concurrency=1)
        second = dict(first, unit_id="other")
        self.manifest["units"].append(second)
        atomic_json(self.root / "batch.json", self.manifest)
        items = []
        for unit in ("unit", "other"):
            for task in ("t0", "t1"):
                for run in (1, 2, 3):
                    attempt = f"exec-{unit}-{task}-{run}"
                    items.append({"key": f"{unit}/run-{run:04d}/{task}", "unit_id": unit, "task_id": task,
                                  "run_index": run, "attempt_id": attempt,
                                  "execution_root": f"units/{unit}/runs/run-{run:04d}/tasks/{task}/executions/{attempt}"})
        self.store = BatchStore(self.root)
        self.store.initialize(self.manifest, items)
        self.execute()

    def tearDown(self):
        self.fixture.tearDown()

    def execute(self, rerun=None):
        return run_batch(self.root, self.fixture.config, driver_factory=self.fixture.factory, rerun_case=rerun)

    def test_one_round_keeps_other_cases_units_and_old_bytes(self):
        before = {row["key"]: row for row in self.store.rows()}
        key = "unit/run-0002/t0"
        old = before[key]
        seal = self.root / old["execution_root"] / "backups/execution-original.zip"
        checksum = file_sha256(seal)
        calls = len(self.fixture.provider.calls)
        request = {"unit_id": "unit", "task_id": "t0", "run_indices": [2], "request_id": "one-round",
                   "expected_attempts": {key: old["attempt_id"]}, "executor_revision": "fixed-reader"}
        self.execute(request)
        after = {row["key"]: row for row in self.store.rows()}
        self.assertEqual(len(self.fixture.provider.calls), calls + 1)
        self.assertEqual(len(after), 12)
        for other in before:
            if other != key:
                self.assertEqual(before[other], after[other])
        self.assertNotEqual(old["attempt_id"], after[key]["attempt_id"])
        self.assertEqual(after[key]["execution_version"], 2)
        self.assertEqual(file_sha256(seal), checksum)
        versions = execution_history(self.root, key)["versions"]
        self.assertEqual([row["execution_version"] for row in versions], [2, 1])
        self.assertEqual([row["is_final"] for row in versions], [True, False])
        self.execute(request)
        self.assertEqual(len(self.fixture.provider.calls), calls + 1)
        with self.assertRaisesRegex(E2EError, "VERSION_CONFLICT"):
            self.execute({**request, "request_id": "stale-new-request"})

    def test_whole_case_rerun_is_three_rounds_not_a_new_batch(self):
        before = {row["key"]: row["attempt_id"] for row in self.store.rows()}
        calls = len(self.fixture.provider.calls)
        self.execute({"unit_id": "unit", "task_id": "t1", "request_id": "whole-case"})
        self.assertEqual(len(self.fixture.provider.calls), calls + 3)
        changed = [row for row in self.store.rows() if before[row["key"]] != row["attempt_id"]]
        self.assertEqual({row["run_index"] for row in changed}, {1, 2, 3})
        self.assertEqual({row["task_id"] for row in changed}, {"t1"})
        self.assertEqual({row["unit_id"] for row in changed}, {"unit"})
        self.assertEqual(snapshot(self.root)["total"], 12)

    def test_batch_version_read_matches_single_reads_and_validates_keys(self):
        from src.e2e import cli
        self.execute({"unit_id": "unit", "task_id": "t1", "request_id": "history-batch"})
        keys = ["unit/run-0002/t1", "other/run-0003/t0"]
        expected = {key: execution_history(self.root, key)["versions"] for key in keys}
        self.assertEqual(execution_histories(self.root, keys), {"histories": expected})
        for requested in [keys[:1], keys]:
            output = io.StringIO()
            with patch.object(cli, "_batch_root", return_value=self.root), contextlib.redirect_stdout(output):
                cli.main(["--api-version", "1", "execution-history", "--workspace-root", str(self.root),
                          "--batch-id", self.root.name, *(arg for k in requested for arg in ("--execution-key", k))])
            data = json.loads(output.getvalue().splitlines()[-1])["data"]
            if len(requested) == 1:
                self.assertEqual(data, {"execution_key": keys[0], "versions": expected[keys[0]]})
            else:
                self.assertEqual(data, {"histories": expected})
        with self.assertRaisesRegex(E2EError, "EXECUTION_KEYS_INVALID"):
            execution_histories(self.root, keys * 2)
        with self.assertRaisesRegex(E2EError, "EXECUTION_KEY_UNKNOWN"):
            execution_histories(self.root, [keys[0], "unknown"])

    def test_selected_cases_and_rounds_are_atomic_versioned_and_idempotent(self):
        before = {row['key']: row for row in self.store.rows()}
        keys = ['unit/run-0002/t0', 'unit/run-0001/t1', 'other/run-0003/t1']
        request = {'execution_keys': keys, 'request_id': 'multi-case',
                   'expected_attempts': {key: before[key]['attempt_id'] for key in keys}}
        calls = len(self.fixture.provider.calls)
        run_batch(self.root, self.fixture.config, driver_factory=self.fixture.factory, rerun_selection=request)
        after = {row['key']: row for row in self.store.rows()}
        self.assertEqual(len(self.fixture.provider.calls), calls + 3)
        for key in before:
            if key in keys:
                self.assertEqual(after[key]['execution_version'], 2)
                self.assertEqual(len(self.store.versions(key)), 2)
            else:
                self.assertEqual(before[key], after[key])
        run_batch(self.root, self.fixture.config, driver_factory=self.fixture.factory,
                  rerun_selection={**request, 'execution_keys': list(reversed(keys))})
        self.assertEqual(len(self.fixture.provider.calls), calls + 3)

    def test_workbuddy_repair_template_is_bound_only_to_selected_abnormal_attempt(self):
        key = "unit/run-0002/t0"
        success = "unit/run-0001/t0"
        original_success = self.store.get(success)
        manifest = self.manifest
        manifest["units"][0].update(harness="workbuddy", backend="agentcube", template=REASONING_TEMPLATE)
        atomic_json(self.root / "batch.json", manifest)
        with self.store.transaction() as db:
            db.update("metadata", "value=?", "`key`='plan_sha256'", (digest(manifest),))
        failed = self.store.update(key, "FAILED", resource_held=False)
        with self.assertRaisesRegex(E2EError, "WORKBUDDY_REPAIR_REQUIRES_EXPLICIT_FAILED_ATTEMPTS"):
            self.store.rerun_selected(
                [key, success], "mixed", workbuddy_repair_template=True,
                expected_attempts={key: failed["attempt_id"], success: original_success["attempt_id"]},
            )
        self.assertEqual(self.store.get(key), failed)
        request = dict(expected_attempts={key: failed["attempt_id"]}, workbuddy_repair_template=True)
        receipt = self.store.rerun_selected([key], "only-failed", **request)
        self.assertEqual(self.store.rerun_selected([key], "only-failed", **request)["attempts"], receipt["attempts"])
        repaired = self.store.get(key)
        self.assertEqual(repaired["sandbox_template_override"], WORKBUDDY_REPAIR_BINDING)
        self.assertEqual(self.store.get(success), original_success)
        self.assertEqual(self.store.versions(key)[0]["attempt_id"], failed["attempt_id"])
        self.assertEqual(json.loads((self.root / "batch.json").read_text())["units"][0]["template"], REASONING_TEMPLATE)
        driver = WorkBuddySandboxDriver(
            batch_root=self.root, store=self.store, item=repaired, task=manifest["tasks"][0],
            unit=manifest["units"][0], config=self.fixture.config, stop_event=None,
            client_factory=lambda config: None,
        )
        self.assertEqual(driver.config.template, WORKBUDDY_REPAIR_BINDING["template"])
        self.assertEqual(driver.config.namespace, WORKBUDDY_REPAIR_BINDING["namespace"])

    def test_selected_abnormal_round_keeps_the_published_template_across_retries(self):
        key = "unit/run-0002/t0"
        before = self.store.get("unit/run-0001/t0")
        failed = self.store.update(key, "FAILED", resource_held=False)
        unit = self.manifest["units"][0]
        target = {"id": 7, "template": "registered-release", "namespace": "agentcube-windows",
                  "profile_id": "fixture-profile", "waa_revision": "a" * 40, "image_digest": "sha256:" + "b" * 64,
                  "policy_version": 4, "harness": unit["harness"]}
        attempts = {key: failed["attempt_id"]}
        self.store.rerun_selected([key], "published-template", expected_attempts=attempts, template_overrides={"unit": target})
        rerun = self.store.get(key)
        self.assertEqual(rerun["sandbox_template_override"], target)
        self.assertEqual(self.store.get("unit/run-0001/t0"), before)
        self.store.update(key, "FAILED", resource_held=False)
        self.store.rerun_selected([key], "retry-current-template", expected_attempts={key: rerun["attempt_id"]})
        self.assertEqual(self.store.get(key)["sandbox_template_override"], target)

    def test_selected_rerun_rejects_invalid_or_stale_selection_without_partial_reset(self):
        before = self.store.rows()
        keys = ['unit/run-0001/t0', 'other/run-0002/t1']
        for selected, expected in [([], {}), ([keys[0], keys[0]], {}), ([*keys, 'unknown'], {}),
                                   (keys, {keys[1]: 'stale-attempt'})]:
            with self.assertRaises(E2EError):
                self.store.rerun_selected(selected, 'invalid-selection', expected_attempts=expected)
            self.assertEqual(self.store.rows(), before)
        self.assertTrue(all(len(self.store.versions(key)) == 1 for key in keys))

    def test_selected_cases_share_the_existing_three_slot_scheduler(self):
        fixture = self.fixture
        run_batch(fixture.root, fixture.config, driver_factory=fixture.factory)
        store = BatchStore(fixture.root)
        before = {row['key']: row['attempt_id'] for row in store.rows()}
        keys = list(before)[:6]
        fixture.provider.max_active = 0
        calls = len(fixture.provider.calls)
        run_batch(fixture.root, fixture.config, driver_factory=fixture.factory,
                  rerun_selection={'execution_keys': keys, 'request_id': 'three-slots',
                                   'expected_attempts': {key: before[key] for key in keys}})
        self.assertEqual(fixture.provider.max_active, 3)
        self.assertEqual(len(fixture.provider.calls), calls + 6)
        self.assertEqual({row['key'] for row in store.rows() if row['attempt_id'] != before[row['key']]}, set(keys))

    def test_public_selected_rerun_can_cancel_all_selected_rounds_before_dispatch(self):
        from src.e2e import cli
        workspace = self.root.parent / 'selected-cli-workspace'
        (workspace / 'batches').mkdir(parents=True)
        moved = workspace / 'batches' / self.root.name
        self.root.rename(moved);self.root = moved;self.store = BatchStore(moved)
        keys = ['unit/run-0001/t0', 'other/run-0003/t1']
        calls = len(self.fixture.provider.calls)
        output = io.StringIO()
        with patch('src.e2e.agentcube.AgentCubeConfig.load', return_value=self.fixture.config), contextlib.redirect_stdout(output):
            cli.main(['--api-version', '1', 'rerun-selected', '--workspace-root', str(workspace),
                      '--batch-id', moved.name, '--execution-key', keys[0], '--execution-key', keys[1],
                      '--request-id', 'selected-cancelled', '--cancel-before-dispatch'])
        envelope = json.loads(output.getvalue().strip().split('\n')[-1])
        self.assertEqual(envelope['type'], 'result')
        self.assertEqual(len(self.fixture.provider.calls), calls)
        for row in self.store.rows():
            self.assertEqual(row.get('execution_version', 1), 2 if row['key'] in keys else 1)
            if row['key'] in keys:self.assertEqual(row['phase'], 'CANCELLED')

    def test_failed_latest_never_falls_back_and_exports_history_only_when_selected(self):
        key = "unit/run-0001/t0"
        self.store.rerun_case("unit", "t0", "latest-failed", run_indices=[1])
        self.store.update(key, "FAILED", resource_held=False, error={"code": "fixture_framework_error"})
        current = next(row for row in snapshot(self.root)["executions"] if row["execution_key"] == key)
        self.assertEqual((current["stage"], current["execution_version"]), ("FAILED", 2))
        final = self.root / "final.zip"
        all_versions = self.root / "all.zip"
        export_package(self.root, final, keys=[key], include_unsealed=True)
        export_package(self.root, all_versions, keys=[key], include_unsealed=True, include_history=True)
        with zipfile.ZipFile(final) as archive:
            index = json.loads(archive.read("package-index.json"))
            self.assertEqual(index["version_policy"], "final-only")
            self.assertEqual(index["exported"], [])
            self.assertEqual(index["unavailable_executions"][0]["execution"]["attempt_id"], current["attempt_id"])
            self.assertEqual(index["unavailable_executions"][0]["reason"], 'EXECUTION_NOT_SEALED')
        with zipfile.ZipFile(all_versions) as archive:
            index = json.loads(archive.read("package-index.json"))
            self.assertEqual(index["version_policy"], "all")
            self.assertEqual(len(index["exported"]), 1)
            self.assertFalse(index["exported"][0]["execution"]["is_final"])
            self.assertIn(key, index["not_exported"])

    def test_unknown_round_or_active_resource_does_not_create_a_version(self):
        with self.assertRaisesRegex(E2EError, "ROUND_UNKNOWN"):
            self.store.rerun_case("unit", "t0", "unknown", run_indices=[4])
        key = "unit/run-0001/t0"
        self.store.update(key, "COMPLETED", resource_held=True)
        with self.assertRaisesRegex(E2EError, "REQUIRES_RELEASED"):
            self.store.rerun_case("unit", "t0", "held")
        self.assertEqual(len(self.store.versions(key)), 1)

    def test_queued_cancellation_retains_cancelled_new_version_without_dispatch(self):
        calls = len(self.fixture.provider.calls)
        key = "unit/run-0001/t0"
        old = self.store.get(key)
        run_batch(self.root, self.fixture.config, driver_factory=self.fixture.factory,
                  rerun_case={"unit_id": "unit", "task_id": "t0", "run_indices": [1], "request_id": "cancelled"},
                  cancel_before_dispatch=True)
        self.assertEqual(len(self.fixture.provider.calls), calls)
        current = self.store.get(key)
        self.assertEqual((current["phase"], current["execution_version"]), ("CANCELLED", 2))
        self.assertNotEqual(current["attempt_id"], old["attempt_id"])
