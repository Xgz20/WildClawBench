"""Portable workspace names; never resolve or rewrite candidate file contents."""
from __future__ import annotations

import re

PROFILE = "wildclawbench.workspace-paths/v1"
PROMPT_PROFILE = "wildclawbench.environment-context/v2"
LOGICAL_ROOT = "/tmp_workspace"
WINDOWS_ROOT = r"C:\ProgramData\WGUI\workspace\project"
WINDOWS_ALIAS = r"C:\tmp_workspace"


def declares_workspace_root(prompt: str) -> bool:
    """Accept the current workspace in new tasks and the historical logical root."""
    return bool(re.search(r"/tmp_workspace\b|当前工作区|(?i:\bcurrent workspace\b)", prompt))


def relative_prompt_paths(prompt: str, *, outputs: bool = False) -> list[str]:
    """Find conventional workspace paths in prose. Never rewrite the prompt.

    Use inline code for names with spaces. Ignore fenced examples, URL suffixes
    and components of absolute paths. Callers still validate paths before I/O.
    """
    roots = r"(?:results|outputs?)" if outputs else r"(?:inputs?|fixtures?|attachments?)"
    prefix = rf"(?:\./)?{roots}/"
    pattern = (
        rf'`({prefix}[^`\n]*)`|"({prefix}[^"\n]*)"'
        rf'|(?<![A-Za-z0-9_./:\\-])({prefix}[^\s`"<>，。；：、！？）]+)'
    )
    paths = []
    for match in re.finditer(pattern, re.sub(r"```.*?```", "", prompt, flags=re.S)):
        inline, quoted, bare = match.groups()
        path = inline or quoted or bare.rstrip(".,;:!?)]}")
        if bare:
            # Avoid swallowing prose in e.g. "读取 input/a.csv并汇总".
            path = re.sub(r"(\.[A-Za-z][A-Za-z0-9]*)[\u4e00-\u9fff][^./]*$", r"\1", path)
        path = path.removeprefix("./")
        paths.append(path)
    return paths


def rewrite_root(text: str, target: str, *, source: str = LOGICAL_ROOT):
    """Match a complete logical root, including adjacent Chinese prose.

    ASCII identifier boundaries preserve _backup, -backup and _eval. The left
    boundary also excludes nested paths and URL paths. Callable replacement
    preserves literal Windows backslashes (including \\t and \\1).
    """
    pattern = re.compile(r"(?<![A-Za-z0-9_./:\\-])" + re.escape(source) + r"(?![A-Za-z0-9_-])")
    result, count = pattern.subn(lambda _: target, text)
    return result, ({source: target} if count else {})


def strip_workspace_root(value: str, *, roots=()):
    """Strip only known absolute workspace roots; preserve the relative suffix.

    This is a lexical field parser, not permission to access a file. Callers
    retain their existing traversal, prefix, symlink and ordinary-file checks.
    Unknown drives/UNC paths and lookalike root names remain absolute.
    """
    text = value.replace("\\", "/")
    for root in (LOGICAL_ROOT, WINDOWS_ALIAS, WINDOWS_ROOT, *roots):
        root = str(root).replace("\\", "/").rstrip("/")
        windows = bool(re.match(r"^[A-Za-z]:/", root))
        compared, expected = (text.casefold(), root.casefold()) if windows else (text, root)
        if compared == expected:
            return "."
        if compared.startswith(expected + "/"):
            return text[len(root) + 1:]
    return text


def relative_workspace_path(value, *, roots=()):
    """Return a portable member name, rejecting ambiguous/escaping paths."""
    if not isinstance(value, str) or not value or "\0" in value:
        return None
    text = strip_workspace_root(value, roots=roots)
    if text.startswith("/") or ":" in text or ".." in text.split("/"):
        return None
    parts = [part for part in text.split("/") if part not in {"", "."}]
    return "/".join(parts) if parts else None


def environment_note(platform: str, *, workspace: str | None = None):
    """Execution-only context; task semantics and public assets stay unchanged."""
    if platform == "windows":
        # The harness selects its shell independently of the Windows host.
        environment = '操作系统：Windows。'
        root = workspace or WINDOWS_ROOT
    elif platform == "linux":
        environment = '操作系统：Linux；默认终端：容器配置的默认终端。'
        root = workspace or LOGICAL_ROOT
    else:
        raise ValueError("UNSUPPORTED_WORKSPACE_PLATFORM: " + platform)
    return (f"[执行环境]\n{environment}本题工作区：{root}。\n"
            "题目中的工作区根目录 /tmp_workspace 映射至上述目录。此映射仅用于文件定位，不改动要求原样保留的路径字符串。\n"
            "业务要求、交付物名称、输出结构、明确指定的命令/解释器及操作限制均按原题执行。\n\n")


def render_execution_prompt(prompt: str, platform: str, *, workspace: str | None = None):
    """Prepend symmetric environment facts and preserve task bytes verbatim.

    In particular, paths in code, quotes, security payloads and expected JSON
    are not rewritten. Filesystem aliases are established by the executor.
    """
    import hashlib
    if not isinstance(prompt, str):
        raise ValueError('EXECUTION_PROMPT_TEXT_REQUIRED')
    note = environment_note(platform, workspace=workspace)
    rendered = note + prompt
    sha = lambda value: hashlib.sha256(value.encode('utf-8')).hexdigest()
    return rendered, {'profile': PROMPT_PROFILE, 'platform': platform,
                      'workspace': workspace or (WINDOWS_ROOT if platform == 'windows' else LOGICAL_ROOT),
                      'logical_root': LOGICAL_ROOT, 'body_rewritten': False,
                      'base_prompt_sha256': sha(prompt), 'context_sha256': sha(note),
                      'effective_prompt_sha256': sha(rendered), 'body_char_offset': len(note)}
