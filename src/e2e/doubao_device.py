"""Verify native registration and restrict the cloned device to serial dispatch.

This guard does not rewrite profile/login data. Device registration belongs to
the native client/template; inventing an identifier would not register a device.
"""
import base64
import hashlib
import json
from .common import E2EError, atomic_json

# Observed in independent clones of the pinned 20261125 template. Keep only a
# digest in public evidence; never export Local State or its encryption keys.
CLONED_DEVICE_SHA256 = "5961b0dd3501e3069be8da356ef49c8376f1e085c26ff714eec9189eb914cf20"


def validate(observation, *, serial_admitted=False):
    device = observation.get("device_sha256")
    if not observation.get("registered") or device == hashlib.sha256(b"").hexdigest():
        raise E2EError("DOUBAOWORK_DEVICE_REGISTRATION_MISSING: native device registration must succeed before execution")
    if device == CLONED_DEVICE_SHA256 and not serial_admitted:
        raise E2EError("DOUBAOWORK_TEMPLATE_DEVICE_CLONED: a serial reservation is required")
    if not isinstance(device, str) or len(device) != 64 or any(c not in "0123456789abcdef" for c in device):
        raise E2EError("DOUBAOWORK_DEVICE_OBSERVATION_INVALID")


def verify(driver, sid):
    script = r"""from pathlib import Path
import hashlib, json
path = Path(r'C:\Users\Docker\AppData\Local\DoubaoWork\User Data\Local State')
state = json.loads(path.read_text(encoding='utf-8-sig'))
device = state.get('aha', {}).get('device', {}).get('device_id', '')
if not isinstance(device, str): device = ''
print(json.dumps({'registered': bool(device) and device != '0',
    'device_sha256': hashlib.sha256(device.encode()).hexdigest(),
    'source': 'native-local-state-device/v1'}))
"""
    # The interpreter is part of the pinned 20261125 Windows guest runtime.
    command = [r'C:\Users\Docker\AppData\Local\Programs\Python\Python312\python.exe', '-c',
        'import base64;exec(base64.b64decode(' + repr(base64.b64encode(script.encode()).decode()) + '))']
    result = driver.client.windows_execute(sid, command, timeout=30)
    try:
        observation = json.loads(result['output'])
    except (KeyError, ValueError) as error:
        raise E2EError('DOUBAOWORK_DEVICE_OBSERVATION_INVALID') from error
    if not isinstance(observation, dict):
        raise E2EError("DOUBAOWORK_DEVICE_OBSERVATION_INVALID")
    # Save diagnostic evidence even when the gate rejects this template.
    from .doubao_serial import owns
    serial_admitted = (getattr(driver, "store", None) is not None
                       and owns(driver.batch, driver.store.get(driver.key)))
    atomic_json(driver.staging / "metadata/doubaowork-device.json",
        {"schema": "wildclawbench.doubaowork-device/v1", "session_id": sid, **observation,
         "serial_admitted": serial_admitted, "known_cloned_device": observation.get("device_sha256") == CLONED_DEVICE_SHA256})
    validate(observation, serial_admitted=serial_admitted)
