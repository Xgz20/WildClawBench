"""Discover only known evidence paths belonging to one execution or judge attempt."""
from pathlib import Path

WINDOW_STAGES = ("failure", "final", "configured", "startup")
PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def _available(root: Path, path: Path) -> bool:
    try:
        return (path.is_file() and not path.is_symlink() and path.stat().st_size > 0
                and path.resolve().is_relative_to(root.resolve()))
    except (OSError, RuntimeError):
        return False


def screenshots(root: Path) -> dict[str, Path]:
    """Most relevant frame first. Never look in workspace, sibling attempts or backups."""
    images = {}
    for stage in WINDOW_STAGES:
        for directory in ("failure-quiesced-collect", "collect"):
            path = root / directory / "evidence/screenshots" / (stage + ".png")
            if _available(root, path):
                images["screenshot_" + stage] = path
                break
    for stage in ("failure", "startup"):
        path = root / "evidence" / (stage + "-screen.png")
        if _available(root, path):
            images["desktop_" + stage] = path
    return images
