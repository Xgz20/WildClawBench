from itertools import count
from types import SimpleNamespace
import sys

import pytest

from src.e2e.doubao_runtime import READBACK


@pytest.mark.parametrize(('uia_timeout', 'truncated'), [(False, False), (True, False), (True, True)])
def test_segmented_prompt_is_copied_back_before_the_clipboard_is_restored(monkeypatch, uia_timeout, truncated):
    clipboard = SimpleNamespace(value="previous")
    composer = SimpleNamespace(text="")
    prompt = "first line\nsecond line"
    chunks = ["first line\n", "second line"]
    pasted = []

    def keys(value, *, pause):
        if value == "^v":
            composer.text += clipboard.value
            pasted.append(clipboard.value)
        if value == "^c":
            clipboard.value = composer.text[:-1] if truncated else composer.text

    class Automation:
        def _clipboard_write(self, target, value):
            target.value = value

        def _clipboard_read(self, target):
            return target.value

        def set_prompt(self, value):
            previous = self._clipboard_read(clipboard)
            for chunk in chunks:
                self._clipboard_write(clipboard, chunk)
                keys("^v", pause=0)
            self._clipboard_write(clipboard, previous)
            if uia_timeout:
                raise ValueError("DoubaoWork prompt paste was not verified")

        def send_task(self):
            raise AssertionError("copy-back must happen before any send")

        def _stage(self, message):
            pass

    monkeypatch.setitem(sys.modules, "win32clipboard", clipboard)
    monkeypatch.setitem(sys.modules, "pywinauto.keyboard", SimpleNamespace(send_keys=keys))
    scope = {"DoubaoWorkUiAutomation": Automation, "DoubaoWorkAutomationError": ValueError,
             "split_paste_chunks": lambda _: chunks,
             "time": SimpleNamespace(monotonic=count().__next__, sleep=lambda _: None)}
    exec(compile(READBACK, "guest_runtime", "exec"), scope)
    ui = Automation()
    if truncated:
        with pytest.raises(ValueError, match="DOUBAOWORK_PROMPT_READBACK_MISMATCH"):
            ui.set_prompt(prompt)
        assert ui._wcb_prompt_sha256 is None
        with pytest.raises(ValueError, match="DOUBAOWORK_PROMPT_READBACK_REQUIRED"):
            ui.send_task()
    else:
        ui.set_prompt(prompt)
        assert ui._wcb_prompt_sha256 == ui._wcb_prompt_observed_sha256
    assert pasted == chunks
    assert composer.text == prompt
    assert clipboard.value == "previous"
