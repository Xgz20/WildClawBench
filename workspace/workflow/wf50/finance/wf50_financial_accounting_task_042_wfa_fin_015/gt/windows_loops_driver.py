"""Run original portable LoopsBench selections with Windows path/shell transport."""
from pathlib import Path
import argparse
import ast
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from windows_path_loader import Loader


def main():
    p=argparse.ArgumentParser();p.add_argument('--private',type=Path,required=True)
    p.add_argument('--project',type=Path,required=True);p.add_argument('--logs',type=Path,required=True)
    a=p.parse_args();a.logs.mkdir(parents=True,exist_ok=True)
    config=json.loads((a.private/'score-contract.json').read_text(encoding='utf-8'))
    if config.get('mysql_service') or config.get('container_capabilities') or config['source_id']=='task_sql_engine_myjql':
        raise RuntimeError('This native-system case has not been ported to Windows')
    bash=shutil.which('bash') or r'C:\Program Files\Git\bin\bash.exe'
    if not Path(bash).is_file():raise RuntimeError('Git for Windows Bash is required for the original experiment scripts')
    upstream=a.logs/'trusted-upstream';shutil.copytree(a.private/'upstream',upstream)
    manifest=json.loads((a.private/'test_manifest.json').read_text(encoding='utf-8'))
    for row in manifest['assets']:
        if row['path'].startswith('upstream/'):
            target=upstream/row['path'].removeprefix('upstream/');target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(a.private/'hidden_tests'/row.get('storage_path',row['path']),target)
    tests=a.logs/'tests';shutil.copytree(upstream/'tests',tests)
    if (upstream/'base_tests').exists():
        target=a.project/'tests'
        if target.exists():shutil.rmtree(target)
        shutil.copytree(upstream/'base_tests',target)
    mapping={'/opt/test-venv/bin/python':sys.executable.replace('\\','/'),
             '/__astudio_logs':a.logs.as_posix(),'/__astudio_upstream':upstream.as_posix(),
             '/workspace':a.project.as_posix(),'/tests':tests.as_posix(),'/app':a.project.as_posix(),
             '/tmp':(a.logs/'tmp').as_posix()}
    (a.logs/'tmp').mkdir(exist_ok=True)
    loader=Loader(tests,mapping)
    receipts=[]
    # pytest has its own assertion loader. Stage path-only AST translations so
    # it sees unchanged assertions with the Windows filesystem locations.
    for directory in [tests,a.project/'tests']:
        if not directory.exists():continue
        for path in directory.rglob('*.py'):
            raw=path.read_bytes()
            try:tree=ast.parse(raw)
            except SyntaxError:continue
            changes=[]
            class Paths(ast.NodeTransformer):
                def visit_Constant(self,node):
                    if isinstance(node.value,str):
                        for old,new in mapping.items():
                            if node.value==old or node.value.startswith(old+'/'):
                                changes.append({'line':node.lineno,'original':node.value,'mapped':new+node.value[len(old):]})
                                return ast.copy_location(ast.Constant(new+node.value[len(old):]),node)
                    return node
            tree=Paths().visit(tree)
            if changes:
                import hashlib
                receipts.append({'path':str(path),'source_sha256':hashlib.sha256(raw).hexdigest(),'replacements':changes})
                path.write_text(ast.unparse(ast.fix_missing_locations(tree))+'\n',encoding='utf-8')
    scripts=Path(sys.executable).parent
    alias=scripts/'python3.exe'
    if not alias.exists():shutil.copyfile(sys.executable,alias)
    git_root=Path(bash).parent.parent
    os.environ.update(WORKSPACE=a.project.as_posix(),WORK_DIR=a.project.as_posix(),
        RESULTS_FILE=(a.project/'results.json').as_posix(),PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',
        PYTHONPATH=str(a.project),PIP_NO_INDEX='1')
    os.environ['PATH']=os.pathsep.join([str(scripts),str(Path(bash).parent),str(git_root/'usr/bin'),os.environ.get('PATH','')])
    os.chdir(a.project)
    import pytest
    sys.path.insert(0,str(a.project))
    original_run=subprocess.run
    shell_receipts=[]
    def transported_run(command,*args,**kwargs):
        temporary=None
        if isinstance(command,(tuple,list)) and command:
            command=list(map(str,command))
            if Path(command[0]).name.lower() in {'bash','bash.exe'}:
                command[0]=str(bash)
                if len(command)>1 and command[1] in {'-c','-lc'} and len(command)>2:
                    command[2]=command[2].replace('/workspace',a.project.as_posix()).replace('/app',a.project.as_posix())
                elif len(command)>1:
                    script=Path(command[1])
                    if not script.is_absolute():script=Path(kwargs.get('cwd',a.project))/script
                    if script.is_file():
                        source=script.read_text(encoding='utf-8')
                        translated=source.replace('/workspace',a.project.as_posix()).replace('/app',a.project.as_posix())
                        if translated!=source:
                            f=tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='\n',prefix='.windows-launch-',suffix='.sh',dir=script.parent,delete=False)
                            with f:f.write(translated)
                            temporary=Path(f.name);command[1]=str(temporary)
                            shell_receipts.append({'source':str(script),'execution_copy':str(temporary),'path_prefixes_only':True})
        try:return original_run(command,*args,**kwargs)
        finally:
            if temporary and temporary.exists():temporary.unlink()
    subprocess.run=transported_run
    native=loader.execute(a.private/'native.py',name='original_native_import')
    def execute_original(command,cwd,timeout,**kwargs):
        if 'pytest' not in command:raise RuntimeError('Unexpected native provisioning command: '+repr(command[:3]))
        start=command.index('pytest')+1
        out=io.StringIO();err=io.StringIO()
        # All selected original tests live here. Avoid collecting the shared
        # Windows Temp ancestor, whose other concurrent scratch dirs disappear.
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code=int(pytest.main([*command[start:],'--rootdir='+str(tests)]))
        (a.logs/'pytest.stdout.log').write_text(out.getvalue(),encoding='utf-8')
        (a.logs/'pytest.stderr.log').write_text(err.getvalue(),encoding='utf-8')
        return code
    native['run']=execute_original
    try:
        values,full,diagnostics=native['loops_score'](config,a.project)
        outcome={'status':'graded','scores':values,'full_success':full,'diagnostics':diagnostics}
    except Exception as exc:
        outcome={'status':'infrastructure_error','error':str(exc),'traceback':traceback.format_exc()}
    outcome.update(backend='windows-native',trusted_test_path_transport=receipts,shell_path_transport=shell_receipts)
    (a.logs/'outcome.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if outcome['status']=='graded' else 2


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        if '--logs' in sys.argv:
            logs=Path(sys.argv[sys.argv.index('--logs')+1]);logs.mkdir(parents=True,exist_ok=True)
            (logs/'outcome.json').write_text(json.dumps({'status':'infrastructure_error','error':str(exc),'traceback':traceback.format_exc()}),encoding='utf-8')
        raise
