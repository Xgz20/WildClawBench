from pathlib import Path
import json
import threading
from unittest.mock import patch

import pytest

from src import dispatch_control as control
from src.e2e.common import atomic_json,digest
from src.e2e.engine import run_batch
from src.e2e.protocol import snapshot
from src.e2e.store import BatchStore
from tests.e2e.test_scheduler import SchedulerTests,FakeDriver


def test_pause_drains_admitted_work_and_never_prefetches_the_queue(tmp_path):
    barrier=threading.Barrier(3);paused=threading.Event();calls=[];lock=threading.Lock()
    def work(i):
        with lock:calls.append(i)
        barrier.wait(timeout=5)
        if i==0:
            control.request(tmp_path,'pause');paused.set()
        else:
            assert paused.wait(5)
        return i
    results=control.run_queue(tmp_path,list(range(9)),work,3)
    assert len(results)==3 and sorted(calls)==[0,1,2]
    assert control.read(tmp_path)['desired']=='paused'
    control.request(tmp_path,'continue')
    remaining=control.run_queue(tmp_path,list(range(3,9)),lambda i:i,3)
    assert list(sorted(remaining.values()))==list(range(3,9))


def test_pause_before_start_and_duplicate_control_are_durable(tmp_path):
    first=control.request(tmp_path,'pause',actor=7)
    assert control.request(tmp_path,'pause',actor=8)==first
    assert control.run_queue(tmp_path,[1,2],lambda _:pytest.fail('must not dispatch'),2)=={}
    assert control.read(tmp_path)['actor']==7
    control.request(tmp_path,'cancel')
    with pytest.raises(ValueError,match='显式重跑'):control.request(tmp_path,'continue')
    control.request(tmp_path,'continue',new_work=True)
    assert not (tmp_path/'cancel.json').exists()


def test_corrupt_intent_fails_closed_before_dispatch(tmp_path):
    (tmp_path/'control').mkdir();(tmp_path/'control/dispatch.json').write_text('{"desired":"running"}')
    with pytest.raises(ValueError,match='CONTROL_INVALID'):
        control.run_queue(tmp_path,[1],lambda _:pytest.fail('unproven admission'),1)


def test_native_container_receives_owner_label_and_resource_limits(monkeypatch):
    from src.utils.docker_utils import container_resource_args
    monkeypatch.delenv('WCB_EXECUTION_OWNER', raising=False)
    monkeypatch.setenv('WILDCLAW_DOCKER_MEMORY', '2g')
    monkeypatch.setenv('WILDCLAW_DOCKER_CPUS', '1.5')
    assert container_resource_args() == ['--memory', '2g', '--cpus', '1.5']
    token = 'a' * 32
    monkeypatch.setenv('WCB_EXECUTION_OWNER', token)
    assert container_resource_args() == ['--label', 'org.astron.eval.execution-owner=' + token,
                                         '--memory', '2g', '--cpus', '1.5']
    monkeypatch.setenv('WCB_EXECUTION_OWNER', 'another-run --all')
    with pytest.raises(ValueError, match='EXECUTION_OWNER_INVALID'):
        container_resource_args()


def test_e2e_pause_continue_preserves_successes_and_all_attempt_ids():
    fixture=SchedulerTests();fixture.setUp()
    try:
        fixture.manifest['plan']['execution_concurrency']=1
        atomic_json(fixture.root/'batch.json',fixture.manifest)
        with BatchStore(fixture.root).transaction() as db:db.execute("UPDATE metadata SET value=? WHERE key='plan_sha256'",(digest(fixture.manifest),))
        before={r['key']:r['attempt_id'] for r in BatchStore(fixture.root).rows()}
        class Driver(FakeDriver):
            def execute(self):
                result=super().execute()
                control.request(self.batch,'pause')
                return result
        run_batch(fixture.root,fixture.config,driver_factory=lambda **kw:Driver(**kw,provider=fixture.provider))
        assert snapshot(fixture.root)['state']=='paused'
        assert len(fixture.provider.calls)==1
        done=next(r for r in BatchStore(fixture.root).rows() if r['phase']=='COMPLETED')
        control.request(fixture.root,'continue')
        run_batch(fixture.root,fixture.config,driver_factory=fixture.factory)
        after=BatchStore(fixture.root).rows()
        assert {r['key']:r['attempt_id'] for r in after}==before
        assert BatchStore(fixture.root).get(done['key'])==done
        assert len(fixture.provider.calls)==10
        assert snapshot(fixture.root)['state']=='completed'
    finally:fixture.tearDown()


def test_owned_cancel_cannot_stop_a_different_container_or_assume_daemon_absence(tmp_path):
    from src.scoring_cancel import cancel_resources
    owner=tmp_path/'control/grade-container.json'
    atomic_json(owner,{'name':'owned','label':'owner','token':'token','released':False})
    wrong={'Id':'other-id','Config':{'Labels':{'owner':'another-token'}}}
    with patch('src.e2e.headless.inspect_container',return_value=wrong),patch('src.e2e.headless.docker') as docker:
        result=cancel_resources(tmp_path,{},case=True)
    assert not result['released'];docker.assert_not_called()
    right={'Id':'exact-id','Config':{'Labels':{'owner':'token'}}}
    with patch('src.e2e.headless.inspect_container',side_effect=[right,None]),patch('src.e2e.headless.docker') as docker:
        result=cancel_resources(tmp_path,{},case=True)
    assert result['released'];assert docker.call_args.args[1:]==('rm','-f','exact-id')
    assert json.loads(owner.read_text())['released']


@pytest.mark.parametrize('kind',['desktop','headless'])
def test_scoring_pause_preserves_valid_results_and_continue_skips_them(tmp_path,kind):
    from src.e2e import desktop_scoring,headless
    from src.e2e.agentcube import AgentCubeConfig
    fixture=SchedulerTests();fixture.setUp()
    try:
        for task in fixture.manifest['tasks']:task['scene']='general'
        atomic_json(fixture.root/'batch.json',fixture.manifest)
        with BatchStore(fixture.root).transaction() as db:
            db.execute("UPDATE metadata SET value=? WHERE key='plan_sha256'", (digest(fixture.manifest),))
            # This test pauses scoring after one valid score. All source executions are already scorable.
            db.execute("UPDATE executions SET phase='COMPLETED'")
        calls=[];output=tmp_path/'score'
        def result(item):
            calls.append(item['key'])
            if len(calls)==1:control.request(output,'pause')
            return {'execution_key':item['key'],'task_id':item['task_id'],'unit_id':item['unit_id'],
                'run_index':item['run_index'],'execution_attempt_id':item['attempt_id'],
                'status':'valid','total_score':.75,'container_released':True}
        if kind=='desktop':
            from tests.e2e.test_desktop_scoring import CONFIG
            config={**CONFIG,'concurrency':1}
            def invoke():return desktop_scoring.run_desktop_score(fixture.root,output,config,AgentCubeConfig(user_id='test'))
            patcher=patch('src.e2e.desktop_scoring._job',side_effect=lambda batch,item,*args:result(item))
        else:
            config={'harness':'codex','model':'fixture','base_url':'https://example.invalid/v1','image':'fixture','concurrency':1}
            def invoke():return headless.run_headless_score(fixture.root,output,config)
            patcher=patch('src.e2e.headless.score_one',side_effect=lambda batch,item,*args:result(item))
        with patcher,patch.dict('os.environ',{'E2E_SCORER_API_KEY':'synthetic'}):
            first=invoke();assert first['status']=='PAUSED' and first['summary']['valid']==1
            assert len(calls)==1
            control.request(output,'continue')
            second=invoke();assert second['summary']['valid']==10
            assert len(calls)==10 and len(set(calls))==10
    finally:fixture.tearDown()


def test_cancel_scoring_set_cleans_recorded_resources_without_starting_a_judge(tmp_path):
    from src.e2e import headless
    fixture=SchedulerTests();fixture.setUp()
    try:
        output=tmp_path/'score';prefix='s'+digest(str(output))[:16]
        item=BatchStore(fixture.root).rows()[0];job_id=prefix+'-'+digest(item['key'])[:16]
        state=output/'jobs'/job_id/'control/state.json'
        atomic_json(state,{'job_id':job_id,'container_name':'astudio-score-'+job_id[-32:],
                          'phase':'judging','container_released':False})
        control.request(output,'cancel')
        calls=[]
        def owned(config,name,key):
            if name=='astudio-score-'+job_id[-32:] and not calls:return {'Id':'exact-owned-id'}
            return None
        with patch('src.e2e.headless.owned',side_effect=owned),patch('src.e2e.headless.docker',side_effect=lambda *a,**k:calls.append(a)),\
            patch('src.e2e.headless.score_one',side_effect=AssertionError('cancellation must not judge')),patch.dict('os.environ',{'E2E_SCORER_API_KEY':'synthetic'}):
            result=headless.run_headless_score(fixture.root,output,{'harness':'codex','model':'fixture','base_url':'https://example.invalid/v1','image':'fixture'})
        assert result['summary']['containers_held']==0
        assert len(calls)==1 and calls[0][1:]==('rm','-f','exact-owned-id')
    finally:fixture.tearDown()


def test_scoring_set_cleanup_preserves_attention_for_wrong_runtime(tmp_path):
    from src.scoring_cancel import cancel_e2e_resources
    from src.e2e.agentcube import AgentCubeConfig
    path=tmp_path/'jobs/desk-one/control/state.json'
    atomic_json(path,{'resource_held':True,'session_id':'original-session','runtime':AgentCubeConfig(user_id='original').public()})
    with patch('src.e2e.agentcube.AgentCubeConfig.load',return_value=AgentCubeConfig(user_id='other')),\
         patch('src.e2e.agentcube.AgentCubeClient') as client:
        result=cancel_e2e_resources(tmp_path,{'harness':'astudio'})
    assert not result['released'];client.assert_not_called()
    assert json.loads(path.read_text())['resource_held']


@pytest.mark.parametrize('desired',['pause','cancel'])
def test_accepted_control_wins_over_a_late_managed_rerun_start(desired):
    fixture=SchedulerTests();fixture.setUp()
    try:
        run_batch(fixture.root,fixture.config,driver_factory=fixture.factory)
        before=BatchStore(fixture.root).rows()[0]
        count=len(fixture.provider.calls)
        control.request(fixture.root,desired)
        request={'execution_keys':[before['key']],'request_id':'managed-rerun',
                 'expected_attempts':{before['key']:before['attempt_id']}}
        with patch.dict('os.environ',{'WCB_DISPATCH_MANAGED':'1'}):
            run_batch(fixture.root,fixture.config,driver_factory=fixture.factory,rerun_selection=request)
        assert len(fixture.provider.calls)==count
        assert control.read(fixture.root)['desired']=={'pause':'paused','cancel':'cancelled'}[desired]
        planned=BatchStore(fixture.root).get(before['key'])
        assert planned['execution_version']==2 and planned['phase']=='PENDING'
        if desired=='pause':
            control.request(fixture.root,'continue')
            with patch.dict('os.environ',{'WCB_DISPATCH_MANAGED':'1'}):
                run_batch(fixture.root,fixture.config,driver_factory=fixture.factory,rerun_selection=request)
            assert len(fixture.provider.calls)==count+1
            assert BatchStore(fixture.root).get(before['key'])['execution_version']==2
    finally:fixture.tearDown()
