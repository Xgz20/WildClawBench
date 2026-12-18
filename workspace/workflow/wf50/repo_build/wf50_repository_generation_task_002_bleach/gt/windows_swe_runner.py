"""Run unchanged WFA SWE assertions/formulas through Windows filesystem transport."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--private',type=Path,required=True);p.add_argument('--project',type=Path,required=True);p.add_argument('--logs',type=Path,required=True);a=p.parse_args()
    a.logs.mkdir(parents=True,exist_ok=True)
    config=json.loads((a.private/'score-contract.json').read_text(encoding='utf-8'))
    tests=a.logs/'trusted-verifier';shutil.copytree(a.private/'upstream',tests,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    manifest=a.private/'test_manifest.json'
    if manifest.is_file():
        for item in json.loads(manifest.read_text(encoding='utf-8'))['assets']:
            if not item['path'].startswith('upstream/'):continue
            target=tests/item['path'].removeprefix('upstream/')
            if not target.resolve().is_relative_to(tests.resolve()):raise RuntimeError('Unsafe hidden test path')
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(a.private/'hidden_tests'/item.get('storage_path',item['path']),target)
    windows=a.private/'windows-checkpoints'
    if windows.is_dir():
        for name in ['expected.json','f2p.json']:shutil.copyfile(windows/name,tests/name)
    bash=Path(r'C:\Program Files\Git\bin\bash.exe')
    if not bash.is_file():raise RuntimeError('Git for Windows Bash is required')
    py=Path(sys.executable).as_posix();project=a.project.as_posix();logs=a.logs.as_posix();testroot=tests.as_posix()
    marker=tests/'task-start-marker';marker.touch()
    mapping={'/opt/venv/bin/python':py,'/logs/verifier':logs,'/opt/task-start-marker':marker.as_posix(),'/app':project,'/tests':testroot}
    receipts=[]
    for path in tests.glob('*.py'):
        raw=path.read_bytes();tree=ast.parse(raw);changes=[]
        class Paths(ast.NodeTransformer):
            def visit_Constant(self,node):
                if isinstance(node.value,str):
                    for old,new in mapping.items():
                        if node.value==old or node.value.startswith(old+'/'):
                            changes.append({'line':node.lineno,'before':node.value,'after':new+node.value[len(old):]})
                            return ast.copy_location(ast.Constant(new+node.value[len(old):]),node)
                return node
        translated=Paths().visit(tree)
        if changes:path.write_text(ast.unparse(ast.fix_missing_locations(translated))+'\n',encoding='utf-8',newline='\n')
        receipts.append({'file':path.name,'original_sha256':hashlib.sha256(raw).hexdigest(),'path_transport':changes})
    def shell(source):
        for old,new in mapping.items():source=source.replace(old,new)
        # Native Windows Python separates PYTHONPATH with semicolons. This
        # changes transport only, never test selection or assertions.
        source=source.replace('PYTHONPATH='+project+':'+testroot,"PYTHONPATH='"+project+';'+testroot+"'")
        source=source.replace(py, '"'+py+'" -X utf8')
        source=re.sub(r'(?<![\w/])python3?(?=\s)',lambda m:'"'+py+'" -X utf8',source)
        return source
    native=json.loads((tests/'config.json').read_text(encoding='utf-8'))
    for group in native['groups']:
        original=group['command'][2]
        def filelist(match):
            file=tests/Path(match[1]).name
            return ' '.join(shlex.quote(line.strip()) for line in file.read_text(encoding='utf-8').splitlines() if line.strip())
        expanded=re.sub(r'\$\(cat\s+([^\)]+)\)',filelist,original)
        command=re.search(r'\bpytest\s+(.+?)(?=\s+(?:2>&1|>|\||;)|$)',expanded)
        if not command:raise RuntimeError('Cannot transport the original pytest selection')
        args=shlex.split(command[1])
        args=[arg.replace('/logs/verifier',logs).replace('/app',project).replace('/tests',testroot) for arg in args]
        spec={'id':group['id'],'logs':logs,'project':project,'pytest_args':args,'timeout':group['timeout_sec'],
              'leafreport':str(tests/'leafreport.py') if 'leafreport.py' in original else None}
        spec_path=tests/(group['id']+'.windows.json');spec_path.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
        group['command']=[py,'-X','utf8',str(Path(__file__).with_name('windows_swe_group.py')),'--spec',str(spec_path)]
        group['report_file']=group['report_file'].replace('/logs/verifier',logs)
    native['cwd']=project
    (tests/'config.json').write_text(json.dumps(native,ensure_ascii=False,indent=2),encoding='utf-8')
    env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PIP_NO_INDEX='1',
        PYTHONPATH=project+';'+testroot,MSYS2_ENV_CONV_EXCL='PYTHONPATH',WFA_CPU_COUNT='2')
    # Restore exactly the private test trees restored by the original test.sh.
    if (tests/'hidden/restore').exists():shutil.copytree(tests/'hidden/restore',a.project,dirs_exist_ok=True)
    if (tests/'hidden/judge').exists():shutil.copytree(tests/'hidden/judge',a.project,dirs_exist_ok=True)
    if (tests/'hidden/tests').exists():shutil.copytree(tests/'hidden/tests',a.project/'tests',dirs_exist_ok=True)
    completed=None;command=[]
    for script in ['grade.py','chain_reward.py']:
        command=[py,'-X','utf8','-I','-B',str(tests/script)]
        with (a.logs/(script+'.stdout.log')).open('wb') as stdout,(a.logs/(script+'.stderr.log')).open('wb') as stderr:
            completed=subprocess.run(command,cwd=a.project,env=env,stdout=stdout,stderr=stderr,timeout=config['test_timeout_seconds'])
        if completed.returncode:break
    (a.logs/'transport.json').write_text(json.dumps({'python':py,'command':command,'trusted_scripts':receipts,'execution_config':native},ensure_ascii=False,indent=2),encoding='utf-8')
    reward=a.logs/'reward.json'
    if completed.returncode or not reward.is_file():
        raise RuntimeError('Original SWE verifier did not finish: exit='+str(completed.returncode)+'; logs='+logs)
    result=json.loads(reward.read_text(encoding='utf-8'))
    outcome={'status':'graded','backend':'windows-native','full_success':bool(result['full_success']),
        'scores':{'required_recall':float(result['recall']),'regression_precision':float(result['precision']),
                  'overall_score':float(result['reward'])},'diagnostics':result}
    (a.logs/'outcome.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        if '--logs' in sys.argv:
            logs=Path(sys.argv[sys.argv.index('--logs')+1]);logs.mkdir(parents=True,exist_ok=True)
            (logs/'outcome.json').write_text(json.dumps({'status':'infrastructure_error','error':str(exc)}),encoding='utf-8')
        raise
