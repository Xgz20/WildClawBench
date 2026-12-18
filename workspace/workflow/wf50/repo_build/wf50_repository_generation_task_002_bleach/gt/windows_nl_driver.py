"""Run the original NL2Repo test selection in a prepared per-case Windows venv."""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET


def score_inventory(baseline, passed, active, minimum_count):
    """Only original identities earn credit; candidate skips cannot shrink the floor."""
    from collections import Counter
    expected=Counter(baseline);actual=Counter(passed)
    matched=sum(min(n,actual[name]) for name,n in expected.items())
    denominator=max(minimum_count,len(active))
    if denominator<=0:raise RuntimeError('No applicable original Windows tests executed')
    return min(matched/denominator,1.0),denominator


def main():
    p=argparse.ArgumentParser();p.add_argument('--private',type=Path,required=True)
    p.add_argument('--project',type=Path,required=True);p.add_argument('--logs',type=Path,required=True)
    p.add_argument('--calibrate',action='store_true')
    a=p.parse_args();a.logs.mkdir(parents=True,exist_ok=True)
    config=json.loads((a.private/'score-contract.json').read_text(encoding='utf-8'))
    runtime=Path(sys.prefix)/'windows-runtime.json'
    if not runtime.exists():raise RuntimeError('This scoring interpreter has not been prepared for the case')
    ready=json.loads(runtime.read_text(encoding='utf-8'))
    if ready['source_id']!=config['source_id']:raise RuntimeError('Wrong per-case Windows scoring environment')
    if not a.calibrate and not ready.get('validated_test_execution'):
        raise RuntimeError('The original Windows test suite has not passed its reference calibration')
    ready.update(json.loads((a.private/'windows-runtime.json').read_text(encoding='utf-8')))
    manifest=json.loads((a.private/'test_manifest.json').read_text(encoding='utf-8'))
    trusted=a.logs/'trusted-tests';trusted.mkdir(exist_ok=True)
    for item in manifest['assets']:
        target=trusted/item['path'];target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(a.private/'hidden_tests'/item.get('storage_path',item['path']),target)
    for relative in config['official_test_paths']:
        target=a.project/relative;source=trusted/relative
        if target.is_symlink() or target.is_file():target.unlink()
        elif target.is_dir():shutil.rmtree(target)
        target.parent.mkdir(parents=True,exist_ok=True)
        if source.is_dir():shutil.copytree(source,target)
        else:shutil.copyfile(source,target)
    env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PYTEST_ADDOPTS='')
    env['PATH']=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','')
    def run(label,command,timeout):
        process=subprocess.Popen(command,cwd=a.project,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:stdout,stderr=process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name=='nt':subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=30)
            else:process.kill()
            stdout,stderr=process.communicate(timeout=30)
            (a.logs/(label+'.stdout.log')).write_bytes(stdout)
            (a.logs/(label+'.stderr.log')).write_bytes(stderr)
            raise RuntimeError(label+' timed out; process tree stopped')
        completed=subprocess.CompletedProcess(command,process.returncode,stdout,stderr)
        (a.logs/(label+'.stdout.log')).write_bytes(completed.stdout)
        (a.logs/(label+'.stderr.log')).write_bytes(completed.stderr)
        return completed
    # Remove a previous control/candidate implementation before installing the
    # current frozen project; an absent implementation cannot fall back to it.
    run('uninstall',[sys.executable,'-X','utf8','-I','-m','pip','uninstall','--yes',ready['package_name']],300)
    installed=run('candidate-install',[sys.executable,'-X','utf8','-I','-m','pip','install','--no-deps','--no-build-isolation','-e',str(a.project)],300)
    zero={k:0.0 for k in [*config['score_keys'],'overall_score']}
    if installed.returncode:
        outcome={'status':'graded','scores':zero,'full_success':False,
                 'diagnostics':{'candidate_install_exit_code':installed.returncode,'tests_executed':False}}
    else:
        xml=a.logs/'pytest.xml'
        commands=[c for c in config['official_test_commands'] if c.lstrip().startswith('pytest')]
        if len(commands)!=1:raise RuntimeError('Unvalidated original pytest command selection')
        import shlex
        args=shlex.split(commands[0])[1:]
        args=[str(a.project)+arg[len('/workspace'):] if arg=='/workspace' or arg.startswith('/workspace/') else arg for arg in args]
        completed=run('pytest',[sys.executable,'-X','utf8','-I','-m','pytest',*args,'-o','addopts=','--junitxml='+str(xml)],config['test_timeout_seconds'])
        if not xml.exists():raise RuntimeError('Original pytest produced no structured result')
        cases=ET.parse(xml).getroot().findall('.//testcase')
        from collections import Counter
        counts={'passed':0,'failed':0,'errors':0,'skipped':0,'collected':len(cases)}
        inventory=[];active=[];passed=[]
        for case in cases:
            identity=case.get('classname','')+'::'+case.get('name','')
            inventory.append(identity)
            key='failed' if case.find('failure') is not None else 'errors' if case.find('error') is not None else 'skipped' if case.find('skipped') is not None else 'passed'
            counts[key]+=1
            if key!='skipped':active.append(identity)
            if key=='passed':passed.append(identity)
        baseline=inventory if a.calibrate else ready.get('test_inventory',inventory)
        minimum_count=len(active) if a.calibrate else ready.get('applicable_test_count',len(active))
        rate,denominator=score_inventory(baseline,passed,active,minimum_count)
        outcome={'status':'graded','scores':{'test_pass_rate':rate,'overall_score':rate},
                 'full_success':rate==1 and counts['failed']==counts['errors']==0 and completed.returncode==0,
                 'diagnostics':{**counts,'returncode':completed.returncode,'declared_total':config['declared_test_count'],
                    'original_declared_count_score':min(counts['passed']/config['declared_test_count'],1.0),
                    'windows_applicable_denominator':denominator,'test_inventory':inventory,'active_test_inventory':active,
                    'actual_command':args,'tests_executed':True}}
    outcome['backend']='windows-native'
    (a.logs/'outcome.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        import traceback
        args=sys.argv
        if '--logs' in args:
            logs=Path(args[args.index('--logs')+1]);logs.mkdir(parents=True,exist_ok=True)
            (logs/'outcome.json').write_text(json.dumps({'status':'infrastructure_error','error':str(exc),'traceback':traceback.format_exc()}),encoding='utf-8')
        raise
