import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from src.e2e import rerun_intents
from src.e2e.agentcube import AgentCubeConfig
from src.e2e.common import E2EError
from src.e2e.store import BatchStore


class RoundIntentTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = BatchStore(Path(self.temp.name))
        self.keys = [
            "u/run-0001/" + key
            for key in ("failed", "pending", "running", "held", "valid")
        ]
        self.manifest = {"units": [{"unit_id": "u", "harness": "astronstudio", "max_concurrency": 4}], "plan": {}}
        self.store.initialize(
            self.manifest,
            [
                {
                    "key": key,
                    "attempt_id": str(i),
                    "task_id": key.split("/")[-1],
                    "execution_root": "units/u/tasks/" + str(i) + "/executions/old",
                    "unit_id": "u",
                    "run_index": 1,
                }
                for i, key in enumerate(self.keys)
            ],
        )
        for key, phase in zip(
            self.keys, ["FAILED", "PENDING", "RUNNING", "NEEDS_ATTENTION", "COMPLETED"]
        ):
            self.store.update(
                key, phase, resource_held=phase in ("RUNNING", "NEEDS_ATTENTION")
            )
        self.paused = {"desired": "paused", "generation": 3}
        self.body = {
            "request_id": "selection",
            "execution_keys": self.keys[:4],
            "expected_attempts": dict(zip(self.keys[:4], map(str, range(4)))),
            "run_options": {"concurrency": 2, "timeout_seconds": 120},
            "only_unsuccessful": True,
            "start_selected_only": True,
            "executor_revision": "test",
        }

    def test_paused_grant_and_versions_survive_new_store_instance(self):
        valid = self.store.get(self.keys[-1])
        rerun_intents.register(
            self.store, self.manifest, self.body, self.paused, AgentCubeConfig()
        )
        rerun_intents.register(
            self.store, self.manifest, self.body, self.paused, AgentCubeConfig()
        )
        rerun_intents.apply_waiting(self.store, "test", {self.keys[2]}, self.paused)
        restarted = BatchStore(self.store.root)
        failed, pending, running, held, success = [
            restarted.get(key) for key in self.keys
        ]
        self.assertEqual(success, valid)
        self.assertEqual(failed["execution_version"], 2)
        self.assertEqual(pending["attempt_id"], "1")
        self.assertEqual(pending["run_options"]["timeout_seconds"], 120)
        self.assertTrue(rerun_intents.allowed_while_paused(failed, self.paused))
        self.assertFalse(
            rerun_intents.allowed_while_paused(
                failed, {"desired": "paused", "generation": 5}
            )
        )
        self.assertEqual(held["attempt_id"], "3")
        restarted.update(self.keys[2], "COMPLETED", resource_held=False)
        restarted.update(self.keys[3], "NEEDS_ATTENTION", resource_held=False)
        rerun_intents.apply_waiting(restarted, "test", set(), self.paused)
        self.assertEqual(
            rerun_intents.status(restarted, "selection")[self.keys[2]]["state"],
            "skipped",
        )
        self.assertEqual(restarted.get(self.keys[3])["execution_version"], 2)
        self.assertEqual(
            restarted.get(self.keys[0])["attempt_id"], failed["attempt_id"]
        )

    def test_healed_between_preview_and_registration_is_not_reissued(self):
        key = self.keys[2]
        body = {**self.body, "execution_keys": [key], "expected_attempts": {key: "2"}, "confirmed_completed": []}
        self.store.update(key, "COMPLETED", resource_held=False)
        rerun_intents.register(self.store, self.manifest, body, self.paused, AgentCubeConfig())
        rerun_intents.apply_waiting(self.store, "test", set(), self.paused)
        self.assertEqual(rerun_intents.status(self.store, "selection")[key]["state"], "skipped")
        self.assertEqual(self.store.get(key)["attempt_id"], "2")

    def test_pause_waits_for_continue_and_batch_cancel_discards_pending_requests(self):
        body = {**self.body, "start_selected_only": False}
        rerun_intents.register(
            self.store, self.manifest, body, self.paused, AgentCubeConfig()
        )
        rerun_intents.apply_waiting(self.store, "test", set(), self.paused)
        self.assertEqual(self.store.get(self.keys[0])["attempt_id"], "0")
        rerun_intents.apply_waiting(
            self.store, "test", set(), {"desired": "cancelled", "generation": 4}
        )
        self.assertTrue(
            all(
                x["state"] == "skipped"
                for x in rerun_intents.status(self.store, "selection").values()
            )
        )
        with self.assertRaisesRegex(E2EError, "CONFLICT"):
            rerun_intents.register(
                self.store, self.manifest, self.body, self.paused, AgentCubeConfig()
            )
