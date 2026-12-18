"""Runs inside the prepared Linux scorer, with upstream paths preserved."""
from pathlib import Path
import json,os,re,shutil,subprocess,sys,traceback,xml.etree.ElementTree as ET
import sqlite3

LOGS=Path('/__astudio_logs')


def run(args,cwd,timeout,*,shell=False,label='native'):
    try:r=subprocess.run(args,cwd=cwd,env=os.environ.copy(),capture_output=True,text=True,
                         encoding='utf-8',errors='replace',timeout=timeout,shell=shell)
    except subprocess.TimeoutExpired as exc:
        (LOGS/(label+'.stdout')).write_text(str(exc.stdout or ''),encoding='utf-8')
        (LOGS/(label+'.stderr')).write_text(str(exc.stderr or ''),encoding='utf-8')
        return 124
    (LOGS/(label+'.stdout')).write_text(r.stdout,encoding='utf-8')
    (LOGS/(label+'.stderr')).write_text(r.stderr,encoding='utf-8')
    return r.returncode


def junit(path):
    if not path.is_file():return None
    document=ET.parse(path).getroot();cases=document.findall('.//testcase')
    passed=sum(c.find('failure') is None and c.find('error') is None and c.find('skipped') is None for c in cases)
    failed=sum(c.find('failure') is not None for c in cases)
    errors=sum(c.find('error') is not None for c in cases)
    skipped=sum(c.find('skipped') is not None for c in cases)
    return {'passed':passed,'failed':failed,'errors':errors,'skipped':skipped,'total':len(cases),
            'cases':[{'name':c.get('name'),'class':c.get('classname'),
                      'passed':c.find('failure') is None and c.find('error') is None and c.find('skipped') is None} for c in cases]}


def reset_workspace(config):
    workspace=Path('/workspace');saved=Path('/__astudio_saved_tests')
    if config['family']=='NL2Repo':
        saved.mkdir()
        for relative in config['official_test_paths']:
            origin=workspace/relative
            if not origin.exists():raise RuntimeError('Official image is missing its trusted test asset: '+relative)
            destination=saved/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            if origin.is_dir():shutil.copytree(origin,destination)
            else:shutil.copy2(origin,destination)
    if workspace.exists():shutil.rmtree(workspace)
    shutil.copytree('/__astudio_candidate',workspace)
    if config['family']=='NL2Repo':
        for relative in config['official_test_paths']:
            target=workspace/relative
            if target.is_dir():shutil.rmtree(target)
            elif target.exists():target.unlink()
            if (saved/relative).is_dir():shutil.copytree(saved/relative,target)
            else:target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(saved/relative,target)
    else:
        upstream=Path('/__astudio_upstream');tests=Path('/tests')
        if tests.exists():shutil.rmtree(tests)
        source=upstream/'tests' if config['family']=='LoopsBench' else upstream
        shutil.copytree(source,tests)
        if config['family']=='LoopsBench' and (upstream/'base_tests').is_dir():
            target=workspace/'tests'
            if target.exists():shutil.rmtree(target)
            shutil.copytree(upstream/'base_tests',target)
    # Path transport only: both original and standardized project paths refer to
    # the same disposable native workspace. Never touches the caller's files.
    canonical=Path('/tmp_workspace/results/project');canonical.parent.mkdir(parents=True,exist_ok=True)
    if not canonical.exists():canonical.symlink_to(workspace,target_is_directory=True)
    for p in workspace.rglob('*'):
        if p.is_file() and (p.suffix=='.sh' or p.name=='run.sh'):p.chmod(p.stat().st_mode|0o111)
    os.environ.update(WORKSPACE='/workspace',WORK_DIR='/workspace',PYTHONPATH='/workspace',
                      PYTHONDONTWRITEBYTECODE='1',PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
    return workspace


def nl_score(config,workspace):
    stats=[];timeouts=0
    for i,original in enumerate(config['official_test_commands']):
        command=original
        if re.search(r'\bpip(?:3)?\s+install\s+-e\s+\.',command):
            command+=' --no-deps --no-build-isolation'
        xml=LOGS/f'pytest-{i}.xml'
        if re.search(r'\bpytest\b',command):command+=' --junitxml='+str(xml)
        code=run(command,workspace,config['test_timeout_seconds'],shell=True,label=f'command-{i}')
        if code==124:timeouts+=1
        parsed=junit(xml)
        if parsed:stats.append(parsed)
        if not parsed and code and not re.search(r'\bpytest\b',original):
            return {'test_pass_rate':0.0,'overall_score':0.0},False,{'setup_exit_code':code,'command_index':i}
    if not stats:
        if timeouts:return {'test_pass_rate':0.0,'overall_score':0.0},False,{'test_timeout':True}
        raise RuntimeError('Official tests produced no structured pytest result')
    passed=sum(s['passed'] for s in stats);declared=config['declared_test_count']
    rate=min(passed/declared,1.0)
    full=passed>=declared and all(s['failed']==s['errors']==0 for s in stats) and not timeouts
    return {'test_pass_rate':rate,'overall_score':rate},full,{'passed':passed,'declared_total':declared,
            'collected':sum(s['total'] for s in stats),'failed':sum(s['failed'] for s in stats),
            'errors':sum(s['errors'] for s in stats),'timeouts':timeouts,
            'transport_change':'pip editable installation uses preinstalled dependencies and disables build isolation; tests unchanged'}


def loops_score(config,workspace):
    tests=Path('/tests')
    sid=config['source_id']
    # Match each published run-tests.sh test selection, without the script's
    # network-dependent apt/uv/pip provisioning. Do not use generic repository
    # maintenance runners: several merely echo success for an unknown language.
    native_root={'task_mysql_sql_labs':['test_outputs.py','test_expanded.py'],
                 'task_mlsys_autodiff_pa1':['test_outputs.py','test_expanded.py'],
                 'task_tcp_course_stack':['test_outputs.py'],
                 'task_ds_five_assignments':['test_outputs.py']}
    if sid in native_root:targets=[str(tests/f) for f in native_root[sid]]
    else:
        units=config['unit_ids']
        if sid=='task_stream_mining':units=['vfdt','cvfdt','moa']
        targets=[str(tests/u) for u in units]
    if config.get('mysql_service'):
        if run(['service','mysql','start'],workspace,60,label='mysql-start'):
            raise RuntimeError('Cannot start the declared local MySQL fixture service')
    if 'NET_ADMIN' in config.get('container_capabilities',[]):
        for ip in ['172.17.0.2/24','172.17.0.3/24']:
            if run(['ip','addr','add',ip,'dev','lo'],workspace,10,label='network-'+ip.split('/')[0]):
                raise RuntimeError('Cannot prepare the native simulated-UDP loopback addresses')
    if sid=='task_sql_engine_myjql':
        # The published entry compiles and runs five C tests, rather than pytest.
        target=workspace/'tests';target.mkdir(exist_ok=True)
        for p in tests.iterdir():
            if p.is_file() and p.suffix in {'.c','.cpp','.h','.hpp','.txt'}:shutil.copy2(p,target/p.name)
        code=run(['bash','/__astudio_upstream/run-tests.sh'],workspace,
                 config['test_timeout_seconds'],label='native-c-tests')
        score=float(code==0)
        return {'native_acceptance':score,'overall_score':score},bool(score),{'exit_code':code,
                'entry':'Original CMake build and five native test executables; no generic echo runner'}
    if not all(Path(p).exists() for p in targets):raise RuntimeError('Missing original native test selection')
    py='/opt/test-venv/bin/python' if Path('/opt/test-venv/bin/python').is_file() else 'python3'
    xml=LOGS/'pytest.xml'
    code=run([py,'-m','pytest',*targets,'--import-mode=importlib','-rA','--junitxml='+str(xml)],
             workspace,config['test_timeout_seconds'],label='pytest')
    result=junit(xml)
    if not result:
        if code==124:return {'native_acceptance':0.0,'overall_score':0.0},False,{'test_timeout':True}
        raise RuntimeError('Native LoopsBench tests produced no structured result')
    if result['total']==0:raise RuntimeError('No trusted tests were collected')
    # Retain the original strict task acceptance; a new partial-credit formula is
    # deliberately not inferred from the number of Python test functions.
    full=code==0 and result['passed']>0 and result['failed']==result['errors']==0
    score=float(full)
    return {'native_acceptance':score,'overall_score':score},full,{**result,
            'exit_code':code,'declared_units':config['unit_ids'],
            'entry':'Published run-tests.sh test selection; dependency installation moved to image preparation'}


def wfa_score(config,workspace):
    zero={key:0.0 for key in [*config['score_keys'],'overall_score']}
    if config['score_family']=='W1':
        db=workspace/'state.db'
        if not db.is_file():return zero,False,{'invalid_candidate_state':'missing state.db'}
        try:
            connection=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True)
            check=connection.execute('PRAGMA quick_check').fetchone()
            actual={row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not set(config.get('state_schema',{}))<=actual:
                connection.close();return zero,False,{'invalid_candidate_state':'required task tables were removed'}
            connection.close()
        except sqlite3.DatabaseError:
            return zero,False,{'invalid_candidate_state':'invalid SQLite database'}
        if not check or check[0]!='ok':return zero,False,{'invalid_candidate_state':'SQLite integrity check failed'}
    if config.get('output_alias'):
        source=workspace/'output';target=workspace/'submission';target.mkdir(exist_ok=True)
        if source.is_dir() and not source.is_symlink():
            for p in source.rglob('*'):
                if not p.is_file():continue
                destination=target/p.relative_to(source)
                if destination.is_file() and destination.read_bytes()!=p.read_bytes():
                    return zero,False,{'conflicting_output_aliases':str(p.relative_to(source))}
                destination.parent.mkdir(parents=True,exist_ok=True)
                if not destination.exists():shutil.copy2(p,destination)
    logs=Path('/logs/verifier');logs.mkdir(parents=True,exist_ok=True)
    code=run(['bash','/tests/test.sh'],workspace,config['test_timeout_seconds'],label='original-verifier')
    reward=logs/'reward.json'
    if code or not reward.is_file():raise RuntimeError(f'Original WorkflowArena evaluator failed (exit={code})')
    data=json.loads(reward.read_text());family=config['score_family']
    if family=='W1':
        values={key:float(data[f'{group}_passed'])/float(data[f'{group}_total'])
                for key,group in [('goal','G'),('process','P'),('protection','F')]}
    elif family=='W2':
        budgets={'scope':10,'classification':30,'bridges':25,'policy':20,'counterfactuals':10,'evidence':5}
        values={key:float(data['score_'+key])/budget for key,budget in budgets.items()}
    elif family in {'W4','W5'}:
        values={'branch':float(data['branch_score']),'merge':float(data['merge_score'])}
    elif family=='W6':
        if not float(data['targets_total']):raise RuntimeError('Research verifier has no targets')
        values={'table_pass_fraction':float(data['targets_passed'])/float(data['targets_total'])}
    else:
        total=float(data.get('hard_checks_total',0))
        values={'branch':float(data['branch_score']),'merge':float(data['merge_score']),
                'hard_constraints':float(data['hard_checks_passed'])/total if total else 1.0}
    values['overall_score']=float(data['reward'])
    return values,bool(data.get('full_success')),{'native_reward':data,'verifier_exit_code':code}


def main():
    LOGS.mkdir(parents=True,exist_ok=True)
    config=json.loads(Path('/__astudio_score_contract.json').read_text())
    try:
        workspace=reset_workspace(config)
        scorer={'NL2Repo':nl_score,'LoopsBench':loops_score,'WorkflowArena':wfa_score}[config['family']]
        values,full,details=scorer(config,workspace)
        record={'status':'graded','scores':values,'full_success':full,'diagnostics':details}
    except Exception as exc:
        record={'status':'infrastructure_error','error':f'{type(exc).__name__}: {exc}'}
        (LOGS/'runner-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
    (LOGS/'outcome.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
