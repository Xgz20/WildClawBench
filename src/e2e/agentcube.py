"""AgentCube session, PicoD job and Windows file interfaces."""
from __future__ import annotations

import base64
import json
from dataclasses import asdict, dataclass, field
import os
from pathlib import Path
import re
import shlex
import time
import uuid
from urllib.parse import quote, urlsplit

import requests

from . import DEFAULT_AGENTCUBE_NAMESPACE, DEFAULT_AGENTCUBE_TEMPLATE
from .common import E2EError, identifier, read_json, redact


TEMPLATE_NOT_FOUND = "AGENTCUBE_TEMPLATE_NOT_FOUND"


class PlatformError(E2EError):
    def __init__(self, message: str, *, uncertain: bool = False, platform_code: str | None = None):
        super().__init__(message)
        self.uncertain = uncertain
        self.platform_code = platform_code


class WindowsCommandError(PlatformError):
    """A Windows process exited unsuccessfully with a redacted response."""

    def __init__(self, result: dict, auth_token: str):
        self.diagnostics = {
            key: str(redact(result[key], auth_token))[:4096]
            for key in ("error", "stderr", "output")
            if isinstance(result.get(key), str) and result[key].strip()
        }
        if type(result.get("returncode")) is int:
            self.diagnostics["returncode"] = result["returncode"]
        detail = self.diagnostics.get("error") or self.diagnostics.get("stderr") or ""
        super().__init__("WINDOWS_COMMAND_FAILED: " + detail[:1500])


@dataclass(frozen=True)
class AgentCubeConfig:
    workload_manager_url: str = "http://cyxh-agent-prod.maas.private"
    router_url: str = "http://cyxh-agent-prod.maas.private"
    namespace: str = DEFAULT_AGENTCUBE_NAMESPACE
    template: str = DEFAULT_AGENTCUBE_TEMPLATE
    app_id: str = "AstronEval"
    user_id: str = ""
    active_ttl: int = 10800
    expire_ttl: int = 14400
    trust_env: bool = False
    astudio_runtime: dict | None = None
    chatgpt_gateway_url: str | None = None
    auth_token: str = field(default="", repr=False)
    create_timeout_seconds: int = 900

    @classmethod
    def load(cls, path: Path | None = None, *, template: str | None = None, for_execution: bool = False):
        values = {key.lower(): value for key, value in (read_json(path) if path else {}).items()}
        # Existing deployments may still carry the retired admission field.
        values.pop("preprocessing_profiles", None)
        if for_execution:
            values.pop("astudio_runtime", None)
        elif "astudio_runtime" in values:
            from .windows_runtime import scoring_runtime_options
            values["astudio_runtime"] = scoring_runtime_options(values["astudio_runtime"])
        unknown = set(values) - set(cls.__dataclass_fields__)
        if unknown:
            raise E2EError("AGENTCUBE_CONFIG_UNKNOWN_KEYS: " + ",".join(sorted(unknown)))
        if "auth_token" in values:
            raise E2EError("AGENTCUBE_TOKEN_MUST_USE_ENVIRONMENT")
        values["auth_token"] = os.environ.get("AGENTCUBE_AUTH_TOKEN", "")
        for key in ("app_id", "user_id", "workload_manager_url", "router_url"):
            if os.environ.get("AGENTCUBE_" + key.upper()):
                values[key] = os.environ["AGENTCUBE_" + key.upper()]
        if template:
            values["template"] = template
        result = cls(**values)
        if type(result.trust_env) is not bool:
            raise E2EError("AGENTCUBE_TRUST_ENV_MUST_BE_BOOLEAN")
        if not result.auth_token or not isinstance(result.user_id, str) or not result.user_id.strip():
            raise E2EError("AGENTCUBE_AUTH_TOKEN_AND_USER_ID_REQUIRED")
        if not isinstance(result.app_id, str) or not result.app_id.strip():
            raise E2EError("AGENTCUBE_APP_ID_REQUIRED")
        for endpoint in (result.workload_manager_url, result.router_url):
            if not isinstance(endpoint, str):
                raise E2EError("AGENTCUBE_ENDPOINT_INVALID")
            parsed = urlsplit(endpoint)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
                raise E2EError("AGENTCUBE_ENDPOINT_INVALID")
        if type(result.active_ttl) is not int or type(result.expire_ttl) is not int or not 0 < result.active_ttl <= result.expire_ttl:
            raise E2EError("AGENTCUBE_TTL_INVALID")
        if type(result.create_timeout_seconds) is not int or result.create_timeout_seconds <= 0:
            raise E2EError("AGENTCUBE_CREATE_TIMEOUT_INVALID")
        if result.astudio_runtime is not None:
            from .windows_runtime import validate_runtime
            validate_runtime(result.astudio_runtime)
        if result.chatgpt_gateway_url is not None:
            validate_chatgpt_gateway(result.chatgpt_gateway_url)
        identifier(result.template, "template")
        identifier(result.namespace, "namespace")
        return result

    def public(self) -> dict:
        return {key: value for key, value in asdict(self).items()
                if key != "auth_token"
                and not (key in {"astudio_runtime", "chatgpt_gateway_url"} and value is None)
                # Keep legacy runtime fingerprints stable when using their original timeout.
                and not (key == "create_timeout_seconds" and value == 900)}

    def required_expire_ttl(self, execution_timeout: int, preprocessing_timeout: int = 0, failure_retention_seconds: int = 0) -> int:
        return execution_timeout + preprocessing_timeout + failure_retention_seconds + 2400 + max(0, self.create_timeout_seconds - 900)


def validate_chatgpt_gateway(value: str) -> None:
    if not isinstance(value, str) or not value:
        raise E2EError("CHATGPT_GATEWAY_URL_INVALID")
    try:
        endpoint = urlsplit(value)
    except (TypeError, ValueError) as error:
        raise E2EError("CHATGPT_GATEWAY_URL_INVALID") from error
    if (endpoint.scheme != "https" or not endpoint.hostname or endpoint.username
            or endpoint.password or endpoint.query or endpoint.fragment):
        raise E2EError("CHATGPT_GATEWAY_URL_INVALID")


class AgentCubeClient:
    def __init__(self, config: AgentCubeConfig):
        self.config = config
        self.http = requests.Session()
        self.http.trust_env = config.trust_env
        self.http.headers.update({"Authorization": "Bearer " + config.auth_token,
                                  "Ifly-App-ID": config.app_id, "Ifly-User-ID": config.user_id,
                                  "sdk-version": "v3"})
        self.manager = config.workload_manager_url.rstrip("/") + "/v1/code-interpreter"
        base = config.router_url.rstrip("/") + "/v1/namespaces/" + config.namespace + "/code-interpreters/"
        self.picod = base + "picod/invocations/api"
        self.windows = base + config.template + "/invocations"

    def close(self):
        self.http.close()

    def _rejected(self, payload, action):
        code = payload.get("code") if isinstance(payload, dict) else None
        labels = {20002: "AGENTCUBE_SESSION_NOT_FOUND", 20007: "AGENTCUBE_SANDBOX_UNREACHABLE",
                  20008: "AGENTCUBE_SANDBOX_TIMEOUT"}
        message = labels.get(code) if type(code) is int else None
        return PlatformError(message or f"{action}_REJECTED: " + str(redact(payload, self.config.auth_token)),
                             uncertain=type(code) is int and 20000 <= code < 20100,
                             platform_code=str(code) if type(code) is int else None)

    @staticmethod
    def _control_json(response):
        content_type = response.headers.get("Content-Type", "")
        disposition = response.headers.get("Content-Disposition", "")
        return (isinstance(content_type, str) and "application/json" in content_type.lower()
                and not (isinstance(disposition, str) and "attachment" in disposition.lower()))

    def _check_file_envelope(self, response, action, remote, body=None):
        # Successful PicoD downloads identify attachments, including JSON
        # documents. Router errors instead use HTTP 200 with a JSON envelope.
        if not self._control_json(response):
            return
        try:
            if body is not None and len(body) > 65536:
                return
            payload = json.loads(body) if body is not None else response.json()
        except ValueError:
            return
        if (not isinstance(payload, dict) or set(payload) != {"code", "msg", "data"}
                or type(payload["code"]) is not int or payload["code"] == 0 or payload["data"] is not None):
            return
        if payload["code"] == 10005:
            raise FileNotFoundError(remote)
        raise self._rejected(payload, action)

    def _request(self, method: str, url: str, *, sid: str | None = None, timeout=60, **kwargs):
        headers = {"x-agentcube-session-id": sid} if sid else {}
        try:
            response = self.http.request(method, url, headers=headers, timeout=(10, timeout), **kwargs)
        except requests.RequestException as error:
            if isinstance(error, requests.Timeout):
                code = (
                    "AGENTCUBE_CREATE_REQUEST_TIMEOUT"
                    if method == "POST" and url == self.manager else "AGENTCUBE_REQUEST_TIMEOUT"
                )
            elif isinstance(error, requests.ConnectionError):
                code = "AGENTCUBE_CONNECTION_FAILED"
            else:
                code = "AGENTCUBE_REQUEST_FAILED"
            raise PlatformError(code, uncertain=method in {"POST", "DELETE"}) from error
        return response

    def _json(self, response, action: str) -> dict:
        if response.status_code != 200:
            raise PlatformError(f"{action}_HTTP_{response.status_code}: "
                                + str(redact(response.text[:500], self.config.auth_token)),
                                uncertain=response.status_code >= 500)
        try:
            payload = response.json()
        except ValueError as error:
            raise PlatformError(f"{action}_INVALID_JSON", uncertain=True) from error
        if not isinstance(payload, dict) or payload.get("code", 0) != 0:
            if (action == "CREATE_SESSION" and isinstance(payload, dict)
                    and type(payload.get("code")) is int and payload["code"] == 10005 and payload.get("data") is None
                    and payload.get("msg") == f"code interpreter not found: {self.config.namespace}/{self.config.template}"):
                raise PlatformError(TEMPLATE_NOT_FOUND, platform_code="10005")
            if action=="CREATE_SESSION" and "USER_QUOTA_NOT_ACTIVE" in str(payload):
                raise PlatformError("AgentCube 沙箱配额未生效（USER_QUOTA_NOT_ACTIVE）；请检查当前调用身份的有效配额规则。",platform_code="USER_QUOTA_NOT_ACTIVE")
            raise self._rejected(payload, action)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise PlatformError(f"{action}_DATA_INVALID", uncertain=True)
        return data

    def create_session(self, *, session_id: str | None = None) -> str:
        payload = {
            "name": self.config.template, "namespace": self.config.namespace,
            "activeTTL": self.config.active_ttl, "expireTTL": self.config.expire_ttl}
        if session_id is not None:
            payload["sessionId"] = identifier(session_id, "session_id")
        response = self._request("POST", self.manager, timeout=self.config.create_timeout_seconds, json=payload)
        data = self._json(response, "CREATE_SESSION")
        if not isinstance(data.get("sessionId"), str) or not data["sessionId"]:
            raise PlatformError("CREATE_SESSION_ID_MISSING", uncertain=True)
        return data["sessionId"]

    def delete_session(self, sid: str) -> dict:
        response = self._request("DELETE", self.manager + "/sessions/" + quote(sid, safe=""), timeout=30)
        if response.status_code not in {200, 202, 204, 404}:
            raise PlatformError(f"DELETE_SESSION_HTTP_{response.status_code}", uncertain=True)
        body = response.json() if response.content and response.status_code == 200 else None
        if isinstance(body, dict) and body.get("code", 0) != 0:
            # The company manager reports an already-absent, exact session as
            # HTTP 200/code 10001. Other errors and identities remain uncertain.
            if (body.get("code") == 10001 and body.get("data") is None
                    and body.get("msg") == "sessionId " + sid + " not found"):
                return {"http_status": response.status_code, "response": body,
                        "confirmed": True, "disposition": "already_absent"}
            raise PlatformError("DELETE_SESSION_REJECTED", uncertain=True)
        return {"http_status": response.status_code, "response": redact(body, self.config.auth_token),
                "confirmed": response.status_code != 202}

    def inspect_session(self, sid: str) -> dict:
        response = self._request("GET", self.config.workload_manager_url.rstrip("/")
                                 + "/v1/sandbox/sessions/" + quote(sid, safe=""), timeout=30)
        try:
            body = response.json()
        except ValueError as error:
            raise PlatformError("SESSION_ABSENCE_NOT_CONFIRMED") from error
        if response.status_code != 200 or not isinstance(body, dict):
            raise PlatformError("SESSION_ABSENCE_NOT_CONFIRMED")
        code, data = body.get("code"), body.get("data")
        if type(code) is int and code == 10001 and data is None and body.get("msg") == f"sessionId {sid} not found":
            return {"confirmed": True, "session_id": sid, "http_status": 200,
                    "platform_code": 10001, "disposition": "already_absent"}
        if type(code) is int and code == 0 and isinstance(data, dict) and data.get("sessionId") == sid:
            return {"confirmed": False, "session_id": sid, "http_status": 200, "disposition": "present"}
        raise PlatformError("SESSION_ABSENCE_NOT_CONFIRMED")

    def confirm_session_absent(self, sid: str) -> dict:
        result = self.inspect_session(sid)
        if not result["confirmed"]:
            raise PlatformError("SESSION_ABSENCE_NOT_CONFIRMED")
        return result

    def execute(self, sid: str, command: str, timeout=30) -> dict:
        response = self._request("POST", self.picod + "/execute", sid=sid, timeout=timeout + 5,
                                 json={"command": [command], "runtime": "bash", "mode": "oneshot",
                                       "env_id": None, "timeout": str(timeout)})
        return self._json(response, "EXECUTE")

    def checked(self, sid: str, command: str, timeout=30) -> str:
        result = self.execute(sid, command, timeout)
        if result.get("exit_code") != 0:
            raise PlatformError("REMOTE_COMMAND_FAILED: " + str(redact(
                (result.get("stderr") or result.get("stdout") or "")[-1000:], self.config.auth_token)))
        return result.get("stdout") or ""

    def upload(self, sid: str, remote: str, content: bytes, *, timeout=300):
        response = self._request("POST", self.picod + "/files", sid=sid, timeout=timeout,
                                 data={"path": remote, "mode": "0644"},
                                 files={"file": (remote.rsplit("/", 1)[-1], content)})
        self._json(response, "UPLOAD")

    def upload_private(self, sid: str, remote: str, content: bytes) -> None:
        response = self._request("POST", self.picod + "/files", sid=sid, timeout=30,
                                 data={"path": remote, "mode": "0600"},
                                 files={"file": (remote.rsplit("/", 1)[-1], content)})
        # Do not include a gateway error body in diagnostics for a credential upload.
        try:
            accepted = response.status_code == 200 and response.json().get("code", 0) == 0
        except (AttributeError, ValueError):
            accepted = False
        if not accepted:
            raise PlatformError("AGENTCUBE_PRIVATE_UPLOAD_FAILED",
                                uncertain=response.status_code >= 500)

    def download(self, sid: str, remote: str, *, timeout=60) -> bytes:
        response = self._request("GET", self.picod + "/files/" + quote(remote.lstrip("/"), safe="/"),
                                 sid=sid, timeout=timeout)
        if response.status_code == 404:
            raise FileNotFoundError(remote)
        if response.status_code != 200:
            raise PlatformError(f"DOWNLOAD_HTTP_{response.status_code}")
        self._check_file_envelope(response, "DOWNLOAD", remote, response.content)
        return response.content

    def download_to(self, sid: str, remote: str, destination: Path):
        response = self._request("GET", self.picod + "/files/" + quote(remote.lstrip("/"), safe="/"),
                                 sid=sid, timeout=300, stream=True)
        temporary = destination.with_name("." + destination.name + ".part-" + uuid.uuid4().hex)
        try:
            if response.status_code != 200:
                raise PlatformError(f"DOWNLOAD_HTTP_{response.status_code}")
            chunks = iter(response.iter_content(chunk_size=1024 * 1024))
            prefix = bytearray()
            if self._control_json(response):
                # Probe only a bounded prefix. Large JSON attachments still
                # stream, and error envelopes are never published as files.
                for chunk in chunks:
                    prefix.extend(chunk)
                    if len(prefix) > 65536:
                        break
                else:
                    self._check_file_envelope(response, "DOWNLOAD", remote, bytes(prefix))
            with temporary.open("xb") as output:
                output.write(prefix)
                for chunk in chunks:
                    output.write(chunk)
            temporary.replace(destination)
        finally:
            response.close()
            temporary.unlink(missing_ok=True)

    def windows_execute(self, sid: str, command: str | list[str], timeout=60) -> dict:
        response = self._request("POST", self.windows + "/execute", sid=sid, timeout=timeout,
                                 json={"command": command, "shell": isinstance(command, str)})
        result = self._json(response, "WINDOWS_EXECUTE")
        if result.get("returncode") != 0:
            raise WindowsCommandError(result, self.config.auth_token)
        return result

    def windows_download(self, sid: str, path: str, *, timeout=120) -> bytes:
        response = self._request("POST", self.windows + "/file", sid=sid, data={"file_path": path}, timeout=timeout)
        if response.status_code == 404:
            raise FileNotFoundError(path)
        if response.status_code != 200:
            raise PlatformError(f"WINDOWS_DOWNLOAD_HTTP_{response.status_code}")
        self._check_file_envelope(response, "WINDOWS_DOWNLOAD", path)
        return response.content

    def submit_job(self, sid: str, job_id: str, command: str) -> dict:
        identifier(job_id, "job_id")
        directory = "/tmp/wcb-e2e-jobs/" + job_id
        quoted = shlex.quote(directory)
        encoded = base64.b64encode(command.encode()).decode()
        inner = f"bash {quoted}/command.sh; rc=$?; printf '%s' $rc > {quoted}/exit.tmp; mv {quoted}/exit.tmp {quoted}/exit_code"
        wrapper = (f"mkdir -p {quoted} && printf '%s' {shlex.quote(encoded)} | base64 -d > {quoted}/command.sh && "
                   f"{{ nohup setsid bash -c {shlex.quote(inner)} > {quoted}/stdout 2> {quoted}/stderr < /dev/null & "
                   f"echo $! > {quoted}/pid; }}")
        self.checked(sid, wrapper)
        return {"job_id": job_id, "remote_directory": directory}

    def poll_job(self, sid: str, job: dict) -> dict | None:
        root = job["remote_directory"]
        try:
            raw = self.download(sid, root + "/exit_code")
        except FileNotFoundError:
            try:
                self.download(sid, root + "/pid")
            except FileNotFoundError as error:
                raise PlatformError("REMOTE_JOB_STATE_MISSING", uncertain=True) from error
            return None
        try:
            text = raw.decode("ascii").strip()
            if not re.fullmatch(r"[+-]?[0-9]{1,10}", text):
                raise ValueError("invalid exit code")
            code = int(text)
            if not -(2 ** 31) <= code < 2 ** 31:
                raise ValueError("invalid exit code")
        except (UnicodeError, ValueError) as error:
            raise PlatformError("REMOTE_JOB_EXIT_CODE_INVALID", uncertain=True) from error
        return {"exit_code": code, "stdout": self.download(sid, root + "/stdout").decode("utf-8", errors="replace"),
                "stderr": self.download(sid, root + "/stderr").decode("utf-8", errors="replace")}

    def await_job(self, sid: str, job: dict, *, control_timeout: float | None = None, heartbeat=None) -> dict:
        started = time.monotonic()
        interval = 1
        read_failures = 0
        while True:
            try:
                result = self.poll_job(sid, job)
                read_failures = 0
            except PlatformError as error:
                read_failures += 1
                if read_failures >= 5:
                    raise PlatformError("REMOTE_JOB_OBSERVATION_UNAVAILABLE: " + str(error), uncertain=True,
                                        platform_code=error.platform_code) from error
                result = None
            if result is not None:
                return result
            if heartbeat:
                heartbeat()
            if control_timeout is not None and time.monotonic() - started >= control_timeout:
                raise PlatformError("REMOTE_JOB_OBSERVATION_INCOMPLETE", uncertain=True)
            time.sleep(interval)
            interval = min(interval * 2, 16)
