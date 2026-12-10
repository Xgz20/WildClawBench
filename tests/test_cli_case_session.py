"""The two CLI judge transports share one frozen case, one worker, and the verified score contract."""
import json
from unittest.mock import Mock

import pytest

from src import cli_case_session as session, cli_scoring
from src.e2e.common import atomic_json, file_sha256, read_json
from src.utils.task_parser import parse_task_md


@pytest.fixture
def frozen(tmp_path):
    source, output = tmp_path / 'scoring-input', tmp_path / 'out'
    source.mkdir()
    output.mkdir()
    md = next((session.REPO / 'tasks/general/regression').rglob('*local_release_note_lookup.md'))
    task = parse_task_md(md, repo_root=session.REPO)
    (source / 'task.md').write_bytes(md.read_bytes())
    (source / 'workspace/gt').mkdir(parents=True)
    (source / 'workspace/answer.txt').write_text('candidate')
    (source / 'workspace/gt/private.txt').write_text('expected')
    atomic_json(source / 'task.json', task)
    atomic_json(source / 'execution_status.json', {'status': 'finished', 'harness': 'codex', 'exit_code': 0})
    messages = [{'role': 'user', 'content': task['prompt']},
                {'role': 'assistant', 'content': [{'type': 'tool_use', 'name': 'lookup', 'id': 'a', 'input': {'x': 1}}]},
                {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 'a', 'content': 'record'}]},
                {'role': 'assistant', 'content': [{'type': 'text', 'text': 'final'}, {'type': 'text', 'text': 'answer'}], 'end_turn': True}]
    (source / 'transcript.jsonl').write_text(json.dumps([{'message': m} for m in messages]))
    atomic_json(source / 'manifest.json', {'files': cli_scoring.input_inventory(source)})
    atomic_json(output / 'cli-execution-binding.json', {'task_id': task['task_id'], 'run_id': 7, 'result_id': 19,
                'run_index': 1, 'execution_version': 3, 'source_manifest_sha256': file_sha256(source / 'manifest.json')})
    return source, output


def worker_result(work, item, attempt):
    unit = work / 'context/unit'
    identity = read_json(unit / 'execution-record.json')['identity']
    assert identity['attempt_id'] == 'result-19-v3'
    assert not (unit / 'candidate/workspace/gt').exists()
    assert (unit / 'candidate/workspace/answer.txt').read_text() == 'candidate'
    trace = [json.loads(line) for line in (unit / 'trace/transcript.jsonl').read_text().splitlines()]
    assert [row['type'] for row in trace] == ['user_message', 'tool_call', 'tool_result', 'assistant_message']
    assert len({row['event_id'] for row in trace}) == 4
    assert trace[2]['tool']['call_id'] == trace[1]['tool']['call_id']
    assert trace[-1]['content'] == 'final\nanswer' and trace[-1]['final']
    score = work / 'attempts' / attempt / 'score.json'
    atomic_json(score, {'identity': {**identity, 'attempt_id': attempt}, 'execution': {'attempt_id': item['attempt_id']},
                        'evaluation': {'status': 'completed', 'criteria': [{'key': 'accuracy', 'status': 'judged', 'score': .75}]},
                        'result': {'valid': True, 'total_score': .75}})
    return {'container_released': True, 'agent_used': True, 'status': 'valid', 'verification': {'status': 'PASS'},
            'score_path': str(score), 'score_sha256': file_sha256(score), 'scoring_attempt_id': attempt}


@pytest.mark.parametrize('transport', ['docker-cli', 'agentcube-desktop'])
def test_score_one_verified_attempt_per_transport(frozen, monkeypatch, transport):
    source, output = frozen
    config = {'cli_dataset': 'general-regression', 'judge_session_mode': 'per_case', 'transport': transport,
              'harness': 'astudio' if transport == 'agentcube-desktop' else 'codex', 'model': 'fixture',
              'template': 'test', 'template_binding': {'id': 1, 'namespace': 'test', 'profile_id': 'test',
              'image_digest': 'sha256:' + 'a' * 64, 'waa_revision': 'b' * 7}, 'base_url': 'http://localhost', 'image': 'local:test', 'timeout_seconds': 60, 'concurrency': 1}

    def desktop(batch, item, profile, account, root, attempt, cancel):
        task = session.desktop_scoring._prepare(batch, item, root / 'work', attempt, profile)
        assert task['skill_lock']['attempt'] == attempt
        assert cancel == output / 'cancel.json'
        return worker_result(root / 'work', item, attempt)

    def headless(batch, item, manifest, profile, root, job, key, *, prepared_context):
        assert prepared_context['execution_record'] == 'unit/execution-record.json'
        return worker_result(root / 'work', item, 'headless-' + job[-32:])

    dock, desk = Mock(side_effect=headless), Mock(side_effect=desktop)
    monkeypatch.setattr(session.headless, 'score_one', dock)
    monkeypatch.setattr(session.desktop_scoring, '_job', desk)
    monkeypatch.setattr(session.AgentCubeConfig, 'load', Mock())
    scores = cli_scoring.score(source, output, config)
    assert scores['llm_judge.accuracy'] == scores['overall_score'] == .75
    receipt = read_json(output / 'result.json')
    assert receipt['scoring']['verified_score_sha256'] == file_sha256(output / receipt['scoring']['verified_score'])
    assert receipt['scoring']['judge_session_mode'] == 'per_case'
    assert (dock.call_count, desk.call_count) == ((1, 0) if transport == 'docker-cli' else (0, 1))


def test_sandbox_failure_retains_an_unscored_attempt(frozen, monkeypatch):
    source, output = frozen
    config = {'cli_dataset': 'general-regression', 'judge_session_mode': 'per_case', 'transport': 'agentcube-desktop',
              'harness': 'astudio', 'model': 'fixture', 'timeout_seconds': 60}
    monkeypatch.setattr(session.desktop_scoring, '_config', lambda value: dict(value, template='fixture'))
    monkeypatch.setattr(session.AgentCubeConfig, 'load', Mock())
    worker = Mock(return_value={'status': 'evaluation_error', 'container_released': False,
                                'error': 'SCORING_SESSION_UNKNOWN'})
    monkeypatch.setattr(session.desktop_scoring, '_job', worker)
    with pytest.raises(ValueError, match='SCORING_SESSION_UNKNOWN'):
        cli_scoring.score(source, output, config)
    worker.assert_called_once()
    assert not (output / 'score.json').exists()


def test_cancel_case_session_reports_unconfirmed_sandbox_ownership(tmp_path, monkeypatch):
    from src import scoring_cancel
    from src.e2e import agentcube

    state = tmp_path / '19/jobs/case-123/control/state.json'
    atomic_json(state, {'resource_held': True, 'phase': 'CREATING'})
    monkeypatch.setattr(agentcube.AgentCubeConfig, 'load', Mock())
    client = Mock()
    monkeypatch.setattr(agentcube, 'AgentCubeClient', Mock(return_value=client))
    receipt = scoring_cancel.cancel_resources(tmp_path, {'harness': 'astudio'})
    assert receipt['released'] is False
    assert receipt['remaining'] == [{'path': '19/jobs/case-123/control/state.json', 'error': 'SCORING_SESSION_UNKNOWN'}]
    assert read_json(state)['resource_held'] is True
    client.delete_session.assert_not_called()


def test_wrong_execution_binding_stops_before_dispatch(frozen):
    source, output = frozen
    binding = output / 'cli-execution-binding.json'
    atomic_json(binding, {**read_json(binding), 'source_manifest_sha256': '0' * 64})
    with pytest.raises(ValueError, match='EXECUTION_BINDING_INVALID'):
        cli_scoring.score(source, output, {'transport': 'docker-cli', 'judge_session_mode': 'per_case'})
    assert not (output / 'jobs').exists()
    assert not (output / 'result.json').exists()
