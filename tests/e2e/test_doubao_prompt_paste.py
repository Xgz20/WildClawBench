from types import SimpleNamespace
import sys

from src.e2e.doubao_runtime import READBACK


def test_segmented_prompt_is_copied_back_before_the_clipboard_is_restored(monkeypatch):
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
            clipboard.value = composer.text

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

        def send_task(self):
            raise AssertionError("copy-back must happen before any send")

        def _stage(self, message):
            pass

    monkeypatch.setitem(sys.modules, "win32clipboard", clipboard)
    monkeypatch.setitem(sys.modules, "pywinauto.keyboard", SimpleNamespace(send_keys=keys))
    scope = {"DoubaoWorkUiAutomation": Automation, "split_paste_chunks": lambda _: chunks,
             "time": SimpleNamespace(monotonic=lambda: 0, sleep=lambda _: None)}
    exec(compile(READBACK, "guest_runtime", "exec"), scope)
    ui = Automation()
    ui.set_prompt(prompt)
    assert pasted == chunks
    assert composer.text == prompt
    assert ui._wcb_prompt_sha256 == ui._wcb_prompt_observed_sha256
    assert clipboard.value == "previous"
