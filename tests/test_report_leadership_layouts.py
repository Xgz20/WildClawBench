import copy
import json
from pathlib import Path
import tempfile
import unittest

from src import unified_reports as reports, report_web, report_layouts
from src.e2e.artifacts import inventory
from src.e2e.preparation import canonical_script
from src.e2e.common import atomic_json, digest, file_sha256
from tests import test_unified_reports as fixtures


class GeneralLayoutTests(unittest.TestCase):
    def test_regression_and_real_work_use_independent_seven_and_five_dimensions(self):
        fixture=fixtures.UnifiedReportsTests();fixture.setUp()
        self.addCleanup(fixture.temporary.cleanup)
        core,_=reports.general.report_module();reference=core.report_views.load_references()
        for profile,field,other,expected in [('seven','capabilities','capabilities5',9),('five','capabilities5','capabilities',7)]:
            with self.subTest(profile=profile):
                snapshot=reports.prepare(fixture.spec);unit=snapshot['units'][0]
                task=next(key for key in reference[field] if key not in reference[other])
                mapping=reference[field][task]
                for row in unit['rows']:
                    row['task_id']=task;row['task_definition']['task_id']=task
                    row['checkpoints']['values']={key:.6 for key in mapping}
                    for key in mapping:
                        if key.endswith('_earned'):row['checkpoints']['values'][key[:-7]+'_max']=1
                snapshot['units']=[unit];snapshot['task_ids']=[task]
                snapshot['comparison']=reports.comparison_validity.assess(snapshot['units'])
                snapshot['dataset'],snapshot['version_comparison'],snapshot['task_ids']=reports.report_versions.summarize([unit])
                snapshot.pop('snapshot_sha256');snapshot['snapshot_sha256']=digest(snapshot)
                data=reports.build(snapshot);view=data['presentation']['tables']['Agent能力对比']
                self.assertEqual(len(view['headers']),expected)
                self.assertTrue(any(value==60 for value in view['rows'][0][2:] if value is not None))
                self.assertNotIn('overall_score',view['headers'])


class WebLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.inputs={}
        for index,difficulty in [(1,'L1'),(2,'L2')]:
            task='web_'+str(index);root=self.root/'inputs'/task
            (root/'execution/workspace').mkdir(parents=True);(root/'private-scoring').mkdir()
            (root/'execution/workspace/seed.txt').write_text('frozen seed')
            (root/'task.md').write_text(f'''---
id: {task}
name: Web test {index}
tags: [web-site-gen]
metric_profile: web-site-gen
grading_type: automated
---
## Prompt
Create the requested site in /tmp_workspace.
## Workspace Path
workspace/site
## Automated Checks
echo true
''')
            (root/'private-scoring/web-task-source.json').write_text(json.dumps({'task_id':task,'metric_profile':report_web.DETAILED}))
            self.inputs[task]={'root':root,'entries':inventory(root),'difficulty':difficulty}
        self.spec=self.make_spec()

    def ref(self,path):return {'path':str(path),'sha256':file_sha256(path)}

    def make_spec(self,profile=report_web.DETAILED,graded=False):
        sources=[];reference=report_web.reader()
        for identifier,totals,durations,tokens in [('alpha',[80,60],[40,60],[110,220]),('beta',[20,40],[30,50],[100,100])]:
            rows=[];bound=[];work=self.root/'scores'/identifier;work.mkdir(parents=True,exist_ok=True)
            for index,(task,inputs) in enumerate(self.inputs.items()):
                key=identifier+'/run-1/'+task;attempt='exec-'+identifier+'-'+task
                statuses={key:('MET' if index==0 else 'PARTIAL') for key in reference.AESTHETIC_SECONDARY_LABELS}
                if index==1:statuses['v-02']='NA'
                aesthetic={'status':'completed','score':100 if index==0 else 50,
                    'primary_dimensions':{key:100 if index==0 else 50 for key in reference.AESTHETIC_PRIMARY_LABELS},
                    'secondary_dimensions':statuses,
                    'secondary_dimension_scores':{key:{'MET':100,'PARTIAL':50,'NA':None}[value] for key,value in statuses.items()}}
                if identifier=='beta':aesthetic={'status':'evaluation_error','score':None,'primary_dimensions':{},'secondary_dimensions':{}}
                if graded:
                    aesthetic = {'rubric_id':'web-aesthetic-v2','rubric_version':'2.0.0','included_in_total':False,
                                 'status':'not_scored','score':None,'reason':'缺少窄屏截图'}
                    if index==0:
                        aesthetic.update(status='scored',score=71.6,reason=None,
                            grades={key:('差' if key=='A-2' else '好') for key in reference.GRADE_LABELS},
                            primary_dimensions={key:(30 if key=='A-2' else 82) for key in reference.GRADE_LABELS},
                            hard_issues=[{'dim':'A-2','description':'主图破图','where':'home'}])
                metric={'total_score':totals[index],'primary_dimensions':{'content_structure':totals[index]+5,
                    'interaction_function':totals[index]+10,'visual_layout':totals[index]},
                    'secondary_dimensions':{'detail_display':totals[index],'operation_feedback':totals[index]+10},'aesthetic':aesthetic}
                if profile==report_web.ARTIFACTS:metric.update(primary_dimensions={},secondary_dimensions={},aesthetic={})
                score={'schema_version':'wildclawbench.web-e2e-task-score/v1','metric_profile':profile,
                    'identity':{'task_id':task,'difficulty':inputs['difficulty']},
                    'provenance':{'task_sha256':file_sha256(inputs['root']/'task.md'),
                        'workspace_exec_sha256':canonical_script(Path(__file__).resolve().parents[1],'web-e2e','prepare-web-e2e-workspaces','prepare_web_e2e_workspaces.py').sha256_tree(inputs['root']/'execution/workspace')},
                    'execution':{'status':'completed','duration_seconds':durations[index]+20,'agent_duration_seconds':durations[index]},
                    'usage':{'total_tokens':tokens[index],'input_tokens':tokens[index]-10,'output_tokens':10,
                        'cache_read_input_tokens':50,'cache_creation_input_tokens':0,'request_count':2},
                    'tools':{'call_count':3},'evaluation':{'status':'completed','criteria':[]},'metrics':metric}
                file=work/(task+'.json');atomic_json(file,score)
                bound.append({'execution_key':key,'execution_attempt_id':attempt,'score_sha256':file_sha256(file)})
                rows.append({'task_id':task,'run_index':1,'task_format':'markdown','task_file':self.ref(inputs['root']/'task.md'),
                    'web_materials':{'path':str(inputs['root']),'entries':inputs['entries']},'files':[],
                    'score_status':'valid','total_score':totals[index],'score_file':self.ref(file),
                    'execution_key':key,'execution_attempt_id':attempt,'execution_status':'completed',
                    'metadata':{'difficulty':inputs['difficulty']},'lineage':{}})
            result=work/'result-set.json';atomic_json(result,{'executions':bound})
            for row in rows:row['score_set_file']=self.ref(result)
            sources.append({'id':identifier,'kind':'e2e','scene':'web','label':identifier,'roots':[str(self.root)],
                'dataset':{'id':'web-test','release':None},'harness':{'id':'astronstudio','version':'1','platform':'windows'},
                'model':{'actual_id':identifier,'requested_id':identifier,'verification_status':'verified'},
                'scorer':{'harness':'codex','model':'judge'},'selection':{'kind':'e2e'},'rows':rows})
        return {'schema':reports.SPEC,'name':'Web canonical report','units':sources}

    def test_web_grades_and_diagnostics_in_unified_report(self):
        data=reports.build(reports.prepare(self.make_spec(graded=True)))
        tables=data['presentation']['tables']
        blocks={b['title']:b['view'] for b in tables['站点评测指标']['render_blocks']}
        self.assertEqual(blocks['结果与效率指标']['rows'][0][3:7],[70,70,0,71.6])
        self.assertEqual(blocks['美观度取证与硬伤']['rows'][0][1:],[1,1,1])
        self.assertNotIn('美观度二级维度汇总',blocks)
        rows=[dict(zip(tables['用例对比明细']['headers'], r, strict=True)) for r in tables['用例对比明细']['rows']]
        self.assertEqual(rows[0]['细节做工'],'差')
        self.assertIn('主图破图',rows[0]['美观度硬伤'])
        self.assertEqual(rows[1]['美观度未评分原因'],'缺少窄屏截图')
        self.assertIsNone(rows[1]['美观度总分'])

    def test_web_has_all_four_sheets_functional_aesthetic_and_grouped_headers(self):
        snapshot=reports.prepare(self.spec);before=copy.deepcopy(snapshot);data=reports.build(snapshot);p=data['presentation']
        self.assertEqual(p['scenario'],'web');self.assertEqual(p['sheet_order'],['站点评测指标','效率对比','难度对比','用例对比明细','比较条件'])
        for actual,expected in zip([unit['score']['mean_score'] for unit in data['units']],[.7,.3],strict=True):self.assertAlmostEqual(actual,expected)
        blocks={b['title']:b['view'] for b in p['tables']['站点评测指标']['render_blocks']}
        self.assertEqual(blocks['结果与效率指标']['rows'][0][3:7],[70,70,0,75])
        self.assertIsNone(blocks['结果与效率指标']['rows'][1][6])
        self.assertEqual(blocks['站点评测一级维度汇总']['rows'][0][1:],[70,75,80,70])
        self.assertEqual(blocks['站点评测二级维度汇总']['rows'][0][2:],[70,80])
        self.assertEqual(blocks['站点评测二级维度汇总']['rows'][1][2:],[30,40])
        self.assertEqual(len(blocks['美观度二级维度汇总']['headers']),34)
        self.assertEqual(len(blocks['美观度二级维度汇总']['header_groups']),6)
        self.assertIn('功能二级维度交叉对比',blocks)
        audit=data['web_summary']['units']['alpha']['aesthetic_secondary_dimensions']
        self.assertEqual(audit['v-01']['average_score'],75);self.assertEqual(audit['v-02']['average_score'],100)
        self.assertEqual(audit['v-02']['na_count'],1)
        efficiency=p['tables']['效率对比']['render_blocks']
        self.assertEqual(len(efficiency[0]['view']['headers']),9)
        self.assertIn('beta',efficiency[0]['view']['rows'][0][0])
        self.assertEqual(efficiency[1]['view']['rows'][0][1:],[80,40,40,48])
        self.assertIn('缓存读取Token',p['tables']['用例对比明细']['headers'])
        self.assertIn('任务耗时(s)',p['tables']['用例对比明细']['headers'])
        self.assertEqual(snapshot,before)

    def test_web_artifacts_profile_does_not_invent_aesthetic_or_functional_dimensions(self):
        data=reports.build(reports.prepare(self.make_spec(report_web.ARTIFACTS)));view=data['presentation']['tables']['站点评测指标']
        self.assertNotIn('美观度总分',view['headers'])
        self.assertFalse(any('维度汇总' in str(block['title']) for block in view['render_blocks']))

    def test_web_same_display_name_keeps_each_units_timing(self):
        model = {'requested_id': 'spark-x2.6', 'display_name': 'Spark-X2.6-1f109c1f',
                 'verification_status': 'unavailable'}
        for unit in self.spec['units']:
            unit.update(model=copy.deepcopy(model), harness={'id': 'claudecode', 'version': '2.1.330'})
        snapshot = reports.prepare(self.spec)
        for row in snapshot['units'][1]['rows']:
            row['resource']['agent_duration_seconds'] = reports.general.report_module()[0].metric_observation(
                None, 'agent_duration_seconds')
        snapshot['snapshot_sha256'] = digest({k: v for k, v in snapshot.items() if k != 'snapshot_sha256'})
        data = reports.build(snapshot)
        p = data['presentation']
        label = 'spark-x2.6@Claude Code 2.1.330'
        self.assertEqual(p['unit_labels'], {'alpha': label, 'beta': label})
        timing = p['tables']['效率对比']['render_blocks'][1]['view']['rows']
        self.assertEqual(timing[0], [label, 100, 50, 50, 58])
        self.assertEqual(timing[1], [label, None, None, None, None])
        self.spec['units'][0]['unit_display'] = {'tags': ['新版系统提示词']}
        tagged = reports.build(reports.prepare(self.spec))['presentation']
        self.assertEqual(tagged['unit_labels'], {'alpha': label + '-新版系统提示词', 'beta': label})

    def test_binding_material_and_profile_mismatch_fail_without_regrading(self):
        broken=copy.deepcopy(self.spec);broken['units'][0]['rows'][0]['execution_attempt_id']='other'
        with self.assertRaisesRegex(ValueError,'IDENTITY_MISMATCH'):reports.prepare(broken)
        broken=copy.deepcopy(self.spec);broken['units'][1]['scene']='general'
        with self.assertRaisesRegex(ValueError,'SCENARIO_MISMATCH'):reports.prepare(broken)
        (self.inputs['web_1']['root']/'execution/workspace/seed.txt').write_text('drift')
        with self.assertRaisesRegex(ValueError,'SOURCE_DRIFT'):reports.prepare(self.spec)

    def test_native_web_aesthetic_values_are_validated_independently(self):
        row=self.spec['units'][0]['rows'][0]
        original=json.loads(Path(row['score_file']['path']).read_text())
        for field,value in [('score',101),('status','unknown'),('secondary_dimensions',{'v-01':'maybe'}),
                            ('secondary_dimension_scores',{'v-01':0})]:
            with self.subTest(field=field):
                broken=copy.deepcopy(original);broken['metrics']['aesthetic'][field]=value
                with self.assertRaisesRegex(ValueError,'REPORT_WEB_SCORE_INVALID'):report_web.measurement(broken,'e2e')
        original['metrics']['aesthetic']['secondary_dimensions']['v-01']='UNMET'
        original['metrics']['aesthetic']['secondary_dimension_scores']['v-01']=0
        self.assertEqual(report_web.measurement(original,'e2e')['aesthetic']['secondary_dimension_scores']['v-01'],0)

    def test_native_web_provenance_cannot_bind_another_frozen_task(self):
        source=self.spec['units'][0];row=source['rows'][0];file=Path(row['score_file']['path'])
        receipt=json.loads(file.read_text());receipt['provenance']={'task_sha256':'0'*64};atomic_json(file,receipt)
        row['score_file']=self.ref(file)
        result=Path(row['score_set_file']['path']);bound=json.loads(result.read_text())
        bound['executions'][0]['score_sha256']=row['score_file']['sha256'];atomic_json(result,bound)
        for item in source['rows']:item['score_set_file']=self.ref(result)
        with self.assertRaisesRegex(ValueError,'REPORT_WEB_PROVENANCE_MISMATCH'):reports.prepare(self.spec)

    def test_web_exports_preserve_every_main_table_and_merged_header(self):
        from openpyxl import load_workbook
        output=self.root/'report';receipt=reports.generate(reports.prepare(self.spec),output)
        data=json.loads((output/'report.json').read_text());book=load_workbook(output/'report.xlsx')
        self.assertEqual(book.sheetnames,data['presentation']['sheet_order'])
        self.assertTrue(book['站点评测指标'].merged_cells.ranges)
        text=(output/'report.md').read_text();html=(output/'report.html').read_text()
        for name,view in data['presentation']['tables'].items():
            for block in view['render_blocks']:
                if block.get('title'):self.assertIn(block['title'],text);self.assertIn(block['title'],html)
                for header in block['view']['headers']:self.assertIn(header.replace('&','&amp;') if '&' in header else header,html)
                matrix=block['view'];sheet=book[name]
                start=next(cell.row for cell in sheet['A'] if cell.value==block['title'])+1 if block.get('title') else 1
                groups=matrix.get('header_groups',[]);depth=2 if groups else 1
                for col,header in enumerate(matrix['headers'],1):
                    grouped=any(group['start']<=col-1<=group['end'] for group in groups)
                    self.assertEqual(sheet.cell(start+int(grouped),col).value,header)
                for index,row in enumerate(matrix['rows']):
                    for col,value in enumerate(row):
                        if matrix.get('cell_spans',{}).get(f'{index}:{col}',{}).get('row_span')==0:continue
                        actual=sheet.cell(start+depth+index,col+1).value
                        if isinstance(value,float):self.assertAlmostEqual(actual,value)
                        else:self.assertEqual(actual,'-' if value is None else value)
        self.assertIn('colspan="',html);self.assertIn('内容与结构 / 详情展示',text)
        self.assertIn('background:#2F75B5',html)
        self.assertEqual(receipt['snapshot_sha256'],data['lineage']['snapshot_sha256'])
