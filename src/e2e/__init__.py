"""Sandbox E2E execution and portable execution evidence."""

DEFAULT_EXECUTION_CONCURRENCY = 3
DEFAULT_AGENTCUBE_NAMESPACE = "agentcube-windows"
DEFAULT_AGENTCUBE_TEMPLATE = "winarena-pc-20261211-d"
DEFAULT_ASTUDIO_EXECUTION_TEMPLATE = "winarena-pc-20261213-astudio-exec-a"
LEGACY_DEFAULT_AGENTCUBE_TEMPLATE = "winarena-pc-20261203-a"
DEFAULT_CHATGPT_DESKTOP_TEMPLATE = "winarena-pc-20261122-193046-chatgpt-pro-37fa332a-v5"


def default_execution_template(harness: str) -> str:
    if harness == "astronstudio":
        return DEFAULT_ASTUDIO_EXECUTION_TEMPLATE
    if harness == "chatgpt-desktop":
        return DEFAULT_CHATGPT_DESKTOP_TEMPLATE
    return DEFAULT_AGENTCUBE_TEMPLATE
