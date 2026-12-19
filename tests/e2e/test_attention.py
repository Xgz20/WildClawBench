from copy import deepcopy
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from src.e2e.attention import inspect_attention_batch, reconcile_attention
from src.e2e.agentcube import AgentCubeConfig, PlatformError
from src.e2e.common import E2EError
from src.e2e.store import BatchStore
from tests.e2e import test_scheduler as fixtures


@pytest.fixture
def attention():
    fixture=fixtures.SchedulerTests();fixture.setUp()
    store=BatchStore(fixture.root);row=store.rows()[0]
    store.update(row['key'],'NEEDS_ATTENTION',resource_held=True,session_id='original-session',
        runtime=fixture.config.public(),dispatch_armed_at='sent',error={'code':'FileNotFoundError','message':'report.json'},
        preservation_error='FAILED_EXECUTION_COLLECTION_INCOMPLETE')
    path=fixture.root/row['execution_root']/'staging/metadata'
    path.mkdir(parents=True);(path/'failure.json').write_text('{"original":"evidence"}')
    client=Mock()
    client.confirm_session_absent.return_value={'confirmed':True,'session_id':'original-session','disposition':'already_absent'}
    yield fixture,store,row,client
    fixture.tearDown()


def invoke(f,store,row,client,**kwargs):
    return reconcile_attention(f.root,row['key'],row['attempt_id'],'original-session','one-request',f.config,
        client_factory=lambda _:client,**kwargs)


def test_confirmed_absence_releases_only_selected_reservation_without_dispatch(attention):
    f,store,row,client=attention
    before=deepcopy(store.rows());manifest=(f.root/'batch.json').read_bytes()
    result=invoke(*attention)
    after=store.get(row['key'])
    assert result['can_rerun'] and not after['resource_held'] and after['phase']=='NEEDS_ATTENTION'
    assert after['attempt_id']==row['attempt_id'] and after['preservation_error']==before[0]['preservation_error']
    assert store.rows()[1:]==before[1:]
    assert (f.root/'batch.json').read_bytes()==manifest
    assert (f.root/row['execution_root']/'staging/metadata/failure.json').read_text()=='{"original":"evidence"}'
    assert not (f.root/row['execution_root']/'execution-ready.json').exists()
    client.confirm_session_absent.assert_called_once_with('original-session')
    client.delete_session.assert_not_called();client.create_session.assert_not_called();client.submit_job.assert_not_called()
    # The same attempt is now eligible for a new, explicitly requested version.
    for other in store.rows()[1:]:store.update(other['key'],'CANCELLED',resource_held=False)
    store.rerun_case(row['unit_id'],row['task_id'],'explicit-retry')
    assert store.get(row['key'])['execution_version']==2
    assert store.versions(row['key'])[0]['attempt_id']==row['attempt_id']


@pytest.mark.parametrize("error", [
    {"code": "EXECUTION_OBSERVER_INTERRUPTED"},
    {"code": "OperationalError", "fault_domain": "execution_store"},
    {"code": "E2EError", "message": "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED"},
])
def test_interrupted_inspection_collects_only_a_completed_original_job(attention, monkeypatch, error):
    f, store, row, client = attention
    original_job = {'job_id': 'task-run-original', 'remote_directory': '/tmp/wcb-e2e-jobs/task-run-original'}
    store.update(row['key'], 'NEEDS_ATTENTION', jobs={'task-run': original_job},
                 error=error)
    client.download.side_effect = [b'0', b'{"schema_version":2,"status":"completed"}']

    def collect(root, ledger, attempt, manifest, unit, task, config, stop):
        assert attempt['attempt_id'] == row['attempt_id']
        assert attempt['jobs']['task-run'] == original_job
        ledger.update(attempt['key'], 'COMPLETED', resource_held=False)

    monkeypatch.setattr('src.e2e.engine._worker', collect)
    result = invoke(*attention)
    assert result['status'] == 'collected'
    assert store.get(row['key'])['phase'] == 'COMPLETED'
    client.submit_job.assert_not_called()
    client.create_session.assert_not_called()


@pytest.mark.parametrize('failure',['live','wrong_id','lookup_error'])
def test_unconfirmed_state_never_releases_original_or_deletes_it(attention,failure):
    f,store,row,client=attention;before=store.get(row['key'])
    if failure=='lookup_error':client.confirm_session_absent.side_effect=PlatformError('NETWORK_UNAVAILABLE')
    elif failure=='wrong_id':client.confirm_session_absent.return_value={'confirmed':True,'session_id':'different'}
    else:client.confirm_session_absent.return_value={'confirmed':False,'session_id':'original-session'}
    result=invoke(*attention)
    assert not result['can_rerun'] and store.get(row['key'])==before
    client.delete_session.assert_not_called()


def test_explicit_cancel_targets_only_recorded_session_and_keeps_partial_evidence(attention):
    f,store,row,client=attention
    client.delete_session.return_value={'confirmed':True,'http_status':204}
    result=invoke(*attention,cancel_original=True)
    assert result['can_rerun'] and result['proof']['disposition']=='cancelled_by_operator'
    client.delete_session.assert_called_once_with('original-session')
    client.confirm_session_absent.assert_not_called();client.submit_job.assert_not_called()
    assert (f.root/row['execution_root']/'staging/metadata/failure.json').exists()
    assert store.get(row['key'])['phase']=='NEEDS_ATTENTION'


def test_async_cancel_requires_exact_absence_proof_before_releasing(attention):
    f,store,row,client=attention
    client.delete_session.return_value={'confirmed':False,'http_status':202}
    client.confirm_session_absent.side_effect=PlatformError('SESSION_ABSENCE_NOT_CONFIRMED')
    result=invoke(*attention,cancel_original=True)
    assert not result['can_rerun'] and store.get(row['key'])['resource_held']


def test_changed_attempt_session_and_account_are_rejected_before_network(attention):
    f,store,row,client=attention
    for attempt,sid,config in [('other','original-session',f.config),
        (row['attempt_id'],'other',f.config),(row['attempt_id'],'original-session',AgentCubeConfig(user_id='other'))]:
        with pytest.raises(E2EError,match='IDENTITY'):
            reconcile_attention(f.root,row['key'],attempt,sid,'bad-request',config,client_factory=lambda _:client)
    client.confirm_session_absent.assert_not_called();client.delete_session.assert_not_called()
    assert store.get(row['key'])['resource_held']


def test_original_observer_lock_must_be_idle(attention):
    from src.e2e.store import controller_lock
    f,store,row,client=attention
    with controller_lock(f.root):
        with pytest.raises(E2EError,match='CONTROLLER_ALREADY_RUNNING'):invoke(*attention)
    client.confirm_session_absent.assert_not_called()


def test_machine_command_returns_resolution_receipt_not_execution_snapshot(attention,monkeypatch,capsys):
    import json
    from src.e2e.cli import main
    from src.e2e import attention as module
    f,store,row,client=attention
    monkeypatch.setattr(AgentCubeConfig, 'load', lambda _, *, for_execution: f.config)
    monkeypatch.setattr(module,'AgentCubeClient',lambda _:client)
    # The CLI uses workspace/batches/<batch-id> while this fixture uses a direct root.
    target=f.root.parent/'batches'/f.root.name;target.parent.mkdir();f.root.rename(target);f.root=target
    result=main(['--api-version','1','reconcile-attention','--workspace-root',str(target.parent.parent),
        '--batch-id',target.name,'--execution-key',row['key'],'--expected-attempt-id',row['attempt_id'],
        '--expected-session-id','original-session','--request-id','cli-inspection'])
    receipt=json.loads(capsys.readouterr().out)
    assert result==0 and receipt['type']=='result'
    assert receipt['data']['schema']=='wildclawbench.execution-attention-reconciliation/v1'
    assert receipt['data']['can_rerun'] and 'executions' not in receipt['data']
    client.delete_session.assert_not_called();client.submit_job.assert_not_called()


def test_bulk_inspect_preserves_partial_progress_and_never_reissues_or_deletes(attention):
    from src.e2e.attention import inspect_attention_batch

    fixture, store, first, client = attention
    more = store.rows()[1:4]
    for row, session in zip(more, ("still-running", "lookup-error", "other-attempt")):
        store.update(row["key"], "NEEDS_ATTENTION", resource_held=True, session_id=session,
                     runtime=fixture.config.public(), dispatch_armed_at="sent")
    rows = store.rows()[:4]
    targets = [{"execution_key": row["key"], "expected_attempt_id": row["attempt_id"],
                "expected_session_id": row["session_id"]} for row in rows]
    targets[-1]["expected_attempt_id"] = "stale"

    def inspect(session):
        if session == "lookup-error":
            raise PlatformError("network failure")
        if session == "still-running":
            return {"confirmed": False, "session_id": session, "disposition": "present"}
        return {"confirmed": True, "session_id": session, "disposition": "already_absent"}

    client.inspect_session.side_effect = inspect
    before = store.rows()[4:]
    outcome = inspect_attention_batch(fixture.root, targets, "bulk-request", fixture.config, client_factory=lambda _: client)
    assert [row["status"] for row in outcome["rows"]] == ["reconciled", "present", "unconfirmed", "skipped"]
    assert [store.get(row["key"])["resource_held"] for row in rows] == [False, True, True, True]
    assert store.rows()[4:] == before
    assert store.get(first["key"])["preservation_error"] == "FAILED_EXECUTION_COLLECTION_INCOMPLETE"
    retried = inspect_attention_batch(fixture.root, targets, "bulk-request", fixture.config, client_factory=lambda _: client)
    assert retried["rows"][0]["status"] == "already_reconciled"
    requested = [call.args[0] for call in client.inspect_session.call_args_list]
    assert requested.count("original-session") == 1
    assert "other-attempt" not in requested
    client.create_session.assert_not_called()
    client.submit_job.assert_not_called()
    client.delete_session.assert_not_called()


def test_bulk_machine_command_is_inspect_only(attention, monkeypatch, capsys):
    import json
    from src.e2e import attention as module
    from src.e2e.cli import main

    fixture, _, row, client = attention
    target = fixture.root.parent / "batches" / fixture.root.name
    target.parent.mkdir()
    fixture.root.rename(target)
    fixture.root = target
    path = target.parent / "targets.json"
    path.write_text(json.dumps({"rounds": [{"execution_key": row["key"], "expected_attempt_id": row["attempt_id"],
                                            "expected_session_id": "original-session"}]}))
    monkeypatch.setattr(AgentCubeConfig, "load", lambda _, *, for_execution: fixture.config)
    monkeypatch.setattr(module, "AgentCubeClient", lambda _: client)
    client.inspect_session.return_value = {"confirmed": True, "session_id": "original-session",
                                            "disposition": "already_absent"}
    assert main(["--api-version", "1", "reconcile-attention-batch", "--workspace-root", str(target.parent.parent),
                 "--batch-id", target.name, "--targets", str(path), "--request-id", "cli-bulk"]) == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply["data"]["schema"] == module.BATCH_SCHEMA
    assert reply["data"]["rows"][0]["status"] == "reconciled"
    client.delete_session.assert_not_called()


def test_bulk_verifies_expired_legacy_creation_without_changing_successful_rounds(attention):
    fixture, store, _, client = attention
    old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    common = {"resource_held": True, "runtime": fixture.config.public(), "creation_intent_at": old,
              "interruption_id": "prior-observer", "error": {"code": "EXECUTION_OBSERVER_INTERRUPTED"}}
    rows = store.rows()
    store.update(rows[0]["key"], "COMPLETED", resource_held=False)
    store.update(rows[1]["key"], "NEEDS_ATTENTION", **common)
    store.update(rows[2]["key"], "NEEDS_ATTENTION", **{**common, "creation_intent_at": fresh})
    store.update(rows[3]["key"], "NEEDS_ATTENTION", **common, jobs={"task-run": {"submission": "intent"}})
    store.update(rows[4]["key"], "NEEDS_ATTENTION", **common, creation_session_id="present-sandbox")
    store.update(rows[5]["key"], "NEEDS_ATTENTION", **common, creation_session_id="absent-sandbox")
    store.update(rows[6]["key"], "NEEDS_ATTENTION", **{**common, "creation_intent_at": fresh},
                 creation_session_id="still-creating")
    for row in rows[7:]:
        store.update(row["key"], "CANCELLED", resource_held=False)
    client.inspect_session.side_effect = lambda sid: {
        "session_id": sid, "confirmed": sid != "present-sandbox",
        "disposition": "present" if sid == "present-sandbox" else "already_absent"}
    before = store.get(rows[0]["key"])
    targets = [{"execution_key": row["key"], "expected_attempt_id": row["attempt_id"], "expected_session_id": None}
               for row in rows[1:7]]

    result = inspect_attention_batch(fixture.root, targets, "creation-check", fixture.config, client_factory=lambda _: client)
    legacy, too_early, dispatched, present, absent, still_creating = result["rows"]
    assert legacy["status"] == absent["status"] == "not_dispatched"
    assert legacy["sandbox_disposition"] == "unknown" and "proof" not in legacy
    assert absent["proof"]["session_id"] == "absent-sandbox" and absent["sandbox_disposition"] == "absent"
    assert too_early["reason"] == still_creating["reason"] == "creation_window_open"
    assert dispatched["reason"] == "dispatch_cannot_be_ruled_out"
    assert present["status"] == "present" and store.get(rows[4]["key"])["session_id"] == "present-sandbox"
    assert {call.args[0] for call in client.inspect_session.call_args_list} == {
        "present-sandbox", "absent-sandbox", "still-creating"}
    repeat = inspect_attention_batch(fixture.root, [targets[0], targets[4]], "creation-check", fixture.config,
                                     client_factory=lambda _: client)
    assert [row["sandbox_disposition"] for row in repeat["rows"]] == ["unknown", "absent"]
    verified = store.get(rows[1]["key"])
    assert verified["phase"] == "NEEDS_ATTENTION" and not verified["resource_held"]
    assert verified["error"] == common["error"] and not verified.get("cleanup")
    from src.e2e.protocol import snapshot
    assert snapshot(fixture.root)["executions"][1]["attention_reconciliation"] == {
        "status": "not_dispatched", "sandbox_disposition": "unknown", "checked_at": legacy["checked_at"]}
    assert store.get(rows[0]["key"]) == before
    client.create_session.assert_not_called()
    client.submit_job.assert_not_called()
    client.delete_session.assert_not_called()
    for row in (rows[2], rows[3], rows[4], rows[6]):
        assert store.get(row["key"])["resource_held"]
        store.update(row["key"], "CANCELLED", resource_held=False)
    store.rerun_selected([verified["key"]], "chosen-rerun", expected_attempts={verified["key"]: verified["attempt_id"]})
    assert store.get(rows[0]["key"]) == before
    assert store.get(verified["key"])["execution_version"] == 2
    assert store.versions(verified["key"])[0]["attention_reconciliation"]["sandbox_disposition"] == "unknown"


@pytest.mark.parametrize("exit_code,report", [(b"1", b"{}"), (b"0", b'{"schema_version":2,"status":"running"}')])
def test_store_error_requires_original_terminal_job_before_collection(attention, monkeypatch, exit_code, report):
    fixture, store, row, client = attention
    original = {"job_id": "task-run-original", "remote_directory": "/tmp/wcb-e2e-jobs/task-run-original"}
    store.update(row["key"], "NEEDS_ATTENTION", jobs={"task-run": original},
                 error={"code": "OperationalError", "fault_domain": "execution_store"})
    client.download.side_effect = [exit_code, report]
    worker = Mock()
    monkeypatch.setattr("src.e2e.engine._worker", worker)
    invoke(fixture, store, row, client)
    worker.assert_not_called()
    client.submit_job.assert_not_called()
    client.create_session.assert_not_called()


def test_unverified_snapshot_is_diagnostic_only_for_its_own_session(attention):
    from src.e2e.common import atomic_json
    from src.e2e.protocol import snapshot

    fixture, store, row, _ = attention
    path = "failure-unverified/" + "d" * 32
    folder = fixture.root / row["execution_root"] / "staging" / path
    receipt = {"attempt_id": row["attempt_id"], "session_id": "original-session",
               "scope": "partial_unverified_terminal", "scoring_allowed": False, "files": []}
    atomic_json(folder / "snapshot.json", receipt)
    store.update(row["key"], "NEEDS_ATTENTION", preservation={"complete": False,
                 "diagnostic_snapshot": {"path": path, "file_count": 0, "scoring_allowed": False}})

    def references():
        current = next(r for r in snapshot(fixture.root)["executions"] if r["execution_key"] == row["key"])
        assert current["stage"] == "NEEDS_ATTENTION" and not current["exportable"]
        return [f for f in current["artifacts"] if f["kind"] == "unverified_snapshot"]

    assert references() == [{"kind": "unverified_snapshot", "path": folder.relative_to(fixture.root).as_posix(),
                             "is_dir": True}]
    atomic_json(folder / "snapshot.json", {**receipt, "session_id": "old-session"})
    assert references() == []
    assert not store.scoring_rows()
