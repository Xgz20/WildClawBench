import json

import pytest

from src.e2e import execution_resources, general_reports
from src.e2e.round_reports import _sum_metric
from src.unified_reports import observation
from src.utils import cli_report_resources as cli
from src.utils.tool_metrics import parse_report_tool_metrics


def test_legacy_workbuddy_only_projects_verified_native_clock():
    core, _ = general_reports.report_module()
    native = {'status': 'observed', 'basis': 'native bound user record to native terminal; excludes scoring', 'value': 12.25}
    data = {'metrics': {'timing': {'duration_seconds': native}},
            'collection': {'collector': 'agentcube-workbuddy-native', 'coverage': {
                'duration_seconds': {'known': 1, 'total': 1, 'unit': 'task-turn'}}}}
    before = json.dumps(data)
    assert core.metric_observation(data, 'agent_duration_seconds')['value'] == 12.25
    assert core.metric_observation(data, 'duration_seconds')['value'] is None
    assert json.dumps(data) == before
    native['basis'] = 'controller clock'
    assert core.metric_observation(data, 'agent_duration_seconds')['value'] is None
    assert core.metric_observation(data, 'duration_seconds')['value'] == 12.25


def test_project_rejects_cross_attempt_and_unsealed_files(tmp_path):
    seal = tmp_path / '.execution-seal.json'
    seal.write_text(json.dumps({'identity': {'attempt_id': 'a'}, 'entries': []}))
    with pytest.raises(ValueError, match='IDENTITY'):
        execution_resources.execution_files(tmp_path, {'attempt_id': 'b'})
    _, read = execution_resources.execution_files(tmp_path, {'attempt_id': 'a'})
    (tmp_path / 'resource-metrics.json').write_text('{}')
    with pytest.raises(ValueError, match='DRIFT'):
        read('resource-metrics.json')


def test_request_provenance_is_independent_of_coverage():
    inferred = dict(observation(1), status='inferred')
    aggregate = _sum_metric([inferred, observation(2)])
    assert aggregate['complete'] and aggregate['value'] == 3
    assert aggregate['status'] == 'inferred'
    partial = _sum_metric([inferred, observation()])
    assert not partial['complete'] and partial['known_subtotal'] == 1
    assert partial['inferred_rounds'] == 1


def test_cli_source_keeps_child_call_ids_and_never_uses_flow_as_task_time(tmp_path):
    original = tmp_path / 'scoring-input'
    original.mkdir()
    block = {'type': 'tool_use', 'name': 'Read', 'id': 'same-id', 'input': 'a\u0085b\u2028c\u2029d'}
    rows = [{'sessionId': sid, 'message': {'role': 'assistant', 'content': [block]}}
            for sid in ('main', 'child', 'child')]
    (original / 'transcript.jsonl').write_text(
        '\n'.join(json.dumps(row, ensure_ascii=False) for row in rows), encoding='utf-8-sig')
    usage, detail = cli.read_round(tmp_path, 'opencode', {}, {'total_tokens': 0}, {'elapsed_time': 300},
                                   parse_report_tool_metrics)
    assert usage['call_count'] == detail['total'] == 2
    assert detail['by_tool']['Read']['total'] == 2
    assert usage['task_duration_seconds'] is None
    assert usage['elapsed_time'] == 300
    assert cli.display(cli.summarize([usage]), 'total_tokens') == 0
    assert cli.display(cli.summarize([usage]), 'request_count') == '-'


def test_cli_unknown_and_partial_usage_do_not_become_real_zero(tmp_path):
    first = {'usage_source': 'unavailable', 'usage_complete': False, 'request_count': 67, 'total_tokens': 0}
    fallback = {'usage_source': 'assistant_message_fallback', 'usage_complete': False, 'total_tokens': 42}
    known = {'usage_complete': True, 'total_tokens': 100, 'request_count': 3}
    rows = [cli.read_round(tmp_path, 'claudecode', {}, u, {}, parse_report_tool_metrics)[0]
            for u in (first, fallback, known)]
    coverage = cli.summarize(rows)
    assert coverage['total_tokens'] == dict(total=None, known_subtotal=142, known=1, partial=1, count=3)
    assert coverage['request_count']['known_subtotal'] == 70
    assert coverage['request_count']['inferred'] == 2


def test_standalone_cli_uses_all_selected_rounds_and_native_timing(tmp_path):
    from tools.report.scripts.generate_eval_report import TaskRecord
    root = tmp_path / 'case'
    for index in (1, 2):
        rd = root / str(index)
        rd.mkdir(parents=True)
        (rd / 'score.json').write_text(json.dumps({'overall_score': 1, '_platform_source': {
            'harness': 'codex', 'task_timing': {'status': 'observed', 'seconds': index},
            'task_run_id': 1, 'execution_version': 1, 'result_id': index, 'run_index': index,
            'retry_attempts': [{'version': 1, 'attempt_id': f'cli-1-result-{index}-v1', 'outcome': 'completed'}]}}))
        (rd / 'execution_status.json').write_text(json.dumps({'status': 'success', 'elapsed_time': 200}))
        (rd / 'usage.json').write_text(json.dumps({'total_tokens': index * 100, 'request_count': index}))
    task = TaskRecord('general', root, 'codex')
    assert task.resources['total_tokens']['total'] == 300
    assert task.resources['request_count']['total'] == 3
    assert task.resources['task_duration_seconds']['total'] == 3
    assert task.resources['elapsed_time']['total'] == 400


def test_codex_fallback_does_not_bill_cached_input_twice(tmp_path):
    from src.agents.codex.runner import CodexAgent
    path = tmp_path / 'chat.jsonl'
    path.write_text(json.dumps({'type': 'event_msg', 'payload': {
        'type': 'token_count', 'info': {'total_token_usage': {
            'input_tokens': 120, 'cached_input_tokens': 80, 'output_tokens': 20}}}}))
    value = CodexAgent()._extract_usage_from_jsonl(path)
    assert value['total_tokens'] == 140
    assert value['request_count'] == 1


def test_sample_mean_excludes_partial_and_preserves_zero():
    core, _ = general_reports.report_module()
    field = 'total_tokens'
    partial = dict(observation(9000), complete=False, value=None, status='partial')
    rows = [{'resource': {field: v}} for v in (observation(0), observation(80), partial, observation())]
    sample = core.report_views.distribution_samples(rows, field)
    cell = core.report_views.complete_mean(sample, len(rows), field)
    assert cell['value'] == 40 and cell['denominator'] == 2
    assert cell['status'] == 'partial'
