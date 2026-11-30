import errno
import hashlib
import json
import os
import unittest
import zipfile
from unittest.mock import patch

from src.e2e.artifacts import freeze_metadata_files, inventory
from src.e2e.common import read_json
from src.e2e.common import E2EError
from src.e2e.export_support import ExportProgress, RUNTIME_DIRS, RUNTIME_POLICY, runtime_member
from src.e2e.engine import run_batch
from src.e2e.packages import export_package, import_package
from tests.e2e import test_scheduler as scheduler_fixture


class ResultPackageTests(unittest.TestCase):
    def setUp(self):
        self.fixture = scheduler_fixture.SchedulerTests()
        self.fixture.setUp()
        run_batch(self.fixture.root, self.fixture.config, driver_factory=self.fixture.factory)

    def tearDown(self):
        self.fixture.tearDown()

    def test_export_progress_has_all_stages_and_inventories_stage_only_once(self):
        output = self.fixture.root / "exports/progress.zip"
        phases = []
        original = ExportProgress.update
        def capture(progress, phase=None, **kwargs):
            if phase:
                phases.append(phase)
            return original(progress, phase, **kwargs)
        with patch.object(ExportProgress, 'update', capture), patch('src.e2e.packages.inventory', wraps=inventory) as scan:
            export_package(self.fixture.root, output, keys=["unit/run-0001/t0"])
        progress = read_json(output.with_suffix('.zip.progress.json'))
        self.assertEqual(progress['status'], 'completed')
        self.assertEqual(progress['phase'], 'completed')
        self.assertTrue({'prepare', 'inventory', 'compress', 'verify', 'cleanup', 'completed'}.issubset(phases))
        self.assertEqual(scan.call_count, 1)

    def test_oversize_is_rejected_before_compression_and_has_a_failure_receipt(self):
        output = self.fixture.root / "exports/too-large.zip"
        with patch('src.e2e.packages.PACKAGE_BYTES', 1):
            with self.assertRaisesRegex(E2EError, 'BEFORE_COMPRESSION'):
                export_package(self.fixture.root, output, keys=["unit/run-0001/t0"])
        progress = read_json(output.with_suffix('.zip.progress.json'))
        self.assertEqual(progress['status'], 'failed')
        self.assertIn('LIMIT_EXCEEDED', progress['error'])
        self.assertFalse(output.exists())
        self.assertFalse(any(output.parent.glob('.execution-results.zip.*')))

    def test_filter_is_the_verified_web_skill_policy_and_preserves_source_files(self):
        self.assertEqual(RUNTIME_DIRS, {'.cache', '.vite', 'node_modules'})
        self.assertEqual(RUNTIME_POLICY['schema_version'], 'wildclawbench.web-e2e-runtime-directory-policy/v1')
        for path in ['collect/workspace/app/node_modules/pkg/a.js', 'failure-quiesced-collect/workspace/.vite/a']:
            self.assertTrue(runtime_member(path))
        for path in ['collect/workspace/package-lock.json', 'collect/workspace/src/app.js',
                     'trace/node_modules/call.json', 'collect/workspace/dist/app.js', 'collect/workspace/__pycache__/answer.pyc']:
            self.assertFalse(runtime_member(path))

    def test_capsule_receipt_cannot_redirect_import_to_a_host_archive(self):
        output = self.fixture.root / "exports/safe.zip"
        export_package(self.fixture.root, output, keys=["unit/run-0001/t0"])
        with zipfile.ZipFile(output) as source:
            members = [(info, source.read(info)) for info in source.infolist()]
        receipt_name = next(info.filename for info, _ in members if info.filename.startswith('capsules/') and info.filename.endswith('/receipt.json'))
        data = dict((info.filename, raw) for info, raw in members)
        value = json.loads(data[receipt_name]); value['archive'] = '../../outside.zip'
        data[receipt_name] = json.dumps(value).encode()
        integrity = json.loads(data['package-integrity.json'])
        row = next(row for row in integrity['entries'] if row['path'] == receipt_name)
        row.update(size=len(data[receipt_name]), sha256=hashlib.sha256(data[receipt_name]).hexdigest())
        data['package-integrity.json'] = json.dumps(integrity).encode()
        malicious = output.with_name('redirected.zip')
        with zipfile.ZipFile(malicious, 'w') as archive:
            for info, _ in members:
                archive.writestr(info, data[info.filename])
        with self.assertRaisesRegex(E2EError, 'CAPSULE_ARCHIVE_PATH_INVALID'):
            import_package(malicious, None, self.fixture.root / 'rejected-import')

    def test_cleanup_failure_preserves_a_verified_export_and_receipt(self):
        output = self.fixture.root / "exports/result.zip"
        with patch("src.e2e.packages.remove_temporary_tree", side_effect=OSError(errno.ENOTEMPTY, "metadata writer")):
            receipt = export_package(self.fixture.root, output, keys=["unit/run-0001/t0"])
        self.assertEqual(read_json(output.with_suffix(".zip.json")), receipt)
        self.assertEqual(len(list(output.parent.glob("*-cleanup.json"))), 1)
        self.assertEqual(import_package(output, output.with_suffix(".zip.json"), self.fixture.root / "recipient")["status"], "imported")

    @unittest.skipIf(os.name == "nt", "macOS metadata descriptor replacement")
    def test_export_snapshot_is_stable_with_an_existing_metadata_writer(self):
        output = self.fixture.root / "exports/result.zip"
        writers = []

        def freeze(root):
            path = root / ".DS_Store"
            path.write_bytes(b"observed metadata")
            writers.append(path.open("r+b"))
            freeze_metadata_files(root)

        def capture(root, **kwargs):
            result = inventory(root, **kwargs)
            writers[0].seek(0)
            writers[0].write(b"subsequent update")
            writers[0].flush()
            return result

        try:
            with patch("src.e2e.packages.freeze_metadata_files", side_effect=freeze), patch("src.e2e.packages.inventory", side_effect=capture):
                export_package(self.fixture.root, output, keys=["unit/run-0001/t0"])
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.read(".DS_Store"), b"observed metadata")
        finally:
            for writer in writers:
                writer.close()
