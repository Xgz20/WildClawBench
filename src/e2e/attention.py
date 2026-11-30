"""Resolve one stopped observer's resource uncertainty without dispatching work."""
from pathlib import Path

from .agentcube import AgentCubeConfig, AgentCubeClient, PlatformError
from .common import E2EError, atomic_json, digest, identifier, inside, utc_now
from .store import BatchStore, controller_lock

CAPABILITY = 'execution-attention-reconcile-v1'
SCHEMA = 'wildclawbench.execution-attention-reconciliation/v1'


def reconcile_attention(root: Path, execution_key: str, expected_attempt_id: str, expected_session_id: str,
                        request_id: str, config: AgentCubeConfig, *, cancel_original=False, client_factory=None):
    from .engine import load_batch
    load_batch(root)
    identifier(request_id, 'request_id')
    store = BatchStore(root)
    with controller_lock(root):
        row = store.get(execution_key)
        if row['attempt_id'] != expected_attempt_id or row.get('session_id') != expected_session_id:
            raise E2EError('ATTENTION_EXECUTION_IDENTITY_CHANGED')
        if row['phase'] != 'NEEDS_ATTENTION':
            raise E2EError('ATTENTION_EXECUTION_NOT_STOPPED')
        result = {'schema': SCHEMA, 'execution_key': execution_key, 'attempt_id': expected_attempt_id,
                  'session_id': expected_session_id, 'cancel_original': bool(cancel_original)}
        if not row['resource_held']:
            return {**result, 'status': 'already_reconciled', 'resource_held': False, 'can_rerun': True}
        runtime = row.get('runtime')
        if not expected_session_id or not runtime or any(runtime.get(key) != getattr(config, key)
                for key in ('user_id', 'app_id', 'workload_manager_url', 'router_url')):
            raise E2EError('ATTENTION_RUNTIME_IDENTITY_MISMATCH')
        frozen = AgentCubeConfig(**{**runtime, 'auth_token': config.auth_token})
        # This journal is outside staging/original. Existing collected evidence
        # stays in the old execution directory when a later rerun gets a new ID.
        journal = inside(root, row['execution_root']) / 'control' / ('attention-' + request_id + '.json')
        before = {**result, 'requested_at': utc_now(), 'runtime_sha256': digest(runtime),
                  'prior_phase': row['phase'], 'prior_error': row.get('error'),
                  'prior_preservation_error': row.get('preservation_error'),
                  'execution_root': row['execution_root'], 'status': 'checking'}
        if journal.is_file():
            from .common import read_json
            saved = read_json(journal)
            if any(saved.get(key) != before[key] for key in result):
                raise E2EError('ATTENTION_REQUEST_CONFLICT')
        atomic_json(journal, before)
        client = (client_factory or AgentCubeClient)(frozen)
        proof = None
        try:
            if cancel_original:
                # Explicit operator intent: cancel only the recorded session.
                # No task commands, new session, or result handoff are created.
                deleted = client.delete_session(expected_session_id)
                if isinstance(deleted, dict) and deleted.get('confirmed') is True:
                    proof = {**deleted, 'session_id': expected_session_id, 'disposition': 'cancelled_by_operator'}
            if proof is None:
                try:
                    proof = client.confirm_session_absent(expected_session_id)
                except (PlatformError, OSError, ValueError):
                    proof = None
        except (PlatformError, OSError, ValueError):
            proof = None
        finally:
            client.close()
        confirmed = isinstance(proof, dict) and proof.get('confirmed') is True and proof.get('session_id') == expected_session_id
        if not confirmed:
            receipt = {**before, 'status': 'unconfirmed', 'resource_held': True, 'can_rerun': False,
                       'reason': '原任务或沙箱尚未确认结束；保留原占位，不重复派发', 'checked_at': utc_now()}
            atomic_json(journal, receipt)
            return receipt
        receipt = {**before, 'status': 'reconciled', 'resource_held': False, 'can_rerun': True,
                   'proof': proof, 'checked_at': utc_now()}
        atomic_json(journal, receipt)
        store.update(execution_key, 'NEEDS_ATTENTION', resource_held=False, cleanup=proof,
                     attention_reconciliation={key: receipt[key] for key in
                         ('schema', 'status', 'checked_at', 'cancel_original', 'attempt_id', 'session_id')})
        store.export_events()
        return receipt
