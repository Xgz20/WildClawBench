"""Native equivalent of the upstream pytest/leafreport/tee command pipeline."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys


def main():
    p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,required=True);a=p.parse_args()
    spec=json.loads(a.spec.read_text(encoding='utf-8'));logs=Path(spec['logs']);gid=spec['id']
    output=logs/(gid+'.pytest.txt')
    with output.open('wb') as stdout:
        process=subprocess.Popen([sys.executable,'-X','utf8','-m','pytest',*spec['pytest_args']],cwd=spec['project'],stdout=stdout,stderr=subprocess.STDOUT)
        try:code=process.wait(timeout=spec['timeout'])
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=30)
            raise RuntimeError('Original pytest group timed out: '+gid)
    report=logs/(gid+'.txt')
    if spec.get('leafreport'):
        with report.open('wb') as stdout,(logs/(gid+'.counts.txt')).open('wb') as stderr:
            converted=subprocess.run([sys.executable,'-X','utf8','-I',spec['leafreport'],str(logs/(gid+'.jsonl'))],stdout=stdout,stderr=stderr,timeout=120)
        if converted.returncode:raise RuntimeError('Original leaf reporter failed: '+gid)
    else:report.write_bytes(output.read_bytes())
    (logs/(gid+'.windows-command.json')).write_text(json.dumps({'pytest_exit_code':code,'actual_pytest_args':spec['pytest_args'],'upstream_pipeline_exit':'tee-compatible','tests_changed':False},ensure_ascii=False,indent=2),encoding='utf-8')
    sys.stdout.buffer.write(report.read_bytes())
    return 0


if __name__=='__main__':raise SystemExit(main())
