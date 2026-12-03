import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from src.comparison_validity import assess,runtime_identity,rank_sensitivity
from src.scoring_calibration import paired,golden_check


def unit(identifier='one',scores=(.8,.8),platform='linux',version='1.0'):
    profile={'transport':'docker-cli','harness':'codex','model':'judge','cli_version':'0.172.0',
             'image_id':'sha256:frozen','reader_revision':'frozen-reader'}
    return {'id':identifier,'harness':{'version':version,'platform':platform},'scorer':profile,'rows':[
        {'unit_id':identifier,'task_id':f't{i}','execution_attempt_id':f'{identifier}-e{i}',
         'score_status':'valid','total_score':score,'execution_status':'completed',
         'conditions':{'candidate_sha256':f'candidate-{i}','client_version':version,'client_version_status':'observed',
                       'actual_prompt_bound':True,'prompt_adaptation':{'profile':'v2'},
                       'scoring_runtime':runtime_identity(profile)}} for i,score in enumerate(scores)]}


class ComparisonValidityTests(unittest.TestCase):
    def test_mixed_profiles_and_versions_are_qualified_without_changing_scores(self):
        a,b=unit(),unit('two',platform='windows');b['rows'][0]['conditions']['declared_client_version']='old'
        b['rows'][1]['conditions']['scoring_runtime']=runtime_identity({**b['scorer'],'cli_version':'old'})
        before=copy.deepcopy([a,b]);result=assess([a,b]);codes={w['code'] for w in result['warnings']}
        self.assertTrue({'CLIENT_VERSION_CONFLICT','CROSS_PLATFORM','MIXED_SCORING_RUNTIME'}<=codes)
        self.assertEqual(before,[a,b])

    def test_missing_fields_stay_unknown_and_secret_values_are_not_exported(self):
        identity=runtime_identity({'harness':'codex','api_key':'must-not-export','base_url':'https://secret-endpoint'})
        self.assertIn('reader_revision',identity['missing_fields'])
        self.assertNotIn('must-not-export',str(identity));self.assertNotIn('secret-endpoint',str(identity))

    def test_installed_and_collector_versions_are_not_silently_collapsed(self):
        a=unit()
        for r in a['rows']:r['conditions']['collector_client_version']='0.9'
        result=assess([a])['units'][0]
        self.assertEqual(result['client_versions'],['0.9','1.0'])
        self.assertEqual(result['client_version_status'],'conflicting_records')

    def test_advisory_client_conflict_survives_report_projection(self):
        from src.e2e.common import atomic_json, file_sha256
        from src.unified_reports import _conditions

        source = unit(platform='windows')
        with tempfile.TemporaryDirectory() as directory:
            source['roots'] = [directory]
            record, collector = (Path(directory)/name for name in ('record.json', 'collector.json'))
            atomic_json(record, {'harness': {'version': '3.6.3'}})
            for status, expected in [('unavailable', 'recorded'), ('conflicting_records', 'conflicting_records')]:
                with self.subTest(status=status):
                    atomic_json(collector, {'product_version': '3.6.3', 'client_identity_check': {'status': status}})
                    conditions = _conditions(source, {
                        key: {'path': str(path), 'sha256': file_sha256(path)}
                        for key, path in [('execution_record', record), ('collector_identity_file', collector)]
                    }, {}, [])
                    for row in source['rows']:
                        row['conditions'] = conditions
                    result = assess([source])['units'][0]
                    self.assertEqual(result['client_version_status'], expected)
                    self.assertTrue(all(row['total_score'] == .8 for row in source['rows']))

    def test_repeated_scores_of_one_execution_are_not_counted_as_repeated_execution(self):
        a=unit();a['rows'].append(copy.deepcopy(a['rows'][0]));result=assess([a])['units'][0]
        self.assertEqual(result['unique_executions'],2);self.assertEqual(result['repeated_execution_tasks'],0)

    def test_leave_one_task_out_is_diagnostic_and_never_fills_missing_scores(self):
        a,b=unit(scores=(1,.2)),unit('two',scores=(.3,.8));before=copy.deepcopy([a,b])
        result=rank_sensitivity([a,b]);self.assertEqual(result['adjacent_pairs'][0]['single_task_reversal_count'],1)
        self.assertEqual(before,[a,b]);a['rows'][0].update(score_status='evaluation_error',total_score=None)
        self.assertEqual(rank_sensitivity([a,b])['status'],'unavailable')

    def test_same_execution_is_required_and_candidate_changes_are_not_judge_bias(self):
        a=unit();b=copy.deepcopy(a);b['rows'][0]['total_score']=.6
        result=paired({'units':[a]},{'units':[b]})
        self.assertEqual(result['verified_pairs'],2);self.assertAlmostEqual(result['paired_mean_delta_100'],-10)
        b['rows'][0]['conditions']['candidate_sha256']='different'
        result=paired({'units':[a]},{'units':[b]});self.assertEqual(result['verified_pairs'],1)
        self.assertEqual(result['unverified'][0]['reason'],'candidate_changed')
        self.assertEqual(paired({'units':[a]},{'units':[unit('new-run')]})['verified_pairs'],0)

    def test_golden_corpus_detects_false_full_score_and_does_not_treat_error_as_zero(self):
        a=unit(scores=(1,0));corpus={'schema':'wildclawbench.scoring-golden-corpus/v1','evidence_scope':'artifact_only','cases':[
            {'task_id':'t0','candidate_sha256':'candidate-0','expected_score':0},
            {'task_id':'t1','candidate_sha256':'candidate-1','expected_score':0}]}
        result=golden_check(corpus,{'units':[a]});self.assertEqual(result['status'],'FAIL')
        self.assertFalse(result['cases'][0]['pass']);self.assertTrue(result['cases'][1]['pass'])
        a['rows'][1].update(score_status='evaluation_error',total_score=None)
        self.assertIsNone(golden_check(corpus,{'units':[a]})['cases'][1]['actual_score'])

    def test_process_rubric_golden_requires_a_bound_trace_not_just_same_files(self):
        corpus={'schema':'wildclawbench.scoring-golden-corpus/v1','cases':[
            {'task_id':'t0','candidate_sha256':'candidate-0','expected_score':.8}]}
        with self.assertRaisesRegex(ValueError,'EXECUTION_EVIDENCE_REQUIRED'):
            golden_check(corpus,{'units':[unit()]})
        corpus['cases'][0]['evidence_sha256']='trace'
        self.assertEqual(golden_check(corpus,{'units':[unit()]})['status'],'FAIL')

    def test_actual_offline_cli_seals_input_hashes_and_refuses_overwriting_an_audit(self):
        root=Path(__file__).resolve().parents[1]
        a=unit();b=copy.deepcopy(a);b['rows'][0]['total_score']=.6
        golden={'schema':'wildclawbench.scoring-golden-corpus/v1','evidence_scope':'artifact_only','cases':[
            {'task_id':'t0','candidate_sha256':'candidate-0','expected_score':.6}]}
        with tempfile.TemporaryDirectory() as temporary:
            p=Path(temporary)
            for name,value in [('before',{'units':[a]}),('after',{'units':[b]}),('golden',golden)]:
                (p/(name+'.json')).write_text(json.dumps(value))
            command=[sys.executable,'-I',str(root/'eval/audit_scoring_calibration.py'),'--baseline',str(p/'before.json'),
                     '--candidate',str(p/'after.json'),'--golden',str(p/'golden.json'),'--output',str(p/'audit.json')]
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            audit=json.loads((p/'audit.json').read_text());sealed=(p/'audit.json').read_bytes()
            self.assertEqual(audit['paired']['verified_pairs'],2);self.assertEqual(audit['golden']['status'],'PASS')
            self.assertFalse(audit['new_execution_or_judging'])
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            self.assertEqual((p/'audit.json').read_bytes(),sealed)


if __name__=='__main__':unittest.main()
