from pathlib import Path
import json

import pytest

from src.e2e.artifacts import seal_execution, verify_backup, _verify_archive, remove_temporary_tree
from src.e2e.common import E2EError, file_sha256
from src.e2e.export_support import ExportProgress, project_web_execution, verify_projection, filtered_entries


def test_projection_preserves_source_and_omits_only_skill_runtime_directories(tmp_path):
    execution = tmp_path / 'execution'; workspace = execution / 'staging/collect/workspace'
    for name, content in [('app/index.html', b'<html>candidate</html>'), ('app/package-lock.json', b'lock'),
                          ('app/dist/app.js', b'published build'), ('app/src/answer.js', b'answer'),
                          ('app/node_modules/pkg/dependency.js', b'dependency' * 10000),
                          ('app/.cache/cache.bin', b'cache'), ('app/.vite/cache.js', b'vite')]:
        p = workspace / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(content)
    raw_trace = execution / 'staging/trace/raw/trace.jsonl'; raw_trace.parent.mkdir(parents=True)
    raw_trace.write_bytes(b'original trajectory')
    identity = {'batch_id': 'batch', 'unit_id': 'unit', 'task_id': 'task', 'attempt_id': 'attempt'}
    receipt = seal_execution(execution, identity)
    source_zip = execution / receipt['archive']; source_sha = file_sha256(source_zip)
    output = tmp_path / 'output'; output.mkdir()
    progress = ExportProgress(output / 'result.zip'); progress.update('prepare')
    capsule = output / 'capsule'; restored = tmp_path / 'filtered'
    original, projection = project_web_execution(execution, capsule, restored, progress)
    assert original == receipt and projection['omitted_entries'] > 0
    assert file_sha256(source_zip) == source_sha
    verify_backup(execution)
    derived = verify_projection(capsule)
    rows = _verify_archive(capsule / derived['archive'], derived['seal_sha256'])['entries']
    names = {row['path'] for row in rows}
    assert not any('/node_modules/' in name or '/.vite/' in name or '/.cache/' in name for name in names)
    for name in ['collect/workspace/app/index.html', 'collect/workspace/app/package-lock.json',
                 'collect/workspace/app/dist/app.js', 'collect/workspace/app/src/answer.js', 'trace/raw/trace.jsonl']:
        assert name in names
        assert (restored / name).read_bytes() == (execution / 'original' / name).read_bytes()
    assert (capsule / 'execution-export.zip').stat().st_size < source_zip.stat().st_size
    # The provenance itself is verified, not merely supplied as a label.
    p = capsule / 'projection.json'; value = json.loads(p.read_text())
    value['source_archive_sha256'] = '0' * 64; p.write_text(json.dumps(value))
    with pytest.raises(E2EError, match='PROVENANCE'):
        verify_projection(capsule)
    remove_temporary_tree(execution); remove_temporary_tree(restored)


def test_candidate_files_named_like_runtime_directories_are_not_dropped():
    rows = [{'path': 'collect/workspace/node_modules', 'kind': 'file'},
            {'path': 'collect/workspace/cache/node_modules', 'kind': 'symlink'},
            {'path': 'collect/workspace/app/node_modules', 'kind': 'directory'},
            {'path': 'collect/workspace/app/node_modules/package.json', 'kind': 'file'}]
    kept, omitted = filtered_entries(rows)
    assert kept == rows[:2] and omitted == rows[2:]
