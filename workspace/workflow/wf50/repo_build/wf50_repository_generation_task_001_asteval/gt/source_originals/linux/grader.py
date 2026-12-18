"""Validate private tests and run the unchanged upstream scoring bridge."""
from pathlib import Path
import hashlib
import json
import runpy


class ScoringInfrastructureError(RuntimeError):
    pass


def verify_private_tests(private):
    try:
        binding = json.loads((private/'scoring_contract.json').read_text(encoding='utf-8'))
        for relative, expected in binding['private_sha256'].items():
            path = private/relative
            if Path(relative).is_absolute() or '..' in Path(relative).parts or path.is_symlink() or not path.resolve().is_relative_to(private):
                raise ValueError('Unsafe private asset: '+relative)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('Private test/helper drift: '+relative)
        expected = {p.removeprefix('hidden_tests/') for p in binding['private_sha256'] if p.startswith('hidden_tests/')}
        actual = {p.relative_to(private/'hidden_tests').as_posix() for p in (private/'hidden_tests').rglob('*') if p.is_file()}
        if expected != actual:
            raise ValueError('Hidden test inventory differs from its contract')
        return binding
    except (OSError, ValueError, KeyError) as exc:
        raise ScoringInfrastructureError('Trusted test assets unavailable or changed: '+str(exc)) from exc


def grade(workspace_path, **kwargs):
    private = Path(__file__).resolve().parent
    binding = verify_private_tests(private)
    original = runpy.run_path(str(private/'source_originals/grader.py'))
    entry = original['grade']
    # The original scorer still resolves config/native/upstream from this GT.
    entry.__globals__['__file__'] = str(private/'grader.py')
    original_command = entry.__globals__['command']

    def command(args, **options):
        if args[:3] == ['docker', 'start', '--attach']:
            name = args[3]
            original_command(['docker', 'cp', str(private/'hidden_tests'), name+':/__astudio_hidden_tests'])
            original_command(['docker', 'cp', str(private/'scoring_contract.json'), name+':/__astudio_hidden_test_binding.json'])
            original_command(['docker', 'cp', str(private/'native.py'), name+':/__astudio_original_native.py'])
            original_command(['docker', 'cp', str(private/'hidden_test_bootstrap.py'), name+':/__astudio_native.py'])
        return original_command(args, **options)

    entry.__globals__['command'] = command
    result = entry(workspace_path=workspace_path, **kwargs)
    print(json.dumps({'trusted_test_binding': {
        'manifest_sha256': hashlib.sha256((private/'scoring_contract.json').read_bytes()).hexdigest(),
        'hidden_asset_count': binding['hidden_asset_count'],
        'source': 'workspace/gt/hidden_tests',
        'original_scoring_functions_unchanged': True,
    }}, ensure_ascii=False))
    return result
