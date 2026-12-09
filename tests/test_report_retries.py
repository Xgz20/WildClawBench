import copy
import unittest

from src import confirmed_candidate_failure as cf, report_retries as retries


def chain(*outcomes, case='task', score=.8):
    history = []
    for version, outcome in enumerate(outcomes, 1):
        attempt_id = f'{case}-{version}'
        entry = {'version': version, 'attempt_id': attempt_id, 'outcome': outcome}
        if outcome == 'candidate_failure':
            entry['confirmation'] = {'schema': cf.SCHEMA, 'task_id': case, 'execution_version': version,
                'execution_attempt_id': attempt_id, 'confirmed_by': 1, 'confirmed_at': '2026-12-09',
                'reason': '已核验原生终态', 'scores': {'overall_score': 0, '_grading': {'protocol': cf.METHOD}}}
        history.append(entry)
    selected = retries.effective_attempts(history)[-1]
    return {'task_id': case, 'retry_attempts': history, 'execution_version': selected['version'],
            'execution_attempt_id': selected['attempt_id'], 'score_status': 'valid',
            'execution_status': 'failed' if selected.get('confirmation') else 'completed',
            'evaluation': {'candidate_failure': selected.get('confirmation')},
            'total_score': 0 if selected.get('confirmation') else score}


class RetryViews(unittest.TestCase):
    def test_denominators_and_case_first_zero(self):
        f, ok, skipped = 'candidate_failure', 'completed', 'unconfirmed'
        cases = [
            [chain(skipped, f, skipped, ok), chain(ok)], [chain(f, f, f, ok)],
            [chain(f, skipped, f, f, f)], [chain(ok, score=0)],
        ]
        tasks = [{'unit_id': 'u', 'task_id': str(i), 'rounds': rows, 'total_score': rows[0]['total_score']} for i, rows in enumerate(cases)]
        for task in tasks:
            for idx,row in enumerate(task['rounds'], 1):
                row['run_index'] = idx
                retries.validate(row)
        data = {'tasks': tasks, 'units': [{'unit_id': 'u', 'score': {'mean_score': .4, 'valid_score_count': 4}}],
                'semantics': {}, 'presentation': {'unit_labels': {'u': 'model@harness'}, 'tables': {'总览': {
                    'render_blocks': [{'view': {'headers': ['比较对象','总平均分'], 'rows': [['model@harness',40]]}}]}}}}
        data['presentation']['tables']['分轮明细'] = {'render_blocks': []}
        retries.add_overview(data, '总览')
        result = data['units'][0]['retry_summary']
        self.assertEqual(result['affected_cases'], 3)
        self.assertEqual(result['unfinished_cases'], 1)
        self.assertEqual(result['recovered_on_retry'], [1,0,1])
        self.assertEqual(result['exhausted_rounds'], 1)
        self.assertEqual(result['experience_mean'], 0)
        self.assertEqual([(s['failed'], s['attempted']) for s in result['slots']], [(3,5),(2,3),(2,2),(1,2)])
        self.assertEqual([t['total_score'] for t in tasks], [.8,.8,0,0])
        self.assertEqual([b['title'] for b in data['presentation']['tables']['总览']['render_blocks']],
                         ['原生执行体验对比','任务效果对比'])

    def test_receipt_and_first_success_are_version_bound(self):
        row = chain('candidate_failure', 'completed', 'completed')
        retries.validate(row)
        wrong = copy.deepcopy(row)
        wrong['retry_attempts'][0]['confirmation']['execution_version'] = 3
        with self.assertRaisesRegex(ValueError, 'RECEIPT_INVALID'):
            retries.validate(wrong)
        row['execution_version'] = 3
        with self.assertRaisesRegex(ValueError, 'HISTORY_INVALID'):
            retries.validate(row)

    def test_older_runs_beyond_budget_cannot_replace_final_zero(self):
        row = chain('unconfirmed', 'candidate_failure', 'unconfirmed', *['candidate_failure'] * 3, 'completed')
        self.assertEqual(row['execution_version'], 6)
        self.assertEqual(row['total_score'], 0)
        retries.validate(row)
        self.assertEqual(len(retries.effective_attempts(row['retry_attempts'])), 4)

    def test_comparison_uses_each_units_frozen_limit(self):
        tasks, units = [], []
        for limit in [1, 2, 3]:
            unit = str(limit)
            row = chain(*(['candidate_failure'] * 3), 'completed')
            history = row['retry_attempts']
            result = retries.effective_attempts(history, limit)[-1]
            score = 0 if result.get('confirmation') else .8
            row.update(candidate_retry_limit=limit, run_index=1, execution_version=result['version'],
                       execution_attempt_id=result['attempt_id'], execution_status='failed' if score == 0 else 'completed',
                       evaluation={'candidate_failure': result.get('confirmation')}, total_score=score)
            retries.validate(row)
            tasks.append({'unit_id': unit, 'task_id': 'task', 'rounds': [row], 'total_score': score})
            units.append({'unit_id': unit, 'score': {'valid_score_count': 1, 'mean_score': score}})
        experience, effect, _ = retries.overview_tables({'tasks': tasks, 'units': units}, {u['unit_id']: u['unit_id'] for u in units})
        self.assertEqual([u['retry_summary']['exhausted_rounds'] for u in units], [1, 1, 0])
        self.assertEqual([len(u['retry_summary']['slots']) for u in units], [2, 3, 4])
        self.assertEqual([r[1] for r in effect['rows']], [0, 0, 80])
        self.assertIn('第 3 次重跑被测异常率', experience['headers'])
