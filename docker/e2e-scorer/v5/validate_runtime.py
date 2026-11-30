#!/usr/bin/env python3
"""Retain the v0.4 CLI/Office/browser checks and require actual video decoding."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--evidence-dir',type=Path)
    args,_=parser.parse_known_args()
    base=subprocess.run([sys.executable,'/opt/validate-scorer-runtime-base.py',*sys.argv[1:]],
                        check=True,capture_output=True,text=True,timeout=600)
    result=json.loads(base.stdout)
    path=Path('/opt/runtime-score-skill/scripts/offline_video_validate.py')
    spec=importlib.util.spec_from_file_location('scorer_video_probe',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix='scorer-media-smoke-') as temporary:
        target=args.evidence_dir/'video' if args.evidence_dir else Path(temporary)
        result['video']=module.probe(target)
    data=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:args.output.write_text(data)
    print(data,end='')


if __name__=='__main__':main()
