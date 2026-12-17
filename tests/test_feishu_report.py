"""Offline checks of the exact draft and the publisher's document/table contract."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/report/skills/generate-eval-feishu-report/scripts'
sys.path.insert(0, str(SCRIPT))
from feishu_report import prepare, read_report, main
from comparison import WEB, normalize, contrast
from publish import Publisher
sys.path.pop(0)


def sample():
    units, tasks = [], []
    for name, effect, experience in [('a', .9, .9), ('b', .8, .8)]:
        units.append({'unit_id':name,'label':'AStudio '+name,'score':{'mean_score':effect,'valid_score_count':2},
                      'retry_summary':{'experience_mean':experience,'affected_cases':0,'unfinished_cases':0,
                                       'recovered_on_retry':[0,0]}})
        for j in range(2):
            tasks.append({'unit_id':name,'task_id':'t'+str(j),'task_name':f'任务 {j}',
                          'score_status':'valid','total_score':effect,'experience_score':experience,
                          'resource':{'total_tokens':{'complete':True,'value':0 if name=='a' else 4},
                                      'agent_duration_seconds':{'complete':True,'value':10 if name=='a' else 9}}})
    return {'schema_version':'wildclawbench.unified-report/v2','units':units,'title':'测试草稿','tasks':tasks}


class MockLark(Publisher):
    def __init__(self, cli=None):
        self.blocks = []
        self.cells = {}
        self.created = 0

    def call(self, args, payload=None):
        assert args == ['drive','metas','batch_query']
        return {'metas':[{'doc_type':'docx','url':'https://example.test/docx/d1','title':'测试草稿'}]}

    def api(self, method, path, data=None, params=None):
        if path == 'docx/v1/documents':
            self.created += 1
            return {'document':{'document_id':'d1'}}
        if path.endswith('/children'):
            if method == 'GET':
                return {'items':self.blocks}
            for child in deepcopy(data['children']):
                if child['block_type']==30:
                    child['sheet']['token']='test_sheet'+str(len(self.blocks))
                self.blocks.append(child)
            return {'children':self.blocks[-len(data['children']):]}
        if path.endswith('/values'):
            v=data['valueRange']
            self.cells[v['range']]=v['values']
        elif '/values/' in path:
            return {'valueRange':{'values':self.cells[path.split('/')[-1].replace('%21','!')]}}
        return {}


class DraftTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'report.json'
        self.write(sample())

    def write(self, sample):
        self.source.write_text(json.dumps(sample, ensure_ascii=False))

    def test_same_scores_merge_and_rounding_does_not_manufacture_a_champion(self):
        data=sample()
        for u in data['units']:
            val = .928505 if u['unit_id']=='a' else .92845778
            u['score']['mean_score']=val
            u['retry_summary']['experience_mean']=val + 1e-16
            for row in data['tasks']:
                if row['unit_id']==u['unit_id']:
                    row.update(total_score=val,experience_score=val)
        self.write(data)
        plan,page=prepare(self.source,{'goal':'<script>document.cookie</script>'})
        self.assertNotIn('<script>',page)
        self.assertIn('0.0047',page)
        self.assertNotIn('-0.00',page)
        self.assertNotIn('用户体验对比',page)
        self.assertEqual(plan,prepare(self.source,{'goal':'<script>document.cookie</script>'})[0])
        data['units'][0]['retry_summary'].update(experience_mean=.928505/2,affected_cases=1)
        data['tasks'][0]['experience_score']=0
        self.write(data)
        plan, page=prepare(self.source,{})
        self.assertIn('用户体验对比',page)
        self.assertIn('chart',[b['type'] for b in plan['blocks']])

    def test_same_task_pairs_never_join_by_position_or_impute_missing_metrics(self):
        data=sample()
        data['tasks'][2]['resource']['total_tokens']={'complete':False,'known_subtotal':205}
        data['tasks'][2]['resource']['agent_duration_seconds']={'complete':False}
        data['tasks'][3]['task_id']='t3'
        data['tasks'].reverse()
        self.write(data)
        spec={'pairs':[{'baseline':'a','target':'b','axis':'prompt'}]}
        plan,page=prepare(self.source,spec)
        pair=plan['comparisons'][0]
        self.assertEqual((pair['paired'],pair['scope']),(1,3))
        self.assertEqual(pair['changes']['tokens']['n'],0)
        self.assertIsNone(pair['changes']['seconds']['percent'])
        self.assertEqual(pair['changes']['effect']['lower'],1)
        self.assertIn('各单元有效题目不同',page)
        pair=contrast(normalize(sample()),spec['pairs'][0])
        self.assertEqual(pair['changes']['tokens']['before'],0)
        self.assertIsNone(pair['changes']['tokens']['percent'])
        self.assertAlmostEqual(pair['changes']['seconds']['percent'],-10)
        for opt in [{'pairs':[{'baseline':'a','target':'a'}]},{'pairs':spec['pairs']*2},
                    {'aliases':{'b':'AStudio a'}},{'archive_url':'javascript:alert(1)'}]:
            with self.assertRaises(ValueError):
                prepare(self.source,opt)

    def test_legacy_and_web_keep_unknown_experience_and_native_scale(self):
        d={'schema_version':WEB,'units':[{'unit':'u','total_average_score':33.33}],
           'detail_rows':[{'unit':'u','task_id':str(i),'total_score':x} for i,x in enumerate([100,0,0])]}
        self.write(d)
        plan,page=prepare(self.source,{})
        self.assertIn('33.33',page)
        self.assertIn('缺少体验统计',page)
        self.assertNotIn('用户体验对比',page)
        self.assertFalse(plan['comparisons'])
        d['units'][0]['total_average_score']=42
        self.write(d)
        with self.assertRaisesRegex(ValueError,'汇总分'):
            prepare(self.source,{})

    def test_platform_zip_provides_goal_for_local_review_without_publishing(self):
        path = self.root / 'offline.zip'
        data = dict(sample(), evaluation_goal='验证同题变化')
        files = {'json': json.dumps(data).encode(), 'md': b'leader', 'xlsx': b'workbook'}
        artifacts = {kind: {'path': 'report.' + kind, 'sha256': hashlib.sha256(body).hexdigest()}
                     for kind, body in files.items()}
        with zipfile.ZipFile(path, 'w') as archive:
            for kind, body in files.items():
                archive.writestr(artifacts[kind]['path'], body)
            archive.writestr('report-manifest.json', json.dumps({'artifacts': artifacts}))

        cli = [sys.executable, str(SCRIPT / 'feishu_report.py')]
        units = [*cli, 'units', '--source', str(path)]
        info = json.loads(subprocess.check_output([*units, '--with-goal']))
        self.assertEqual(info['units'], json.loads(subprocess.check_output(units)))
        self.assertEqual(info['evaluation_goal'], data['evaluation_goal'])
        self.assertEqual(info['source_sha256'], artifacts['json']['sha256'])

        output = self.root / 'review'
        result = json.loads(subprocess.check_output([*cli, 'draft', '--source', str(path), '--output', str(output)]))
        self.assertEqual(result['source_sha256'], info['source_sha256'])
        self.assertIn(data['evaluation_goal'], (output / 'preview.html').read_text())
        self.assertFalse((output / 'publication.json').exists())
        self.assertEqual(json.loads(subprocess.check_output([*cli, 'units', '--source', str(self.source),
                                                            '--with-goal']))['evaluation_goal'], '')

    def test_manifest_drift_approval_and_readback(self):
        path=self.root/'source.zip'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('report.json',self.source.read_bytes())
            z.writestr('report-manifest.json',json.dumps({'artifacts':{'json':{'path':'report.json','sha256':'f'*64}}}))
        with self.assertRaisesRegex(ValueError,'回执'):
            read_report(path)
        target=self.root/'stage'
        cmd=[str(SCRIPT/'feishu_report.py'),'draft','--source',str(self.source),'--output',str(target)]
        approved=json.loads(subprocess.check_output([sys.executable,*cmd]))
        cmd[1]='publish'
        cmd.extend(['--approve-sha256',approved['sha256']])
        unchanged=target.joinpath('preview.html').read_bytes()
        target.joinpath('preview.html').write_text('edited')
        with patch.object(sys,'argv',cmd), patch.object(Publisher,'publish') as publish:
            with self.assertRaisesRegex(ValueError,'摘要'):
                main()
            publish.assert_not_called()
        target.joinpath('preview.html').write_bytes(unchanged)
        with patch('publish.time.sleep'), patch.object(sys,'argv',cmd), patch('feishu_report.Publisher',MockLark):
            main()
        self.assertEqual(json.loads((target/'publication.json').read_text())['status'],'published')
        client=MockLark()
        with self.assertRaises(FileExistsError):
            client.publish(prepare(self.source,{})[0],target/'publication.json')
        self.assertEqual(client.created,0)

    def test_four_controlled_contrasts_and_coverage(self):
        data=sample()
        for u in ('c','d'):
            data['units'].append(dict(data['units'][0],label='AStudio '+u, unit_id=u))
            data['tasks'].extend([dict(t,unit_id=u) for t in data['tasks'][:2]])
        self.write(data)
        plan,page=prepare(self.source,{'focus':'configuration','pairs':[
            {'axis':'components' if k < 2 else 'prompt','baseline':a,'target':b}
            for k,(a,b) in enumerate([('a','b'),('c','d'),('a','c'),('b','d')])]})
        self.assertEqual([r['paired'] for r in plan['comparisons']],[2]*4)
        self.assertIn('配置对比',page)
