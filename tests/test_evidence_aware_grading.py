from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from src.utils import grading
from src.utils import declared_rule_review
from src.utils.cli_judge_evidence import export_evidence
from src.utils.workspace_evidence import collect_workspace_evidence
from src.wildclawbench_grading_core.criterion_states import validate_semantic_response, finalize_cli_score


CRITERIA = [{'key':'known', 'weight':94., 'allowed_scores':[0.,.5,1.]},
            {'key':'scholar_claim_binding', 'weight':4., 'allowed_scores':[0.,.5,1.]}]


def response(value=None):
    return {'scores':{'known':1., 'scholar_claim_binding':value},
        'criterion_statuses':{'known':{'status':'pass','reason':'已核定来源及回答。'},
            'scholar_claim_binding':{'status':'evaluator_reference_unavailable' if value is None else 'pass',
                                    'reason':'参考段落尚不可核定，不按零分处理。'}},
        'claim_reviews':{'scholar_claim_binding':[{'unit':i,'claim_id':str(i),'claim':'某作者的实质解释',
            'status':'evaluator_reference_unavailable' if value is None else 'supported',
            'evidence_refs':[] if value is None else ['reference-source#paragraph-1']} for i in (1,2)]},
        'notes':'保留已确定结果与参考材料缺口。'}


class EvidenceAwareGradingTests(unittest.TestCase):
    def test_cli_evidence_pages_preserve_text_omitted_by_the_inline_budget(self):
        reference = json.dumps({'reference': '完整分段证据' * 12000}, ensure_ascii=False)
        transcript = [{'message': {'role': 'assistant', 'content': '轨迹内容' * 25000}}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            channel, workspace = root / 'channel', root / 'workspace'
            channel.mkdir()
            workspace.mkdir()
            (channel / 'task-prompt.md').write_text('原冻结题目', encoding='utf-8')
            (workspace / 'reference.json').write_text(reference, encoding='utf-8')
            image = b'\x89PNG\r\n\x1a\n'
            (workspace / 'image.png').write_bytes(image)
            (workspace / 'unrelated.txt').write_text('未声明普通文件', encoding='utf-8')
            bundle = collect_workspace_evidence(str(workspace), {'required': ['reference.json', 'image.png']})
            inline = {item['path']: item for item in bundle['metadata']['manifest']}
            self.assertTrue(inline['reference.json']['truncated'])
            archive = channel / 'full-evidence'
            index = export_evidence(channel, workspace, transcript, bundle['metadata'])
            read_pages = lambda item: ''.join((archive / page['path']).read_text(encoding='utf-8')
                                              for page in item['pages'])
            files = {item['path']: item for item in index['files']}
            self.assertEqual(read_pages(index['task_prompt']), '原冻结题目')
            self.assertEqual(read_pages(files['reference.json']), reference)
            self.assertEqual((archive / files['image.png']['original']).read_bytes(), image)
            self.assertEqual(set(files), {'reference.json', 'image.png'})
            self.assertEqual(json.loads(read_pages(index['transcript']).split('[事件 0]\n')[1]), transcript[0])
            self.assertEqual(export_evidence(channel, workspace, transcript, bundle['metadata']), index)

    def test_cli_rule_review_pages_keep_the_same_choice_group_together(self):
        contexts = {'a': {'group_id': 'first'}, 'b': {'group_id': 'second'},
                    'c': {'group_id': 'first'}, 'd': {'kind': 'independent'}}
        pages = list(declared_rule_review.review_batches(contexts, max_contexts=2))
        self.assertEqual([list(page) for page in pages], [['a', 'c'], ['b', 'd']])

    def test_generated_judge_runner_passes_api_preview_or_local_pages(self):
        valid = {'scores': {'known': 1}, 'criterion_statuses': {'known': {'status': 'pass', 'reason': '有证据'}},
                 'claim_reviews': {}, 'notes': ''}
        with patch.object(grading, '_exec_container_python',
                          return_value=({'candidate_text': json.dumps(valid)}, '')) as judge:
            grading._grade_llm_rubric('fixture', '冻结 Rubric', [CRITERIA[0]], '/trace.jsonl',
                                      judge_evidence={'semantic_status_profile': 'evidence-aware-v1'})
        runner = compile(judge.call_args.args[1], '<judge-runner>', 'exec')
        completion = Mock(return_value=SimpleNamespace(choices=[
            SimpleNamespace(message=SimpleNamespace(content=json.dumps(valid)))]))
        export = Mock(return_value={'transcript': {'status': 'complete'}})
        modules = {
            '_judge_shim': SimpleNamespace(install=Mock()),
            '_transcript_loader': SimpleNamespace(load_transcript=lambda _: [{}],
                build_judge_evidence=lambda *args, **kw: {'text': 'inline trace preview', 'metadata': {}}),
            '_grading_runtime': SimpleNamespace(prepare_pdf_runtime=Mock()),
            '_workspace_evidence': SimpleNamespace(collect_workspace_evidence=lambda *_: {'text': 'inline workspace', 'metadata': {}}),
            '_cli_judge_evidence': SimpleNamespace(export_evidence=export),
            'openai': SimpleNamespace(OpenAI=lambda **kw:
                SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=completion)))),
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, modules), redirect_stdout(StringIO()):
            (Path(tmp) / 'full-evidence-enabled').touch()
            for channel, snippet in (('', 'inline trace preview'), (tmp, 'evidence/index.json')):
                with patch.dict('os.environ', {'WCB_JUDGE_CHANNEL': channel}):
                    exec(runner, {})
                prompt = completion.call_args.kwargs['messages'][0]['content']
                self.assertIn(snippet, prompt)
                if channel:
                    self.assertNotIn('inline workspace', prompt)
        export.assert_called_once()

    def test_generated_evidence_reader_executes_json_booleans_and_null(self):
        contract = {'preserve_native_channels': True, 'include_visual': False, 'limit': None}
        with patch.dict(sys.modules, {
            '_grading_runtime': SimpleNamespace(prepare_pdf_runtime=Mock()),
            '_workspace_evidence': SimpleNamespace(
                collect_workspace_evidence=lambda path, options: {'text': path, 'metadata': options}),
        }):
            namespace = {}
            exec(grading._legacy_workspace_reader_code('/tmp/任务 workspace', contract), namespace)
        self.assertEqual(namespace['_ws_text'], '/tmp/任务 workspace')
        self.assertEqual(namespace['_workspace_evidence'], contract)

    def test_cli_judge_retries_invalid_scope_with_the_exact_empty_object_contract(self):
        criteria = [CRITERIA[0]]
        valid = {'scores': {'known': 1}, 'criterion_statuses': {'known': {'status': 'pass', 'reason': '有证据'}},
                 'claim_reviews': {}, 'notes': ''}
        malformed = {**valid, 'claim_reviews': []}
        replies = [({'candidate_text': json.dumps(item)}, '') for item in (malformed, valid)]
        with patch.object(grading, '_exec_container_python', side_effect=replies) as judge, patch.object(grading, '_judge_retries', return_value=1):
            score, _, _ = grading._grade_llm_rubric('fixture', '', criteria, '/trace.jsonl',
                judge_evidence={'semantic_status_profile': 'evidence-aware-v1'})
        self.assertEqual(score, 1)
        for call in judge.call_args_list:
            compile(call.args[1], '<judge-runner>', 'exec')
            prompt_code = next(line for line in call.args[1].splitlines() if line.startswith('_prompt = '))
            self.assertIn('"claim_reviews": {}', json.loads(prompt_code.removeprefix('_prompt = ')))
        self.assertEqual(judge.call_count, 2)

    def test_exact_source_correction_persists_in_the_scoring_output(self):
        correction = {'correction_id': 'fixture-correction'}
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            with patch('src.wildclawbench_grading_core.source_repairs.effective_source',
                       return_value=('def grade(**kwargs): return {}', correction)), patch.object(
                       grading.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='{}', stderr='')):
                for _ in range(2):
                    self.assertEqual(grading._exec_container_grade('cli-grade-x', 'original', '', None,
                        '/trace.jsonl', output_dir=output), ({}, ''))
            self.assertEqual(json.loads((output / 'rule-source-correction.json').read_text()), correction)

    def test_declared_rule_review_uses_definition_id_and_executes_against_container(self):
        source = f'RULE_REVIEW_PROFILE = {declared_rule_review.PROFILE!r}'
        discovery = {'profile': declared_rule_review.PROFILE, 'contexts': {}, 'input_snapshot': {},
                     'provisional_scores_published': False}
        with tempfile.TemporaryDirectory() as tmp, patch.object(grading, '_exec_container_grade',
                side_effect=[(discovery, ''), ({'overall_score': 1}, '')]) as grade, patch.object(
                grading, '_grade_llm_rubric', return_value=(1, {'known': 1}, '')):
            output = Path(tmp)
            grading.run_grading('cli-grade-x', source, output, task_definition_id=declared_rule_review.TASK,
                rubric_criteria=[CRITERIA[0]], metric_profile='',
                grading_weights={'automated': 1, 'llm_judge': 0})
            request = next((output / 'rule-review').glob('*/request.json'))
            self.assertEqual(json.loads(request.read_text())['task_id'], declared_rule_review.TASK)
        self.assertEqual([call.args[0] for call in grade.call_args_list], ['cli-grade-x', 'cli-grade-x'])
        self.assertEqual([call.kwargs['rule_review_configuration']['mode'] for call in grade.call_args_list],
                         ['discover', 'apply'])

    def test_reference_unavailable_is_null_not_zero_or_renormalized(self):
        _, scores, _ = validate_semantic_response(response(), CRITERIA, claim_review_keys=['scholar_claim_binding'])
        result=finalize_cli_score(1.,{'link':1.},scores,{'automated':.02,'llm_judge':.98})
        self.assertIsNone(result['overall_score'])
        self.assertIsNone(result['llm_judge.scholar_claim_binding'])
        self.assertEqual(result['_grading']['weights'],{'automated':.02,'llm_judge':.98})
        self.assertFalse(result['_grading']['unknown_zero_filled'])

    def test_zero_placeholder_for_unavailable_is_rejected(self):
        r=response();r['scores']['scholar_claim_binding']=0
        with self.assertRaisesRegex(ValueError,'MUST_BE_NULL'):
            validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])

    def test_missing_reference_cannot_be_called_a_proven_failure(self):
        r=response();r['scores']['scholar_claim_binding']=0
        r['criterion_statuses']['scholar_claim_binding']['status']='fail'
        with self.assertRaisesRegex(ValueError,'CLAIM_SCORE_MISMATCH'):
            validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])

    def test_two_proven_independent_errors_are_real_zero(self):
        r=response(1.)
        r['scores']['scholar_claim_binding']=0.
        r['criterion_statuses']['scholar_claim_binding']['status']='fail'
        for row in r['claim_reviews']['scholar_claim_binding']:row['status']='contradicted'
        _, scores, _=validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])
        result=finalize_cli_score(1.,{'link':1.},scores,{'automated':.02,'llm_judge':.98})
        self.assertEqual(result['overall_score'],.96)
        self.assertTrue(result['_grading']['valid'])

    def test_confirmed_error_decides_only_its_own_unit(self):
        r=response(1.);r['scores']['scholar_claim_binding']=.5
        r['criterion_statuses']['scholar_claim_binding']['status']='partial'
        r['claim_reviews']['scholar_claim_binding'][0]['status']='contradicted'
        _, scores, _=validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])
        self.assertEqual(scores['scholar_claim_binding'],.5)
        r['claim_reviews']['scholar_claim_binding'][1]['status']='evaluator_reference_unavailable'
        with self.assertRaisesRegex(ValueError,'CLAIM_SCORE_MISMATCH'):
            validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])

    def test_claim_decision_requires_cited_evidence_and_both_units(self):
        r=response(1.);r['claim_reviews']['scholar_claim_binding'][0]['evidence_refs']=[]
        with self.assertRaisesRegex(ValueError,'REQUIRES_EVIDENCE'):
            validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])
        r=response(1.);r['claim_reviews']['scholar_claim_binding'].pop()
        with self.assertRaisesRegex(ValueError,'UNIT_MISSING'):
            validate_semantic_response(r,CRITERIA,claim_review_keys=['scholar_claim_binding'])

    def test_unknown_unweighted_diagnostic_does_not_zero_business(self):
        criteria=deepcopy(CRITERIA);criteria[1]['weight']=0
        _, scores, _=validate_semantic_response(response(),criteria,claim_review_keys=['scholar_claim_binding'])
        result=finalize_cli_score(0.,{},scores,{'automated':0.,'llm_judge':1.})
        self.assertEqual(result['overall_score'],1.)
        self.assertIsNone(result['llm_judge.scholar_claim_binding'])

    def test_cli_judge_preserves_null_through_response_validation(self):
        r=response();contract={'semantic_status_profile':'evidence-aware-v1','claim_review_keys':['scholar_claim_binding']}
        with patch.object(grading,'_exec_container_python',return_value=({'candidate_text':json.dumps(r,ensure_ascii=False)},'')):
            score, values, _=grading._grade_llm_rubric('fixture','冻结原分档',CRITERIA,'/trace.jsonl',judge_evidence=contract)
        self.assertIsNone(score);self.assertIsNone(values['scholar_claim_binding'])

    def test_cli_rules_judge_and_written_result_keep_null(self):
        _, values, notes=validate_semantic_response(response(),CRITERIA,claim_review_keys=['scholar_claim_binding'])
        with tempfile.TemporaryDirectory() as tmp, patch.object(grading,'_exec_container_grade',return_value=({'link':1.,'overall_score':1.},'')), patch.object(grading,'_grade_llm_rubric',return_value=(None,values,notes)):
            d=Path(tmp)
            actual=grading.run_grading('fixture','def grade(): pass',d,rubric_criteria=CRITERIA,
                grading_weights={'automated':.02,'llm_judge':.98},judge_evidence={'semantic_status_profile':'evidence-aware-v1'})
            self.assertIsNone(actual['overall_score']);self.assertEqual(json.loads((d/'score.json').read_text()),actual)

    def test_cli_summary_never_falls_back_to_known_checkpoints(self):
        _, values, _=validate_semantic_response(response(),CRITERIA,claim_review_keys=['scholar_claim_binding'])
        score=finalize_cli_score(1.,{'link':1.},values,{'automated':.02,'llm_judge':.98})
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            summary=grading.print_global_summary([{'task_id':'fixture','scores':score,'usage':{}}],Path(tmp),'fixture')
        self.assertEqual(summary['scored_task_count'],0)
        self.assertIsNone(summary['global_avg'])
        self.assertEqual(summary['unresolved_score_task_count'],1)

    def test_cli_failure_and_rule_failure_do_not_publish_zero(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(grading,'_exec_container_grade',return_value=({},'missing reference')):
            actual=grading.run_grading('fixture','broken',Path(tmp),rubric_criteria=CRITERIA,
                grading_weights={'automated':.02,'llm_judge':.98},write_error_score=True,
                judge_evidence={'semantic_status_profile':'evidence-aware-v1'})
        self.assertIsNone(actual['overall_score']);self.assertFalse(actual['_grading']['valid'])

    def test_legacy_numeric_protocol_is_unchanged(self):
        values,error=grading._validate_rubric_scores({'scores':{'known':0.,'scholar_claim_binding':1.}},CRITERIA)
        self.assertEqual(values,{'known':0.,'scholar_claim_binding':1.});self.assertEqual(error,'')

    def test_original_final_total_cap_is_shared_with_cli(self):
        _, values, notes=validate_semantic_response(response(1.),CRITERIA,claim_review_keys=['scholar_claim_binding'])
        policy={'mode':'final_total_cap','upper_bound':.49,'reasons':['unresolved_quality_presented_as_determined'],'version':'office026-v2-20261021'}
        raw={'overall_score':1.,'quality':1.,'_score_policy':policy}
        with tempfile.TemporaryDirectory() as tmp, patch.object(grading,'_exec_container_grade',return_value=(raw,'')), patch.object(grading,'_grade_llm_rubric',return_value=(1.,values,notes)):
            result=grading.run_grading('fixture','rules',Path(tmp),rubric_criteria=CRITERIA,
                grading_weights={'automated':.87,'llm_judge':.13},judge_evidence={'semantic_status_profile':'evidence-aware-v1'})
        self.assertEqual(result['overall_score'],.49)
        self.assertTrue(result['_grading']['valid'])
