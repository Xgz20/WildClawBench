"""Native, offline scoring bridge. Candidate files are never modified in place.

Docker is a scoring-side prerequisite. Images must be prepared before grading;
grading never pulls an image, installs host dependencies, or calls a model/API.
docker cp is used instead of bind mounts so nested workers do not confuse host paths.
"""
from pathlib import Path
import json,math,shutil,subprocess,tempfile,uuid


class ScoringInfrastructureError(RuntimeError):pass


def command(args,*,timeout=120):
    try:r=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    except (OSError,subprocess.TimeoutExpired) as exc:raise ScoringInfrastructureError(str(exc)) from exc
    if r.returncode:raise ScoringInfrastructureError(f'{args[0]} {args[1]} failed ({r.returncode}): {r.stderr[-1800:]}')
    return r


def copy_candidate(source,dest):
    source=source.resolve()
    for item in source.rglob('*'):
        if item.is_symlink() and not item.resolve().is_relative_to(source):
            raise ValueError('Candidate symlink escapes the submitted project')
    shutil.copytree(source,dest,symlinks=False,ignore=shutil.ignore_patterns('.git','__pycache__','.pytest_cache'))


def grade(workspace_path,**kwargs):
    root=Path(workspace_path).resolve();private=Path(__file__).resolve().parent
    config=json.loads((private/'score-contract.json').read_text(encoding='utf-8'))
    zero={key:0.0 for key in config['score_keys']};zero['overall_score']=0.0
    candidate=root/'results'/'project'
    if not candidate.is_dir():return zero
    if not shutil.which('docker'):raise ScoringInfrastructureError('Docker CLI is absent; prepare the declared scoring runtime first')
    command(['docker','info','--format','{{.OSType}}'])
    inspected=command(['docker','image','inspect',config['image']])
    image=json.loads(inspected.stdout)[0]
    if image.get('Os')!='linux':raise ScoringInfrastructureError('Native scoring requires Linux containers')
    if config['family']!='NL2Repo':
        label=image.get('Config',{}).get('Labels') or {}
        if label.get('org.astudio.dynamic-workflow.contract')!=config['runtime_contract_sha256']:
            raise ScoringInfrastructureError('Scoring image does not match this task contract')
    name='astudio-wf-grade-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix='astudio-workflow-score-') as temporary:
        work=Path(temporary);snapshot=work/'candidate'
        try:copy_candidate(candidate,snapshot)
        except ValueError:return zero
        create=['docker','create','--name',name,'--network','none','--pull','never','--entrypoint','python3']
        for capability in config.get('container_capabilities',[]):create.extend(['--cap-add',capability])
        create.extend([config['image'],'/__astudio_native.py'])
        command(create)
        try:
            command(['docker','cp',str(snapshot),name+':/__astudio_candidate'])
            command(['docker','cp',str(private/'native.py'),name+':/__astudio_native.py'])
            command(['docker','cp',str(private/'score-contract.json'),name+':/__astudio_score_contract.json'])
            if config['family']!='NL2Repo':
                command(['docker','cp',str(private/'upstream')+'/.',name+':/__astudio_upstream'])
            # The native runner records candidate failures itself. A missing outcome,
            # Docker failure or outer watchdog expiry is an infrastructure error.
            command(['docker','start','--attach',name],timeout=config['test_timeout_seconds']+90)
            command(['docker','cp',name+':/__astudio_logs',str(work/'native-logs')])
            outcome_path=work/'native-logs'/'outcome.json'
            if not outcome_path.is_file():raise ScoringInfrastructureError('Native evaluator produced no outcome')
            outcome=json.loads(outcome_path.read_text(encoding='utf-8'))
            if outcome.get('status')!='graded':raise ScoringInfrastructureError(outcome.get('error','Native scoring failed'))
            values=outcome['scores']
            result={key:float(values[key]) for key in [*config['score_keys'],'overall_score']}
            if any(not math.isfinite(v) or not 0<=v<=1 for v in result.values()):
                raise ScoringInfrastructureError('Native score is not a finite fraction')
            print(json.dumps({'native_scoring_evidence':{'source_id':config['source_id'],'image_id':image['Id'],
                'native_full_success':outcome.get('full_success'),'diagnostics':outcome.get('diagnostics',{}),
                'scores':result}},ensure_ascii=False))
            return result
        finally:
            subprocess.run(['docker','rm','--force',name],capture_output=True,timeout=30)
