"""Install the GT-owned tests into a disposable scorer, then run original rules."""
from pathlib import Path
import json
import runpy
import shutil


def restore_fixture_paths(hidden, aliases):
    for stored, original in aliases.items():
        if any(Path(p).is_absolute() or '..' in Path(p).parts for p in (stored, original)):
            raise RuntimeError('Unsafe fixture path alias')
        source = hidden/stored;target = hidden/original
        if target.exists() or not source.is_file():
            raise RuntimeError('Invalid fixture path restoration')
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)


def install_hidden_tests(config, hidden, workspace, upstream):
    if config['family'] == 'NL2Repo':
        for relative in config['official_test_paths']:
            if Path(relative).is_absolute() or '..' in Path(relative).parts:
                raise RuntimeError('Unsafe official test path')
            source = hidden/relative
            target = workspace/relative
            if not source.exists():
                raise RuntimeError('Required GT test asset is missing: '+relative)
            if target.is_symlink() or target.is_file():
                target.unlink()
            elif target.is_dir():
                shutil.rmtree(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copyfile(source, target)
    else:
        # Original data/reference files remain in upstream; the actual executed
        # test/checker code is overwritten from the verified hidden_tests tree.
        source = hidden/'upstream'
        if not source.is_dir():
            raise RuntimeError('Required GT native test source is missing')
        shutil.copytree(source, upstream, dirs_exist_ok=True)


def main():
    config = json.loads(Path('/__astudio_score_contract.json').read_text())
    binding = json.loads(Path('/__astudio_hidden_test_binding.json').read_text())
    restore_fixture_paths(Path('/__astudio_hidden_tests'), binding.get('path_aliases', {}))
    install_hidden_tests(config, Path('/__astudio_hidden_tests'), Path('/workspace'), Path('/__astudio_upstream'))
    runpy.run_path('/__astudio_original_native.py', run_name='__main__')


if __name__ == '__main__':
    main()
