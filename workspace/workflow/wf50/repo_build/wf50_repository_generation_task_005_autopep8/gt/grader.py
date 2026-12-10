"""Native Windows scoring entry; trusted tests execute in a disposable work tree."""
from pathlib import Path
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile


class ScoringInfrastructureError(RuntimeError):
    pass


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_private(private):
    contract = private/'windows-contract.json'
    if not contract.exists():
        contract = private/'scoring_contract.json'
    binding = json.loads(contract.read_text(encoding='utf-8'))
    for relative, expected in binding['private_sha256'].items():
        path = private/relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts or path.is_symlink() or not path.resolve().is_relative_to(private):
            raise ScoringInfrastructureError('Unsafe private asset: '+relative)
        if not path.is_file() or sha(path) != expected:
            raise ScoringInfrastructureError('Private test asset missing or changed: '+relative)
    return contract


def copy_candidate(source, destination):
    root = source.resolve()
    for path in source.rglob('*'):
        is_link = path.is_symlink() or getattr(path, 'is_junction', lambda: False)()
        if is_link and not path.resolve().is_relative_to(root):
            raise ValueError('Candidate path escapes its project')
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('.git', '__pycache__', '.pytest_cache'))


def run_driver(command, *, cwd, env, timeout):
    """Stop the driver and its descendant tree on a native Windows timeout."""
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True, timeout=30)
        else:
            process.kill()
        stdout, stderr = process.communicate(timeout=30)
        raise ScoringInfrastructureError('Windows scoring driver timed out; descendant processes stopped')
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def grade(workspace_path, *, private_path=None, python_executable=None, evidence_dir=None, emit_receipt=True, calibrate=False, **kwargs):
    root = Path(workspace_path).resolve()
    private = Path(private_path).resolve() if private_path else Path(__file__).resolve().parent
    binding = verify_private(private)
    config = json.loads((private/'score-contract.json').read_text(encoding='utf-8'))
    zero = {k: 0.0 for k in [*config['score_keys'], 'overall_score']}
    candidate = root/'results/project'
    if not candidate.is_dir():
        return zero
    evidence = Path(evidence_dir).resolve() if evidence_dir else Path(tempfile.mkdtemp(prefix='astudio-windows-score-'))
    evidence.mkdir(parents=True, exist_ok=True)
    if config['family'] in {'NL2Repo','LoopsBench','WorkflowArenaSWE'} and not python_executable:
        registry_path=Path(os.environ.get('ASTUDIO_WINDOWS_RUNTIME_REGISTRY',str(Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'AStudioEval/windows-runtime-registry.json')))
        if not registry_path.is_file():
            raise ScoringInfrastructureError('Windows scoring runtimes are not prepared; run prepare_windows_runtime.py')
        registry=json.loads(registry_path.read_text(encoding='utf-8'))
        python_executable=registry.get('runtimes',{}).get(config['source_id'],{}).get('python')
        if not python_executable or not Path(python_executable).is_file():
            raise ScoringInfrastructureError('No prepared Windows runtime for '+config['source_id'])
    python = str(python_executable or sys.executable)
    helper = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='astudio-windows-scratch-',ignore_cleanup_errors=True) as temporary:
        scratch = Path(temporary);project = scratch/'project'
        copy_candidate(candidate, project)
        tests = scratch/'tests'
        if config['family'] == 'WorkflowArena':
            shutil.copytree(private/'upstream', tests, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            manifest = json.loads((private/'test_manifest.json').read_text(encoding='utf-8'))
            for item in manifest['assets']:
                if not item['path'].startswith('upstream/'):
                    continue
                target = tests/item['path'].removeprefix('upstream/');target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(private/'hidden_tests'/item.get('storage_path', item['path']), target)
            command = [python, '-X', 'utf8', '-B', str(helper/'windows_wfa_driver.py'),
                       '--config', str(private/'score-contract.json'), '--tests', str(tests),
                       '--project', str(project), '--native', str(private/'native.py'), '--logs', str(evidence)]
        elif config['family'] == 'WorkflowArenaSWE':
            command=[python,'-X','utf8','-B',str(helper/'windows_swe_runner.py'),'--private',str(private),'--project',str(project),'--logs',str(evidence)]
        elif config['family'] == 'NL2Repo':
            command = [python, '-X', 'utf8', '-B', str(helper/'windows_nl_driver.py'),
                       '--private', str(private), '--project', str(project), '--logs', str(evidence)]
            if calibrate:command.append('--calibrate')
        elif config['family']=='LoopsBench':
            command=[python,'-X','utf8','-B',str(helper/'windows_loops_driver.py'),
                     '--private',str(private),'--project',str(project),'--logs',str(evidence)]
        else:
            raise ScoringInfrastructureError('No Windows backend validated for '+config['family'])
        env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
        completed = run_driver(command, cwd=project, env=env, timeout=config['test_timeout_seconds']+650)
        (evidence/'driver.stdout.log').write_bytes(completed.stdout)
        (evidence/'driver.stderr.log').write_bytes(completed.stderr)
        outcome_file = evidence/'outcome.json'
        if not outcome_file.is_file():
            raise ScoringInfrastructureError('Windows test driver did not produce an outcome; evidence='+str(evidence))
        outcome = json.loads(outcome_file.read_text(encoding='utf-8'))
        if completed.returncode or outcome.get('status') != 'graded':
            raise ScoringInfrastructureError(str(outcome.get('error', 'Windows test execution failed'))+'; evidence='+str(evidence))
        values = {k: float(outcome['scores'][k]) for k in [*config['score_keys'], 'overall_score']}
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in values.values()):
            raise ScoringInfrastructureError('Invalid original test score')
        receipt = {'backend': 'windows-native', 'command': command, 'returncode': completed.returncode,
                   'private_binding_sha256': sha(binding), 'outcome_sha256': sha(outcome_file),
                   'evidence': str(evidence), 'scores': values}
        (evidence/'execution_record.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
        if emit_receipt:print(json.dumps({'windows_scoring_evidence': receipt}, ensure_ascii=False))
        return values
