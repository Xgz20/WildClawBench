"""Freeze AStudio input and verify its native representation after submission."""
import hashlib
import json
import re

from .common import E2EError


ASTUDIO_CARD_PROFILE = "astudio-environment-card-title/v1"


def _text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def astudio_environment_card(prompt, metadata):
    """AStudio exposes the first line as the title of a pasted-text card.

    Legacy controllers required a longer title. Put a content-bound identifier first so a collapsed card can
    be read back and cannot be confused with another task's generic heading.
    Keep the task body, environment instructions and plugin references intact.
    """
    heading, newline, body = prompt.partition("\n")
    if heading.rstrip("\r") != "[执行环境]" or not newline:
        return prompt, metadata
    source_sha = _text_sha256(prompt)
    effective = f"[{source_sha[:32]} 执行环境]\n" + body
    return effective, {**metadata, "changed": True,
        "effective_prompt_sha256": _text_sha256(effective),
        "prompt_transport": {"profile": ASTUDIO_CARD_PROFILE, "source_prompt_sha256": source_sha}}


# Only standalone owner/repository names can be expanded. Paths, surrounding
# text, existing protocols, query strings and host names must stay intact.
_BARE_REPOSITORY = re.compile(
    r"""(?:^|(?<=[\s：，。；、（“‘【《"'`(<\[]))github\.com/"""
    r"(?=[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]*[A-Za-z0-9_]\.?"
    r"""(?:$|[\s，。；、：）”’】》,;"'`)\]>]))"""
)
_OPEN, _CLOSE = "<pasted_text>", "</pasted_text>"


class PromptVerificationError(E2EError):
    """Carry a redacted, replayable receipt, never the submitted content."""

    def __init__(self, evidence, status, reason):
        super().__init__("NATIVE_PROMPT_UNVERIFIED" if status == "unverified" else "NATIVE_PROMPT_MISMATCH")
        self.verification = {**evidence, "status": status, "reason": reason}


def _normalize(text: str) -> str:
    return text.replace("\r\n", "\n").strip("\n")


def _one_text(pairs):
    if len(pairs) != 1 or pairs[0][0] != "text" or not isinstance(pairs[0][1], str):
        raise ValueError("unexpected pasted content")
    return dict(pairs)


def verify_astudio_prompt(actual, expected: str) -> dict:
    """Compare the event_msg user_message with the exact frozen effective prompt."""
    evidence = {
        "profile": "astudio-effective-prompt/v1", "kind": "plain-text",
        "effective_prompt_sha256": _text_sha256(expected),
        "native_message_sha256": None, "decoded_text_sha256": None,
    }
    if not isinstance(actual, str) or not actual.strip() or not expected.strip():
        raise PromptVerificationError(evidence, "unverified", "missing_text")
    try:
        evidence["native_message_sha256"] = _text_sha256(actual)
        decoded = actual
        value, target = _normalize(actual), _normalize(expected)
        if value != target and value.startswith(_OPEN) and value.endswith(_CLOSE):
            evidence["kind"] = "astudio-single-pasted-text-json"
            try:
                blocks = json.loads(value[len(_OPEN):-len(_CLOSE)], object_pairs_hook=_one_text)
            except (ValueError, RecursionError):
                raise PromptVerificationError(evidence, "mismatch", "invalid_pasted_text") from None
            if not isinstance(blocks, list) or len(blocks) != 1 or not isinstance(blocks[0], dict):
                raise PromptVerificationError(evidence, "mismatch", "invalid_pasted_text")
            decoded = blocks[0]["text"]
        evidence["decoded_text_sha256"] = _text_sha256(decoded)
    except UnicodeEncodeError:
        raise PromptVerificationError(evidence, "unverified", "invalid_text_encoding") from None

    normalized = _normalize(decoded)
    transforms = []
    if decoded != actual:
        transforms.append("pasted_text")
    if decoded != expected and (decoded != normalized or expected != target):
        transforms.append("line_endings")
    if not normalized.strip() or ("\ufffc" in normalized and normalized != target):
        raise PromptVerificationError(evidence, "unverified", "unresolved_content")
    if normalized != target:
        if normalized != _BARE_REPOSITORY.sub("https://github.com/", target):
            raise PromptVerificationError(evidence, "mismatch", "content_changed")
        transforms.append("github_https")
    return {**evidence, "status": "equivalent" if transforms else "exact", "transforms": transforms}
