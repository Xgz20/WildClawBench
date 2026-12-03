import base64
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from requests import ReadTimeout

from src.e2e.client_identity import observe, observe_advisory, read_observation, PROFILE
from src.e2e.agentcube import PlatformError
from src.e2e.common import E2EError


class ClientIdentityTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.root=Path(self.directory.name)
        self.driver=SimpleNamespace(product='astudio',task={'prompt_adaptation':{'profile':'v2'}},staging=self.root,client=Mock())
        path=r'C:\Users\fixture\AppData\Local\Programs\AStudio\AStudio.exe'
        self.proof={'profile':PROFILE,'harness':'astronstudio','executable_path':path,'product_version':'3.7.1.255',
                    'executable_sha256':'a'*64,'processes':[{'pid':42,'path':path}]}

    def response(self,proof):
        self.driver.client.windows_execute.return_value={'output':base64.b64encode(json.dumps(proof).encode()).decode()}

    def test_observed_binary_is_retained_and_independent_of_declared_metadata(self):
        self.response(self.proof)
        before=observe(self.driver,'sandbox',lambda s:s,'before')
        after=observe(self.driver,'sandbox',lambda s:s,'after')
        self.assertTrue(after['running_path_verified'])
        self.assertEqual(read_observation(self.root)[0],after)
        self.assertEqual(before['product_version'],'3.7.1.255')

    def test_mid_execution_binary_change_is_not_silently_accepted(self):
        self.response(self.proof);observe(self.driver,'sandbox',lambda s:s,'before')
        changed={**self.proof,'executable_sha256':'b'*64};self.response(changed)
        with self.assertRaisesRegex(E2EError,'CLIENT_IDENTITY_DRIFT'):
            observe(self.driver,'sandbox',lambda s:s,'after')
        self.assertFalse((self.root/'metadata/client-identity-after.json').exists())

    def test_wrong_running_installation_and_malformed_proofs_fail_closed(self):
        bad=copy.deepcopy(self.proof);bad['processes'][0]['path']=r'C:\Other\AStudio.exe';self.response(bad)
        with self.assertRaisesRegex(E2EError,'CLIENT_PROCESS_INSTALLATION_MISMATCH'):
            observe(self.driver,'sandbox',lambda s:s,'before')
        self.response({'profile':PROFILE})
        with self.assertRaisesRegex(E2EError,'CLIENT_IDENTITY_UNVERIFIED: stage=before attempts=1 reasons=invalid_proof_fields'):
            observe(self.driver,'sandbox',lambda s:s,'before')
        self.assertEqual(self.driver.client.windows_execute.call_count,2)

    @patch('src.e2e.client_identity.time.sleep')
    def test_after_probe_recovers_transport_timeout_in_place(self, sleep):
        self.response(self.proof)
        before = observe(self.driver, 'sandbox', lambda s: s, 'before')
        execute = self.driver.client.windows_execute
        execute.reset_mock()
        timeout = PlatformError('transport error with private endpoint', uncertain=True)
        timeout.__cause__ = ReadTimeout()
        execute.side_effect = [timeout, execute.return_value]

        after = observe(self.driver, 'sandbox', lambda s: s, 'after')

        self.assertEqual(after, before)
        self.assertEqual(read_observation(self.root)[0], after)
        self.assertEqual([call.args[0] for call in execute.call_args_list], ['sandbox'] * 2)
        self.assertEqual(len({call.args[1] for call in execute.call_args_list}), 1)
        self.assertEqual([call.kwargs['timeout'] for call in execute.call_args_list], [20, 20])
        sleep.assert_called_once_with(1)

    @patch('src.e2e.client_identity.time.sleep')
    def test_exhausted_probe_reports_only_safe_reasons_and_preserves_before(self, _):
        self.response(self.proof)
        before = observe(self.driver, 'sandbox', lambda s: s, 'before')
        self.driver.client.windows_execute.side_effect = [
            {}, {'output': 'private value!'},
        ]
        warning = observe_advisory(self.driver, 'sandbox', lambda s: s, 'after')
        self.assertEqual(warning['status'], 'unavailable')
        self.assertEqual(warning['reason'], 'CLIENT_IDENTITY_UNVERIFIED: stage=after attempts=2 '
                                           'reasons=missing_or_empty_output,invalid_base64')
        self.assertEqual(read_observation(self.root), (None, {'status': 'unavailable', 'warnings': [warning]}))
        self.assertEqual(json.loads((self.root/'metadata/client-identity-before.json').read_text()), before)
        self.assertFalse((self.root/'metadata/client-identity-after.json').exists())

    def test_missing_session_and_authorization_rejection_are_not_retried(self):
        execute = self.driver.client.windows_execute
        for message in ('AGENTCUBE_SESSION_NOT_FOUND', 'WINDOWS_EXECUTE_HTTP_403: rejected'):
            with self.subTest(message=message):
                execute.reset_mock()
                error = PlatformError(message)
                execute.side_effect = error
                with self.assertRaises(PlatformError) as caught:
                    observe(self.driver, 'sandbox', lambda s: s, 'after')
                self.assertIs(caught.exception, error)
                execute.assert_called_once()

    def test_legacy_attempt_has_no_fabricated_observation(self):
        self.driver.task={}
        self.assertIsNone(observe(self.driver,'sandbox',lambda s:s,'before'))
        self.driver.client.windows_execute.assert_not_called()
        self.assertEqual(read_observation(self.root), (None, None))

    def test_advisory_conflict_is_not_reported_as_observed(self):
        self.response(self.proof)
        observe_advisory(self.driver, 'sandbox', lambda s: s, 'before')
        self.response({**self.proof, 'executable_sha256': 'b' * 64})
        warning = observe_advisory(self.driver, 'sandbox', lambda s: s, 'after')
        self.assertEqual(warning, {'status': 'conflicting_records', 'stage': 'after', 'reason': 'CLIENT_IDENTITY_DRIFT'})
        self.assertEqual(read_observation(self.root), (None, {'status': 'conflicting_records', 'warnings': [warning]}))

    def test_missing_baseline_keeps_warning_without_another_probe(self):
        execute = self.driver.client.windows_execute
        execute.side_effect = PlatformError('WINDOWS_EXECUTE_HTTP_403: private details')
        warning = observe_advisory(self.driver, 'sandbox', lambda s: s, 'before')
        self.assertEqual(warning, {'status': 'unavailable', 'stage': 'before', 'reason': 'WINDOWS_IDENTITY_PROBE_REJECTED'})
        self.assertIsNone(observe_advisory(self.driver, 'sandbox', lambda s: s, 'after'))
        execute.assert_called_once()
        self.assertEqual(read_observation(self.root), (None, {'status': 'unavailable', 'warnings': [warning]}))


if __name__=='__main__':unittest.main()
