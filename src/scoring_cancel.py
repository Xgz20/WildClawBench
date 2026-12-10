"""Release only resources recorded for this CLI scoring job; never judge."""
from pathlib import Path
import json


def cancel_resources(root,config,agentcube_config=None,*,case=False,desktop=True):
    from .e2e.headless import docker,inspect_container
    from .e2e.common import atomic_json
    root=Path(root);remaining=[]
    grades=list(root.glob('control/grade-container.json')) if case else list(root.glob('*/control/grade-container.json'))
    owners=list(root.glob('judge-calls/control/containers/*.json')) if case else list(root.glob('*/judge-calls/control/containers/*.json'))
    case_roots = [root] if case else [p.parent for p in root.glob('*/jobs') if p.parent.name.isdecimal()]
    for case_root in case_roots:
        if (case_root / 'jobs').is_dir():
            receipt = cancel_e2e_resources(case_root, config, agentcube_config)
            remaining.extend({**entry, 'path': str(case_root.relative_to(root) / entry['path'])}
                             for entry in receipt['remaining'])
    for path in grades+owners:
        record=json.loads(path.read_text())
        if record.get('released'):continue
        local={**config,'docker_context':record.get('docker_context',config.get('docker_context','default'))}
        try:
            if record.get('docker_daemon_id'):
                actual=docker(local,'info','--format','{{.ID}}').stdout.strip()
                if actual!=record['docker_daemon_id']:raise ValueError('SCORING_DOCKER_ENDPOINT_DRIFT')
            current=inspect_container(local,record['name'])
            if current:
                if current.get('Config',{}).get('Labels',{}).get(record['label'])!=record['token']:
                    raise ValueError('SCORING_RESOURCE_OWNER_MISMATCH')
                docker(local,'rm','-f',current['Id'])
                if inspect_container(local,record['name']):raise ValueError('SCORING_RESOURCE_RELEASE_UNCONFIRMED')
            atomic_json(path,{**record,'released':True})
        except Exception as error:remaining.append({'path':str(path.relative_to(root)),'error':str(error)})
    if desktop:
        states=list(root.glob('judge-calls/*.request/control/state.json')) if case else list(root.glob('*/judge-calls/*.request/control/state.json'))
        for path in states:
            state=json.loads(path.read_text())
            if not state.get('resource_held'):continue
            try:
                from .e2e.agentcube import AgentCubeConfig,AgentCubeClient
                account=AgentCubeConfig.load(agentcube_config)
                previous=state.get('runtime')
                if previous and any(previous.get(k)!=getattr(account,k) for k in ('user_id','app_id','workload_manager_url','router_url')):
                    raise ValueError('SCORING_RUNTIME_IDENTITY_DRIFT')
                client=AgentCubeClient(account)
                try:
                    sid=state.get('session_id')
                    if not sid:raise ValueError('SCORING_SESSION_UNKNOWN')
                    proof=client.delete_session(sid)
                    if not proof.get('confirmed'):
                        proof=client.confirm_session_absent(sid)
                        if not proof.get('confirmed') or proof.get('session_id')!=sid:raise ValueError('SCORING_RESOURCE_RELEASE_UNCONFIRMED')
                    atomic_json(path,{**state,'resource_held':False})
                finally:client.close()
            except Exception as error:remaining.append({'path':str(path.relative_to(root)),'error':str(error)})
    return {'schema':'wildclawbench.scoring-cancel/v1','released':not remaining,'remaining':remaining}


def cancel_e2e_resources(root,config,agentcube_config=None):
    """Cancel an existing scoring set without loading tasks or making a judge call."""
    from .e2e.common import atomic_json
    root=Path(root);remaining=[]
    desktop=config.get('harness') in {'astudio','astronstudio','chatgpt-desktop'}
    for path in root.glob('jobs/*/control/state.json'):
        state=json.loads(path.read_text())
        try:
            if desktop:
                if state.get('resource_held'):
                    from .e2e.agentcube import AgentCubeConfig,AgentCubeClient
                    account=AgentCubeConfig.load(agentcube_config)
                    previous=state.get('runtime')
                    if previous and any(previous.get(k)!=getattr(account,k) for k in ('user_id','app_id','workload_manager_url','router_url')):
                        raise ValueError('SCORING_RUNTIME_IDENTITY_DRIFT')
                    client=AgentCubeClient(account)
                    try:
                        sid=state.get('session_id')
                        if not sid:raise ValueError('SCORING_SESSION_UNKNOWN')
                        proof=client.delete_session(sid)
                        if not proof.get('confirmed'):
                            proof=client.confirm_session_absent(sid)
                            if not proof.get('confirmed') or proof.get('session_id')!=sid:raise ValueError('SCORING_RESOURCE_RELEASE_UNCONFIRMED')
                        state['resource_held']=False
                    finally:client.close()
            else:
                from .e2e.headless import owned,docker
                job=state.get('job_id');name=state.get('container_name')
                if not job or not name:raise ValueError('SCORING_CONTAINER_OWNER_UNKNOWN')
                for target in (name,name+'-verify'):
                    current=owned(config,target,job)
                    if current:docker(config,'rm','-f',current['Id'])
                    if owned(config,target,job):raise ValueError('SCORING_RESOURCE_RELEASE_UNCONFIRMED')
                state['container_released']=True
            atomic_json(path,state)
        except Exception as error:remaining.append({'path':str(path.relative_to(root)),'error':str(error)})
    return {'schema':'wildclawbench.scoring-cancel/v1','released':not remaining,'remaining':remaining}
