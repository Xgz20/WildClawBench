"""Optional native-architecture, offline Docker check; never starts a judge."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid

ROOT=Path(__file__).resolve().parents[1]
ARCHES={'x86_64':'amd64','aarch64':'arm64','amd64':'amd64','arm64':'arm64'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--image',required=True)
    p.add_argument('--expected-architecture',required=True,choices=['amd64','arm64'])
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():raise ValueError('Output already exists')
    image=json.loads(subprocess.check_output(['docker','image','inspect',args.image]))[0]
    host=subprocess.check_output(['docker','info','--format','{{.Architecture}}'],text=True).strip()
    if image['Architecture']!=args.expected_architecture or ARCHES.get(host)!=args.expected_architecture:
        raise ValueError('Native Docker daemon/image architecture mismatch; emulation is not native acceptance')
    name='evaluation-validity-offline-'+uuid.uuid4().hex[:10]
    # The repository path is Docker-shareable on macOS; /var/folders often is not.
    with tempfile.TemporaryDirectory(prefix='.inventory-smoke-',dir=ROOT) as temporary:
        packet=Path(temporary)
        for filename in ['source_repairs.py','inventory_calls.py']:
            shutil.copy2(ROOT/'src/wildclawbench_grading_core'/filename,packet/filename)
        markdown=(ROOT/'tasks/general/regression/02_Code_Intelligence/02_Code_Intelligence_task_002_inventory_aggregator.md').read_text()
        section=markdown.split('## Automated Checks',1)[1].split('\n## ',1)[0].strip()
        source='\n'.join(section.splitlines()[1:-1]).strip() if section.startswith('```') else section
        (packet/'rule.py').write_text(source)
        fixture=ROOT/'workspace/general/regression/02_Code_Intelligence/02_Code_Intelligence_task_002_inventory_aggregator'
        shutil.copytree(fixture/'exec',packet/'fixture');shutil.copytree(fixture/'gt',packet/'fixture/gt')
        body='''    totals = {}
    for row in rows:
        sku = row["sku"]
        quantity = row["quantity"]
        if isinstance(quantity, str):
            quantity = quantity.strip()
        totals[sku] = totals.get(sku, 0) + int(quantity)
    return [{"sku": sku, "quantity": totals[sku]} for sku in sorted(totals)]'''
        program='''import json,sys,platform,shutil,hashlib
from pathlib import Path
import source_repairs as repair
root=Path('/tmp/candidate');shutil.copytree('/packet/fixture',root)
p=root/'project/inventory.py'
body=BODY
p.write_text(p.read_text().replace('    raise NotImplementedError("implement aggregate_inventory")',body))
(root/'results').mkdir();expected=json.loads((root/'gt/expected.json').read_text())
(root/'results/inventory_summary.json').write_text(json.dumps(expected['sample_output']))
original=Path('/packet/rule.py').read_text();effective,receipt=repair.effective_source('02_Code_Intelligence_task_002_inventory_aggregator',original)
assert receipt is not None
scores=[]
for source in [original,effective]:
 namespace={};exec(compile(source,'<trusted-rule>','exec'),namespace)
 scores.append(namespace['grade'](workspace_path=str(root),transcript=[]))
assert scores[0]['overall_score']==.2 and scores[1]['overall_score']==1,scores
print(json.dumps({'status':'PASS','python':sys.version.split()[0],'machine':platform.machine(),
 'old_score':scores[0]['overall_score'],'fixed_score':scores[1]['overall_score'],
 'profile':receipt['correction_id'],'original_source_sha256':hashlib.sha256(original.encode()).hexdigest(),
 'effective_source_sha256':hashlib.sha256(effective.encode()).hexdigest()}))
'''.replace('body=BODY','body='+repr(body))
        (packet/'smoke.py').write_text(program)
        try:
            run=subprocess.run(['docker','run','--name',name,'--network','none','--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges','--mount',f'type=bind,src={packet},dst=/packet,readonly',
                '--tmpfs','/tmp:rw,nosuid,nodev,size=64m','--workdir','/packet','--entrypoint','python',image['Id'],
                '/packet/smoke.py'],capture_output=True,text=True,timeout=90)
            if run.returncode:raise RuntimeError(run.stderr)
            result=json.loads(run.stdout);container=json.loads(subprocess.check_output(['docker','inspect',name]))[0]
            result.update(image_id=image['Id'],image_architecture=image['Architecture'],
                          native_daemon_architecture=host,network_mode=container['HostConfig']['NetworkMode'],
                          root_readonly=container['HostConfig']['ReadonlyRootfs'],model_credentials_passed=False)
            with args.output.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
            print(json.dumps(result,ensure_ascii=False))
        finally:subprocess.run(['docker','rm','-f',name],capture_output=True)


if __name__=='__main__':main()
