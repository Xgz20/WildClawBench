"""Read-only audit of two exported reports and an optional reviewed gold corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.scoring_calibration import paired,golden_check


def read(path):
    raw=path.read_bytes();value=json.loads(raw)
    if value.get('schema')=='wildclawbench.unified-report-snapshot/v1':
        from src.unified_reports import validate_snapshot
        validate_snapshot(value)
    return value,hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',required=True,type=Path)
    p.add_argument('--candidate',required=True,type=Path)
    p.add_argument('--golden',type=Path)
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    before,a=read(args.baseline);after,b=read(args.candidate)
    result={'source_sha256':{'baseline':a,'candidate':b},'paired':paired(before,after),
            'new_execution_or_judging':False,'original_results_modified':False}
    if args.golden:
        corpus,c=read(args.golden);result['source_sha256']['golden']=c
        result['golden']=golden_check(corpus,after)
    # A diagnostic may not overwrite a report, prior receipt, or another audit.
    with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps({'output':str(args.output),'verified_pairs':result['paired']['verified_pairs'],
                      'golden_status':result.get('golden',{}).get('status')},ensure_ascii=False))
    return 2 if result.get('golden',{}).get('status')=='FAIL' else 0


if __name__=='__main__':raise SystemExit(main())
