"""Prepare isolated native Windows runtimes against frozen reference checkpoints."""
from pathlib import Path
import argparse
import importlib.metadata
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];BASE=HERE.parent
LOCAL=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'AStudioEval'
REGISTRY=Path(os.environ.get('ASTUDIO_WINDOWS_RUNTIME_REGISTRY',str(LOCAL/'windows-runtime-registry.json')))


def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def check_versions(exe,expected):
    canonical=lambda name:name.lower().replace('_','-').replace('.','-')
    actual={canonical(d.metadata['Name']):d.version for d in importlib.metadata.distributions(path=[str(exe.parent.parent/'Lib/site-packages')]) if d.metadata.get('Name')}
    mismatch={k:{'expected':v,'actual':actual.get(canonical(k))} for k,v in expected['dependency_versions'].items() if actual.get(canonical(k))!=v}
    if mismatch:raise RuntimeError('Locked dependency mismatch: '+json.dumps(mismatch))


def extract(archive,project):
    project.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if Path(name).is_absolute() or not (project/name).resolve().is_relative_to(project.resolve()):raise RuntimeError('Unsafe private archive')
        z.extractall(project)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check-only',action='store_true');p.add_argument('--execution-only',action='store_true',help='Prepare public exec/.venv without reading or installing private scoring assets');p.add_argument('--task-id',action='append',default=[])
    p.add_argument('--python',type=Path,help='Optional base interpreter; its version must match the case')
    p.add_argument('--execution-dir',type=Path,help='Actual copied exec; requires --execution-only and exactly one --task-id')
    p.add_argument('--runtime-root',type=Path,default=LOCAL/'windows-wf50/runtimes')
    p.add_argument('--output',type=Path,default=ROOT/'report-workspace/wf50/runtime-status.json')
    a=p.parse_args()
    if os.name!='nt':raise SystemExit('Native Windows profile required')
    rows=json.loads((BASE/'task-index.json').read_text(encoding='utf-8'))['tasks']
    if a.task_id:
        rows=[r for r in rows if r['task_id'] in set(a.task_id)]
        if len(rows)!=len(set(a.task_id)):raise SystemExit('Unknown task ID')
    if a.execution_dir and (not a.execution_only or len(rows)!=1):raise SystemExit('--execution-dir requires --execution-only and exactly one selected task')
    registry=json.loads(REGISTRY.read_text(encoding='utf-8')) if REGISTRY.exists() else {'schema_version':1,'runtimes':{}}
    uv=shutil.which('uv') or str(ROOT/'.venv/Scripts/uv.exe')
    results=[]
    for row in rows:
        item={'task_id':row['task_id'],'source_id':row['original_id'],'backend':'windows-native'}
        try:
            if a.execution_only:
                public=a.execution_dir.resolve() if a.execution_dir else (ROOT/row['workspace_path']/'exec').resolve();target=public/'.venv';exe=target/'Scripts/python.exe'
                version='3.12.7' if row['original_id'].startswith('WFA-SWE-') else '3.11.18'
                if a.check_only:
                    if not exe.is_file():raise RuntimeError('Public execution environment is not prepared')
                else:
                    env=dict(os.environ,UV_HTTP_TIMEOUT='180',UV_HTTP_RETRIES='5',UV_CONCURRENT_DOWNLOADS='2',PYTHONUTF8='1');env.pop('PIP_NO_INDEX',None)
                    base=str(a.python.resolve()) if a.python else version
                    if a.python:
                        actual=subprocess.check_output([base,'-I','-c','import platform;print(platform.python_version())'],text=True).strip()
                        if actual!=version:raise RuntimeError('Case requires Python '+version+', supplied '+actual)
                    if not exe.exists():subprocess.run([uv,'--system-certs','venv','--seed','--python',base,str(target)],env=env,check=True,timeout=900)
                    if (public/'requirements-windows.txt').is_file():
                        subprocess.run([uv,'--system-certs','pip','install','--python',str(exe),'-r',str(public/'requirements-windows.txt')],env=env,check=True,timeout=900)
                    alias=target/'Scripts/python3.exe'
                    if not alias.exists():shutil.copyfile(exe,alias)
                item.update(status='READY',python=str(exe),kind='public-execution-only')
                results.append(item);print(row['original_id'],item['status'],flush=True);continue
            private=(ROOT/row['workspace_path']/'gt').resolve();helper=load(private/'grader.py','grader_'+row['task_id']);helper.verify_private(private)
            if not row['coding_primary']:
                if sys.version_info<(3,11):raise RuntimeError('Python3.11+ is required')
                item.update(status='READY',python=sys.executable,kind='stdlib-scoring')
                results.append(item);print(row['original_id'],item['status'],flush=True);continue
            expected=json.loads((private/'windows-runtime.json').read_text(encoding='utf-8'))
            registered=registry.get('runtimes',{}).get(row['original_id'],{}).get('python')
            if a.check_only:
                exe=Path(registered) if registered else None
                if not exe or not exe.is_file():raise RuntimeError('No registered runtime')
                check_versions(exe,expected)
                item.update(status='READY',python=str(exe),dependencies_verified=True)
            else:
                target=(a.runtime_root/row['original_id']).resolve();exe=target/'Scripts/python.exe';target.parent.mkdir(parents=True,exist_ok=True)
                version=expected['python_requirement'];base=str(a.python.resolve()) if a.python else version
                if a.python:
                    actual=subprocess.check_output([base,'-I','-c','import platform;print(platform.python_version())'],text=True).strip()
                    if actual!=version:raise RuntimeError('Case requires Python '+version+', supplied '+actual)
                env=dict(os.environ,UV_HTTP_TIMEOUT='180',UV_HTTP_RETRIES='5',UV_CONCURRENT_DOWNLOADS='2',PYTHONUTF8='1')
                env.pop('PIP_NO_INDEX',None)
                if not exe.exists():subprocess.run([uv,'--system-certs','venv','--seed','--python',base,str(target)],env=env,check=True,timeout=900)
                subprocess.run([uv,'--system-certs','pip','install','--python',str(exe),'-r',str(private/'requirements-windows.txt')],env=env,check=True,timeout=900)
                check_versions(exe,expected)
                for path in (private/'runtime-additions').glob('*'):
                    if path.is_file():shutil.copyfile(path,target/'Lib/site-packages'/path.name)
                dump(target/'windows-runtime.json',{**expected,'validated_test_execution':True})
                evidence=ROOT/'report-workspace/wf50/runtime-calibration'/row['task_id']
                if evidence.exists():
                    import time
                    evidence=evidence.with_name(evidence.name+'-'+str(time.time_ns()))
                with tempfile.TemporaryDirectory(prefix='code40-runtime-',ignore_cleanup_errors=True) as temporary:
                    root=Path(temporary);extract(private/'reference/v1/project.zip',root/'results/project')
                    # Never recalibrate the frozen inventory from a new run.
                    scores=helper.grade(str(root),python_executable=exe,evidence_dir=evidence,emit_receipt=False)
                    outcome=json.loads((evidence/'outcome.json').read_text(encoding='utf-8'))
                    if scores['overall_score']!=1 or not outcome['full_success']:
                        dump(target/'windows-runtime.json',{**expected,'validated_test_execution':False})
                        raise RuntimeError('Reference failed frozen checkpoints; see '+str(evidence))
                registry.setdefault('runtimes',{})[row['original_id']]={'source_id':row['original_id'],'python':str(exe)};dump(REGISTRY,registry)
                item.update(status='READY',python=str(exe),reference_calibrated=True,evidence=str(evidence))
        except Exception as exc:item.update(status='ERROR',error=str(exc))
        results.append(item);print(row['original_id'],item['status'],item.get('error',''),flush=True)
    report={'task_count':len(results),'ready':sum(r['status']=='READY' for r in results),'check_only':a.check_only,'model_execution':False,'results':results}
    dump(a.output,report);print(json.dumps({k:v for k,v in report.items() if k!='results'}));return int(report['ready']!=report['task_count'])


if __name__=='__main__':sys.exit(main())
