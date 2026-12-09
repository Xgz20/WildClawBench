import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.e2e.common import digest, file_sha256
from src.e2e.general_reports import build_report, report_module, _unavailable_row


class ReportScopeTests(unittest.TestCase):
    def test_partial_scoring_does_not_shrink_frozen_execution_scope(self):
        core,_=report_module()
        tasks=[{'task_id':'case'+str(i),'name':'case'+str(i),'scene':'general','category':'office','difficulty':'easy','modality':'pure-text','dataset':{'id':'d','digest':'same'}} for i in range(3)]
        unit={'unit_id':'u','scene':'general','harness':'astronstudio','model':'sut','reasoning_effort':'high','task_ids':[t['task_id'] for t in tasks]}
        manifest={'units':[unit],'tasks':tasks}
        items=[{'key':t['task_id'],'task_id':t['task_id'],'unit_id':'u','run_index':1,'attempt_id':'exec-'+t['task_id'],'phase':'COMPLETED'} for t in tasks]
        class Store:
            def __init__(self,root):pass
            def rows(self):return items
        def source_row(reader,source,item,task,original,result,target):
            row=_unavailable_row(reader,item,task,original,None)
            if item['task_id']=='case0':row.update(score_status='valid',total_score=0.0)
            return row
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);result=root/'result.json'
            result.write_text(json.dumps({'schema':'wildclawbench.headless-score-set/v1','source_batch_root':str(root/'batch'),'batch_id':'original',
                'batch_manifest_sha256':digest(manifest),'summary':{'containers_held':0},'config':{'harness':'codex','model':'judge','reasoning_effort':'high','concurrency':2},
                'executions':[{'execution_key':'case0','unit_id':'u','run_index':1,'agent_used':True}]}))
            definition={'id':'r','sources':[{'id':'1','result_file':str(result),'result_sha256':file_sha256(result),'unit_id':'u','run_index':1}]}
            with patch('src.e2e.general_reports.load_batch',return_value=manifest),patch('src.e2e.general_reports.BatchStore',Store),patch('src.e2e.general_reports.verify_ready'),patch('src.e2e.general_reports._source_row',side_effect=source_row):
                data=build_report(definition,root/'report')
            self.assertEqual(data['scope']['task_run_count'],3)
            score=data['units'][0]['score']
            self.assertEqual(score['valid_zero_score_count'],1)
            self.assertEqual(score['mean_score'],0.0)
            self.assertEqual(score['unscored_count'],2)
            self.assertEqual(score['score_denominator'],1)

    def test_standalone_report_uses_experience_and_effect_scores_in_both_round_modes(self):
        from src.confirmed_candidate_failure import SCHEMA, METHOD
        from src.e2e import general_reports

        task = {'task_id': 'case', 'name': 'case', 'scene': 'general', 'category': 'office',
                'difficulty': 'L1', 'modality': 'pure-text', 'dataset': {'id': 'd', 'digest': 'same'}}
        unit = {'unit_id': 'u', 'scene': 'general', 'harness': 'astudio', 'model': 'sut', 'task_ids': ['case']}
        manifest = {'units': [unit], 'tasks': [task]}
        receipt = {'schema': SCHEMA, 'task_id': 'case', 'execution_attempt_id': 'old', 'execution_version': 1,
                   'confirmed_by': 7, 'confirmed_at': '2026-12-09', 'reason': '核验中断',
                   'scores': {'overall_score': 0, '_grading': {'protocol': METHOD}}}
        history = [{'version': 1, 'attempt_id': 'old', 'outcome': 'candidate_failure', 'confirmation': receipt},
                   {'version': 2, 'attempt_id': 'fixed', 'outcome': 'completed'}]
        item = {'key': 'k', 'task_id': 'case', 'unit_id': 'u', 'run_index': 1, 'phase': 'COMPLETED',
                'attempt_id': 'fixed', 'execution_version': 2}
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            file = root / 'scores.json'
            file.write_text(json.dumps({'schema': 'wildclawbench.headless-score-set/v1', 'batch_id': 'b',
                'source_batch_root': str(root), 'batch_manifest_sha256': digest(manifest), 'config': {},
                'summary': {'containers_held': 0}, 'executions': [{'execution_key': 'k', 'unit_id': 'u',
                    'run_index': 1, 'execution_attempt_id': 'fixed', 'retry_attempts': history}]}))
            source = {'id': '1', 'unit_id': 'u', 'run_index': 1, 'result_file': str(file),
                      'result_sha256': file_sha256(file), 'retry_policy': 'wildclawbench.candidate-retries/v1'}
            with patch.object(general_reports, 'load_batch', return_value=manifest), patch.object(general_reports, 'BatchStore') as store, patch.object(general_reports, 'verify_ready'), patch.object(general_reports, '_source_row') as get_row:
                store.return_value.rows.return_value = [item]
                for grouped in [False, True]:
                    row = _unavailable_row(report_module()[0], item, task, unit, None)
                    row.update(execution_status='completed', score_status='valid', total_score=.8)
                    get_row.return_value = row
                    data = build_report({'id': 'r', 'sources': [source], 'group_rounds': grouped}, root / str(grouped))
                    self.assertEqual(data['units'][0]['score']['mean_score'], .8)
                    self.assertEqual(data['units'][0]['retry_summary']['experience_mean'], 0)
                    self.assertIn('原生执行体验对比', general_reports.markdown(data))
                    self.assertIn('任务效果对比', general_reports.standalone_html(data))
                    general_reports.xlsx(data, root / 'report.xlsx')
