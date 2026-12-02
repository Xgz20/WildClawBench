import base64
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from src.e2e.client_identity import observe,read_observation,PROFILE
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
        self.assertEqual(read_observation(self.root),after)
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
        with self.assertRaisesRegex(E2EError,'CLIENT_IDENTITY_UNVERIFIED'):
            observe(self.driver,'sandbox',lambda s:s,'before')

    def test_legacy_attempt_has_no_fabricated_observation(self):
        self.driver.task={}
        self.assertIsNone(observe(self.driver,'sandbox',lambda s:s,'before'))
        self.driver.client.windows_execute.assert_not_called()
        self.assertIsNone(read_observation(self.root))

    def test_identity_gate_failure_is_an_environment_fault_and_stops_cascading_dispatch(self):
        from src.e2e.engine import _error_record
        for code in ['CLIENT_IDENTITY_UNVERIFIED','CLIENT_IDENTITY_DRIFT','CLIENT_PROCESS_INSTALLATION_MISMATCH']:
            record=_error_record(E2EError(code))
            self.assertEqual(record['fault_domain'],'evaluation_environment')
            self.assertEqual(record['fault_scope'],'batch')


if __name__=='__main__':unittest.main()
