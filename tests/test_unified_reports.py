import copy
import json
from pathlib import Path
import tempfile
import unittest

from src import unified_reports as reports
from src.e2e.common import E2EError, atomic_json, digest, file_sha256
from src.utils.task_parser import parse_task_md
from src.utils.eval_provenance import _path_tree_sha256
from src.e2e.artifacts import inventory


class UnifiedReportsTests(unittest.TestCase):
    def test_preflight_runs_all_renderers_without_mutating_snapshot_or_publishing(self):
        snapshot=reports.prepare(self.spec);before=copy.deepcopy(snapshot)
        checked=reports.preflight(snapshot)
        self.assertEqual(checked['schema'],reports.PREFLIGHT)
        self.assertEqual(checked['snapshot_sha256'],snapshot['snapshot_sha256'])
        self.assertIn('Agent能力对比',checked['sheet_order'])
        self.assertEqual(snapshot,before)
        self.assertFalse((self.root/'report.xlsx').exists())

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.sources = []
        self.task = self.root / 'task.md'
        self.task.write_text('''---
id: task1
name: 测试题
grading_type: automated
---
## Prompt
生成一份结果。
## Workspace Path
workspace/test
## Automated Checks
echo true
''')
        parsed = parse_task_md(self.task)
        self.exec_root, self.gt_root = self.root / 'exec', self.root / 'gt'
        for path in (self.exec_root, self.gt_root):
            path.mkdir();(path / 'data.txt').write_text('frozen input')
        provenance = {'task_id': 'task1', 'provenance_status': 'complete',
            'task_sha256': file_sha256(self.task),
            'workspace_exec_sha256': _path_tree_sha256(self.exec_root), 'ground_truth_sha256': _path_tree_sha256(self.gt_root)}
        parsed['_contract_provenance'] = provenance
        self.provenance = self.root / 'provenance.json';atomic_json(self.provenance, provenance)
        self.cli_task = self.root / 'task.json';atomic_json(self.cli_task, parsed)
        self.manifest = self.root / 'manifest.json'
        atomic_json(self.manifest, {'files': [{'path': 'task.json', 'sha256': file_sha256(self.cli_task)}]})
        for kind in ['cli', 'e2e']:
            rows = []
            for index, value in enumerate([0, 1], 1):
                path = self.root / f'{kind}-{index}.json'
                payload = ({'schema': 'wildclawbench.cli-score/v1', 'scores': {'overall_score': value},
                    'source_manifest_sha256': digest(json.loads(self.manifest.read_text()))} if kind == 'cli' else {
                    'identity': {'task_id': 'task1'}, 'execution': {'attempt_id': 'e-' + str(index)},
                    'result': {'valid': True, 'total_score': value}, 'evaluation': {'status': 'completed'}})
                atomic_json(path, payload)
                task_file = self.cli_task if kind == 'cli' else self.task
                rows.append({'task_id': 'task1', 'run_index': index, 'task_format': 'cli-json' if kind == 'cli' else 'markdown',
                    'task_file': {'path': str(task_file), 'sha256': file_sha256(task_file)},
                    'input_manifest': {'path': str(self.manifest), 'sha256': file_sha256(self.manifest)} if kind == 'cli' else None,
                    'provenance_file': {'path': str(self.provenance), 'sha256': file_sha256(self.provenance)} if kind == 'cli' else None,
                    'materials': {key: {'path': str(path), 'entries': inventory(path)} for key,path in
                        [('workspace_exec_sha256', self.exec_root), ('ground_truth_sha256', self.gt_root)]},
                    'score_file': {'path': str(path), 'sha256': file_sha256(path)}, 'score_status': 'valid', 'total_score': value,
                    'execution_attempt_id': 'e-' + str(index), 'execution_status': 'completed',
                    'metadata': {'category': 'category', 'difficulty': 'L1'}})
            self.sources.append({'id': kind, 'kind': kind, 'label': kind, 'roots': [str(self.root)],
                'dataset': {'id': 'same', 'release': None}, 'harness': {'id': kind, 'version': None},
                'model': {'requested_id': 'model', 'actual_id': None}, 'scorer': {'harness': 'judge'},
                'selection': {'kind': kind}, 'rows': rows})
        self.spec = {'schema': reports.SPEC, 'name': '<script>测试</script>', 'units': self.sources}

    def test_mixed_sources_case_first_mean_and_zero(self):
        snapshot = reports.prepare(self.spec)
        data = reports.build(snapshot)
        self.assertEqual(data['scope']['unit_count'], 2)
        self.assertEqual(data['scope']['task_run_count'], 4)
        self.assertEqual(data['units'][0]['score']['mean_score'], .5)
        self.assertNotIn('mean_score', data['overall']['score'])
        self.assertEqual(data['rounds'][0]['total_score'], 0)
        self.assertEqual(data['presentation']['tables']['用例对比']['rows'][0], ['task1', 50, 50, 0])

    def test_workflow_cross_harness_report_exports_in_all_formats(self):
        from openpyxl import load_workbook

        self.spec['name'] = 'Workflow 合成样本'
        for source in self.sources:
            source.update(scene='workflow', dataset={'id': 'wf50', 'release': 'wf50-platform-v1'})
        receipt = self.root / 'workflow-run.json'
        atomic_json(receipt, {'native_workflow_runs': [{'runId': 'run-1', 'agentCount': 2}],
                              'workflow_process_duration_seconds': 25.5,
                              'workflow_token_usage': {'includes_all_agents': True, 'input_tokens': 7,
                                                       'output_tokens': 3, 'total_tokens': 10}})
        self.sources[0]['rows'][0]['workflow_evidence'] = {
            'claude_receipt': {'path': str(receipt), 'sha256': file_sha256(receipt)},
        }
        output = self.root / 'workflow-report'
        reports.generate(reports.prepare(self.spec), output)
        report = json.loads((output / 'report.json').read_text())
        self.assertIn('Workflow 指标', (output / 'report.md').read_text())
        self.assertIn('Workflow 分类', (output / 'report.html').read_text())
        workbook = load_workbook(output / 'report.xlsx', read_only=True)
        self.addCleanup(workbook.close)
        self.assertIn('Workflow 逐题', workbook.sheetnames)
        self.assertEqual(report['presentation']['tables']['Workflow 指标']['rows'][0][-4:], [1, 7, 3, 10])
        self.assertEqual(report['presentation']['tables']['Workflow 指标']['rows'][0][5:11], [1, "1/2", 1, 25.5, 25.5, 25.5])

    def test_workflow_report_replays_paired_desktop_traces_and_cli_failures(self):
        for source in self.sources:
            source.update(scene='workflow', dataset={'id': 'wf50', 'release': 'wf50-platform-v1'})
        cli, base = self.sources
        base.update(harness={'id': 'astronstudio'}, unit_display={'tags': ['普通模式']})
        variant = copy.deepcopy(base)
        variant.update(id='e2e-workflow', unit_display={'tags': ['Workflow模式']})
        self.sources.append(variant)

        def stream(name, rows):
            path = self.root / name
            path.write_text(''.join(json.dumps(event) + '\n' for event in rows), encoding='utf-8-sig')
            return {'path': str(path), 'sha256': file_sha256(path)}

        head = {'type': 'session_meta', 'payload': {'id': 'main'}}
        tokens = {'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {
            'total_token_usage': {'input_tokens': 10, 'output_tokens': 2, 'total_tokens': 12}}}}
        plain = stream('plain.jsonl', [head, tokens])
        started = stream('start.jsonl', [head, {'type': 'event_msg', 'payload': {
            'type': 'workflow_started', 'run_id': 'native-01'}}, tokens])
        child = stream('child.jsonl', [{'type': 'session_meta', 'payload': {
            'id': 'child', 'parent_thread_id': 'main'}}, tokens])
        for source, logs in ((base, [plain]), (variant, [started, child])):
            source['rows'][0]['workflow_evidence'] = {
                'main_thread_id': 'main', 'astudio_trajectories': logs, 'complete': True}
        cli['rows'][0]['workflow_evidence'] = {'claude_stream': stream('chat.json', [
            {'type': 'system', 'session_id': 'cc', 'subtype': 'init', 'tools': ['Workflow']},
            {'type': 'assistant', 'session_id': 'cc', 'message': {'content': [
                {'type': 'tool_use', 'name': 'Workflow', 'id': 'call-1'}]}},
            {'type': 'user', 'session_id': 'cc', 'message': {'content': [
                {'type': 'tool_result', 'tool_use_id': 'call-1', 'is_error': True}]}},
            {'type': 'result', 'session_id': 'cc', 'is_error': False},
        ])}
        cli['rows'][0]['resources'] = {'total_tokens': 9}
        snapshot = reports.prepare(self.spec)
        data = reports.build(snapshot)
        self.assertEqual(data['presentation']['sheet_order'][:2], ['Workflow 指标', '触发分析'])
        self.assertEqual(data['presentation']['scenario'], 'workflow')
        units = {unit['unit_id']: unit for unit in data['units']}
        self.assertNotEqual(units['e2e']['label'], units['e2e-workflow']['label'])
        self.assertEqual(units['e2e-workflow']['workflow_summary']['rate'], 1)
        self.assertEqual(units['e2e']['workflow_summary']['rate'], 0)
        self.assertEqual(units['cli']['workflow_summary']['attempted_not_started'], 1)
        self.assertEqual(units['cli']['workflow_summary']['unverified'], 1)
        resources = {row['unit_id']: row['resource']['total_tokens'] for row in data['rounds'] if row['run_index'] == 1}
        self.assertEqual(resources['e2e-workflow']['value'], 24)
        self.assertIsNone(resources['cli']['value'])
        self.assertEqual(resources['cli']['known_subtotal'], 9)
        self.assertIn('尝试触发但未启动', reports.report_layouts.markdown(data))
        self.assertIn('native-01', reports.report_layouts.html(data))
        self.assertIn('触发分析', reports.preflight(snapshot)['sheet_order'])

    def test_confirmed_failure_counts_as_zero_for_cli_and_e2e(self):
        from src import confirmed_candidate_failure

        for unit in self.sources:
            item = unit['rows'][0]
            outcome = self.root / (unit['kind'] + '-failure.json')
            atomic_json(outcome, {
                'schema': confirmed_candidate_failure.SCHEMA, 'task_id': item['task_id'],
                'execution_attempt_id': item['execution_attempt_id'], 'execution_version': 1,
                'reason': '已核验原生失败', 'confirmed_by': 123, 'confirmed_at': '2026-12-08T12:00:00Z',
                'scores': {'overall_score': 0, '_grading': {'protocol': confirmed_candidate_failure.METHOD}},
            })
            item.update(score_file={'path': str(outcome), 'sha256': file_sha256(outcome)}, execution_status='failed')
            if unit['kind'] == 'cli':
                item.update(task_file=None, input_manifest=None, provenance_file=None)
            else:
                score_set = self.root / 'e2e-score-set.json'
                atomic_json(score_set, {'executions': [{'execution_key': 'exec-key',
                    'execution_attempt_id': item['execution_attempt_id'],
                    'candidate_failure': {'sha256': file_sha256(outcome)}}]})
                item.update(execution_key='exec-key', score_set_file={'path': str(score_set), 'sha256': file_sha256(score_set)})
        snapshot = reports.prepare(self.spec)
        data = reports.build(snapshot)
        for unit in data['units']:
            self.assertEqual(unit['score']['mean_score'], .5)
        self.assertEqual([row['judge']['protocol'] for row in data['rounds'] if row['execution_status'] == 'failed'],
                         [confirmed_candidate_failure.METHOD] * 2)

    def test_legacy_cli_report_keeps_only_the_identity_bound_failure_zero(self):
        from tools.report.lib.eval_dataset.result_files import discover_results

        root = self.root / 'legacy-input'
        for task, attempt in [('confirmed', 'cli-12-result-2-v1'), ('unconfirmed', 'other-attempt')]:
            folder = root / 'model/codex/category' / task / 'run-1'
            folder.mkdir(parents=True)
            atomic_json(folder / 'execution_status.json', {'status': 'error', 'exit_code': 1, 'task_id': task})
            atomic_json(folder / 'score.json', {'overall_score': 0,
                '_platform_source': {'task_run_id': 12, 'result_id': 2, 'execution_version': 1},
                'candidate_failure': {'schema': 'wildclawbench.confirmed-candidate-failure/v1',
                    'task_id': task, 'execution_version': 1, 'execution_attempt_id': attempt,
                    'confirmed_by': 123, 'reason': '核验原生失败'}})
        records = {row.task_id: row for row in discover_results([root]).records}
        self.assertTrue(records['confirmed'].usable)
        self.assertFalse(records['unconfirmed'].usable)

    def test_unit_names_use_frozen_configured_model_and_harness_only(self):
        model = {'requested_id': 'spark-x2.6', 'display_name': 'Spark-X2.6-1f109c1f',
                 'actual_id': None, 'verification_status': 'unavailable'}
        self.sources[0].update(model=model, harness={'id': 'claudecode', 'version': '2.1.330'})
        self.sources[1]['model'].update(actual_id='different-readback', verification_status='verified')
        snapshot = reports.prepare(self.spec)
        data = reports.build(snapshot)
        labels = data['presentation']['unit_labels']
        self.assertEqual(labels['cli'], 'spark-x2.6@Claude Code 2.1.330')
        self.assertEqual(labels['e2e'], 'model@e2e')
        self.assertEqual(data['units'][0]['model'], model)
        self.assertIn('2.1.330', data['presentation']['unit_metadata'][0][3])
        self.assertIn('different-readback', data['presentation']['unit_metadata'][1][-1])
        self.assertIn('spark-x2.6@Claude Code 2.1.330', reports.report_layouts.markdown(data))

    def test_batch_tags_are_frozen_display_only_for_mixed_sources(self):
        previous = reports.prepare(self.spec)
        self.sources[0]['unit_display'] = {'tags': ['测试|一']}
        self.sources[1]['unit_display'] = {
            'model': 'Spark-X2.6', 'harness': 'AStudio', 'tags': ['替换 ACode + libexec', '新版系统提示词']}
        snapshot = reports.prepare(self.spec)
        self.assertEqual(snapshot['dataset'], previous['dataset'])
        self.assertEqual(snapshot['comparison'], previous['comparison'])
        self.assertNotEqual(snapshot['snapshot_sha256'], previous['snapshot_sha256'])
        data = reports.build(snapshot)
        labels = {'cli': 'model@cli-测试|一', 'e2e': 'Spark-X2.6@AStudio-替换 ACode + libexec-新版系统提示词'}
        self.assertEqual(data['presentation']['unit_labels'], labels)
        self.assertEqual(reports.preflight(snapshot)['unit_labels'], labels)
        self.assertEqual(data['presentation']['tables']['用例对比']['headers'][1:3], list(labels.values()))
        self.assertIn(r'model@cli-测试\|一', reports.report_layouts.markdown(data))
        self.assertIn(labels['e2e'], reports.report_layouts.html(data))
        self.assertEqual([row['total_score'] for row in data['rounds']], [0, 1, 0, 1])

    def test_reused_execution_resources_are_not_double_counted_or_selected_by_high_value(self):
        first=copy.deepcopy(self.sources[0])
        for row in first['rows']:row['resources']={'total_tokens':10}
        second=copy.deepcopy(first);second.update(id='second-score-group',label='second')
        spec={**self.spec,'units':[first,second]}
        data=reports.build(reports.prepare(spec))
        self.assertEqual(data['overall']['resources']['total_tokens']['total'],20)
        second['rows'][1]['resources']['total_tokens']=20
        data=reports.build(reports.prepare(spec))
        self.assertIsNone(data['overall']['resources']['total_tokens']['total'])
        self.assertEqual(data['overall']['resources']['total_tokens']['known_subtotal'],10)
        self.assertTrue(data['comparison']['resource_conflicts'])

    def freeze_link(self, target='data.txt'):
        link=self.exec_root/'original-link';link.symlink_to(target)
        provenance=json.loads(self.provenance.read_text())
        provenance['workspace_exec_sha256']=_path_tree_sha256(self.exec_root)
        atomic_json(self.provenance,provenance)
        task=json.loads(self.cli_task.read_text());task['_contract_provenance']=provenance
        atomic_json(self.cli_task,task)
        atomic_json(self.manifest,{'files':[{'path':'task.json','sha256':file_sha256(self.cli_task)}]})
        for source in self.sources:
            for row in source['rows']:
                if source['kind']=='cli':
                    row['provenance_file']['sha256']=file_sha256(self.provenance)
                    row['task_file']['sha256']=file_sha256(self.cli_task)
                    row['input_manifest']['sha256']=file_sha256(self.manifest)
                    score=Path(row['score_file']['path']);receipt=json.loads(score.read_text())
                    receipt['source_manifest_sha256']=digest(json.loads(self.manifest.read_text()))
                    atomic_json(score,receipt);row['score_file']['sha256']=file_sha256(score)
                else:
                    row['materials']['workspace_exec_sha256']['entries']=inventory(self.exec_root,allow_symlinks=True)
        return link

    def test_declared_relative_and_dangling_links_keep_cross_platform_fingerprints(self):
        for target in ('data.txt','missing-frozen-target'):
            with self.subTest(target=target):
                link=self.freeze_link(target)
                before=link.lstat()
                snapshot=reports.prepare(self.spec)
                self.assertEqual(snapshot['task_ids'],['task1'])
                self.assertEqual(snapshot['units'][0]['rows'][0]['task_definition']['materials'],
                                 snapshot['units'][1]['rows'][0]['task_definition']['materials'])
                self.assertEqual(link.readlink(),Path(target))
                self.assertEqual(link.lstat().st_mtime_ns,before.st_mtime_ns)
                link.unlink()

    def test_link_target_drift_and_uncontained_links_are_rejected(self):
        link=self.freeze_link();link.unlink();link.symlink_to('other-in-workspace')
        with self.assertRaisesRegex(ValueError,'REPORT_MATERIAL_DRIFT'):
            reports.prepare(self.spec)
        link.unlink();link.symlink_to('../outside-workspace')
        with self.assertRaisesRegex(E2EError,'WORKSPACE_LINK_TARGET_OUTSIDE'):
            reports.prepare(self.spec)

    def test_undeclared_links_and_task_file_links_remain_rejected(self):
        link=self.exec_root/'not-in-frozen-inventory';link.symlink_to('data.txt')
        with self.assertRaisesRegex(E2EError,'UNSUPPORTED_ARTIFACT_TYPE'):
            reports.prepare(self.spec)
        link.unlink()
        original=self.task.with_name('original-task.md');self.task.rename(original);self.task.symlink_to(original.name)
        with self.assertRaisesRegex(ValueError,'REPORT_SOURCE_PATH_INVALID'):
            reports.prepare(self.spec)

    def test_legacy_link_entries_verify_target_bytes_using_frozen_size_and_sha(self):
        link=self.freeze_link()
        for row in self.sources[1]['rows']:
            for entry in row['materials']['workspace_exec_sha256']['entries']:
                if entry['kind']=='symlink':entry.pop('target')
        reports.prepare(self.spec)
        link.unlink();link.symlink_to('different-target')
        with self.assertRaisesRegex(ValueError,'REPORT_MATERIAL_DRIFT'):
            reports.prepare(self.spec)

    def test_errors_and_missing_never_become_zero(self):
        row = self.sources[0]['rows'][1]
        row.update(score_status='evaluation_error', total_score=None, error='judge failure')
        data = reports.build(reports.prepare(self.spec))
        self.assertEqual(next(unit for unit in data['units'] if unit['unit_id']=='cli')['score']['mean_score'], 0)
        missing=next(row for row in data['rounds'] if row['unit_id']=='cli' and row['run_index']==2)
        self.assertIsNone(missing['total_score'])
        self.assertEqual(missing['score_status'], 'evaluation_error')

    def test_all_tables_and_excel_follow_overall_unit_rank_without_mutating_sources(self):
        from openpyxl import load_workbook
        snapshot=reports.prepare(self.spec)
        base=copy.deepcopy(snapshot['units'][0])
        units=[]
        for identifier,label,scores in [('zero','零分',[0,0]),('missing','未评分',[None,None]),
                                        ('low','低分',[.2,.2]),('z-tie','同分Z',[.9,.9]),('a-tie','同分A',[.9,.9])]:
            unit=copy.deepcopy(base);unit.update(id=identifier,label=label)
            unit['model']['requested_id']=identifier
            for row,score in zip(unit['rows'],scores,strict=True):
                row.update(unit_id=identifier,total_score=score,score_status='valid' if score is not None else 'unscored')
            units.append(unit)
        snapshot['units']=units
        snapshot['dataset'], snapshot['version_comparison'], _ = reports.report_versions.summarize(units)
        snapshot['comparison']=reports.comparison_validity.assess(units)
        snapshot.pop('snapshot_sha256');snapshot['snapshot_sha256']=digest(snapshot)
        before=copy.deepcopy(snapshot)
        data=reports.build(snapshot)
        ids=['a-tie','z-tie','low','zero','missing'];labels=['同分A','同分Z','低分','零分','未评分']
        self.assertEqual([unit['unit_id'] for unit in data['units']],ids)
        canonical=[data['presentation']['unit_labels'][key] for key in ids]
        for name,view in data['presentation']['tables'].items():
            if name=='用例对比':
                self.assertEqual(view['headers'][1:-1],canonical)
                self.assertEqual(view['rows'][0][1:-1],[90,90,20,0,None])
            elif name in {'总览','分类对比','Agent能力对比','难度对比','模态对比'}:
                self.assertEqual(list(dict.fromkeys(row[0] for row in view['rows'])),canonical,name)
            elif name not in {'效率对比','工具调用对比'}:
                wanted=ids if name=='来源索引' else canonical
                self.assertEqual(list(dict.fromkeys(row[0] for row in view['rows'])),wanted,name)
        output=self.root/'ranked.xlsx';reports.general.xlsx(data,output)
        book=load_workbook(output)
        for name in data['presentation']['sheet_order']:
            view=data['presentation']['tables'][name]
            cursor=1
            for block in view.get('render_blocks',[{'view':view}]):
                matrix=block['view'];sheet=book[name]
                header=next(index for index in range(cursor,sheet.max_row+1)
                    if [sheet.cell(index,col+1).value for col in range(len(matrix['headers']))]==matrix['headers'])
                actual=[list(row) for row in sheet.iter_rows(min_row=header+1,max_row=header+len(matrix['rows']),max_col=len(matrix['headers']),values_only=True)]
                expected=[[('-' if value is None else None if value=='' else value) for value in row] for row in matrix['rows']]
                self.assertEqual(actual,expected,name+' / '+str(block.get('title')))
                cursor=header+len(matrix['rows'])+1
        self.assertEqual(snapshot,before)

    def test_leadership_report_includes_all_published_general_main_tables(self):
        from src.report_layouts import markdown
        data=reports.build(reports.prepare(self.spec));p=data['presentation']
        self.assertEqual(p['schema_version'],'wildclawbench.leadership-presentation/v2')
        self.assertEqual(p['sheet_order'][:7],['总览','效率对比','分类对比','难度对比','Agent能力对比','模态对比','工具调用对比'])
        self.assertEqual(p['tables']['总览']['headers'][:13],['模型@Harness','总平均分','用例数','正常完成数','执行错误数','评测异常数','完成率','有效评分数','未评分数','总 Token','总请求数','工具调用数','总任务耗时(s)'])
        titles=[block['title'] for block in p['tables']['效率对比']['render_blocks']]
        self.assertTrue(any('Token' in str(title) for title in titles))
        self.assertTrue(any('耗时' in str(title) for title in titles))
        self.assertIn('普通输入 Token',p['tables']['效率对比']['headers'])
        text=markdown(data)
        for chapter in ['一、总览','二、分类维度','三、Agent能力','四、难度等级','五、模态对比','六、效率与资源','七、工具调用']:
            self.assertIn('## '+chapter,text)
        self.assertIn('### 任务耗时对比',text)

    def test_configuration_discloses_inherited_case_template_identity(self):
        snapshot = reports.prepare(self.spec)
        for unit in snapshot['units']:
            unit['scorer']['transport'] = 'api'
            if unit['kind'] == 'e2e':
                unit['scorer']['judge_template'] = {'template_revision_id': 2, 'template_sha256': 'b' * 64}
            for row in unit['rows']:
                row['judge'] = {'protocol': 'managed-case-score/v1', 'template_revision_id': 2,
                                'template_sha256': 'a' * 64}
        snapshot.pop('snapshot_sha256')
        snapshot['snapshot_sha256'] = digest(snapshot)
        table = reports.build(snapshot)['presentation']['tables']['评分配置']
        self.assertEqual(table['rows'][0][7:9], ['2', 'a' * 64])
        self.assertEqual(table['rows'][1][7:9], [2, 'a' * 64])
        self.assertEqual(table['rows'][0][2], '大模型 API')

    def test_mixed_judge_session_modes_are_visible_in_the_unified_report(self):
        for source in self.sources:
            source['scorer']['judge_session_mode'] = 'per_case' if source['kind'] == 'e2e' else 'per_request'
        table = reports.build(reports.prepare(self.spec))['presentation']['tables']['评分配置']
        column = table['headers'].index('裁判会话组织方式')
        self.assertEqual({row[column] for row in table['rows']}, {'按用例组织会话', '按裁判请求组织会话'})
        self.assertTrue(any('包含不同的裁判会话组织方式' in note for note in table['notes']))

    def test_version_and_contract_differences_are_advisory_but_task_identity_is_verified(self):
        self.sources[1]['dataset']['release'] = 'different'
        snapshot = reports.prepare(self.spec)
        self.assertTrue(snapshot['version_comparison']['mixed'])
        reports.preflight(snapshot)
        self.sources[1]['dataset']['release'] = None
        self.sources[1]['rows'][0]['task_id'] = 'other'
        with self.assertRaisesRegex(ValueError, 'IDENTITY_MISMATCH'):
            reports.prepare(self.spec)
        self.sources[1]['rows'][0]['task_id'] = 'task1'
        task = json.loads(self.cli_task.read_text());task['automated_checks'] = 'changed'
        atomic_json(self.cli_task, task)
        atomic_json(self.manifest, {'files': [{'path': 'task.json', 'sha256': file_sha256(self.cli_task)}]})
        for row in self.sources[0]['rows']:
            row['task_file']['sha256'] = file_sha256(self.cli_task)
            row['input_manifest']['sha256'] = file_sha256(self.manifest)
            receipt = json.loads(Path(row['score_file']['path']).read_text())
            receipt['source_manifest_sha256'] = digest(json.loads(self.manifest.read_text()))
            atomic_json(Path(row['score_file']['path']), receipt)
            row['score_file']['sha256'] = file_sha256(Path(row['score_file']['path']))
        snapshot = reports.prepare(self.spec)
        self.assertIn('规则检查', snapshot['version_comparison']['differences'][0]['fields'])
        reports.preflight(snapshot)

    def test_input_and_snapshot_drift_fail_closed(self):
        snapshot = reports.prepare(self.spec)
        snapshot['units'][0]['rows'][0]['total_score'] = .8
        with self.assertRaisesRegex(ValueError, 'SNAPSHOT_DRIFT'):
            reports.build(snapshot)
        self.task.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'SOURCE_DRIFT'):
            reports.prepare(self.spec)

    def test_duplicate_rounds_and_sources_are_rejected(self):
        self.sources[0]['rows'].append(copy.deepcopy(self.sources[0]['rows'][0]))
        with self.assertRaisesRegex(ValueError, 'ROUND_DUPLICATE'):
            reports.prepare(self.spec)
        self.sources[0]['rows'].pop()
        self.spec['units'].append(copy.deepcopy(self.sources[0]))
        with self.assertRaisesRegex(ValueError, 'SOURCE_DUPLICATE'):
            reports.prepare(self.spec)

    def test_offline_replay_and_artifacts_are_hash_bound(self):
        from openpyxl import load_workbook
        snapshot = reports.prepare(self.spec)
        output = self.root / 'report'
        receipt = reports.generate(snapshot, output)
        self.assertEqual(set(receipt['artifacts']), {'json', 'md', 'html', 'xlsx', 'snapshot'})
        self.assertNotIn('<script>测试</script>', (output / 'report.html').read_text())
        self.assertEqual(load_workbook(output / 'report.xlsx')['总览']['B2'].value, 50)
        self.assertEqual(reports.generate(snapshot, output), receipt)
        # Replay only the normalized frozen snapshot; no mutable originals read.
        self.task.unlink();self.cli_task.unlink()
        replay = self.root / 'replay'
        reports.generate(snapshot, replay)
        first = json.loads((output / 'report.json').read_text())
        second = json.loads((replay / 'report.json').read_text())
        self.assertEqual(first['presentation'], second['presentation'])
        (output / 'report.xlsx').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'ARTIFACT_DRIFT'):
            reports.generate(snapshot, output)


if __name__ == '__main__':
    unittest.main()
