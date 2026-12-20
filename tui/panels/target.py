from __future__ import annotations

from pathlib import Path

from textual.containers import Horizontal
from textual.widgets import Button, Input, Static

import hooks
from pathutil import alias_from_file, check_alias, check_cif_gz
from panels.base import Panel
from widgets import PathInput


class TargetPanel(Panel):
    """Pick the answer file (.cif.gz) and give it a short name."""

    def compose(self):
        yield Static("Set Target", classes="panel-title")
        yield Static("Drag a .cif.gz file into this window, or type its path.", classes="text")
        with Horizontal(classes="row"):
            yield PathInput(placeholder="Path to the .cif.gz file", id="target-input", compact=True)
            yield Button("Browse", id="target-browse", compact=True)
        yield Static("", classes="spacer")
        with Horizontal(classes="row"):
            yield Static("Name", classes="label")
            yield Input(placeholder="Example: 1CRN", id="alias-input", max_length=40, compact=True)
        yield Static("Used in file names, for example 1CRN_D_A1.cif.gz", classes="hint")
        yield Static("", classes="spacer")
        with Horizontal(classes="row buttons"):
            yield Button("Set Target", id="target-ok", compact=True)
        yield Static("", classes="status")

    def on_show(self) -> None:
        self._busy(False)
        self.set_status("")
        self.query_one("#target-input", PathInput).focus()

    # ---- input handling -----------------------------------------------------------
    def accept_drop(self, text: str) -> bool:
        self.query_one("#target-input", PathInput).accept_text(text)
        return True

    def on_path_input_dropped(self, event: PathInput.Dropped) -> None:
        event.stop()
        self._file_ready()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if event.input.id == "target-input" and not self.query_one("#alias-input", Input).value.strip():
            self._file_ready()
        else:
            self._start()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "target-browse":
            self.app.open_browser("file", self.query_one("#target-input", PathInput).value,
                                  self._picked, back="target")
        else:
            self._start()

    def _picked(self, path: Path) -> None:
        self.query_one("#target-input", PathInput).fill(str(path))
        self._file_ready()

    def _file_ready(self) -> None:
        """A file was dropped or picked: check it, suggest a name, move to the name box."""
        path, error = check_cif_gz(self.query_one("#target-input", PathInput).value)
        if error:
            self.set_status(error, error=True)
            return
        alias = self.query_one("#alias-input", Input)
        if not alias.value.strip():
            alias.value = alias_from_file(path)
        self.set_status("File found. Check the name, then press Set Target.")
        alias.focus()

    # ---- loading ------------------------------------------------------------------
    def _start(self) -> None:
        path, error = check_cif_gz(self.query_one("#target-input", PathInput).value)
        if error:
            self.set_status(error, error=True)
            return
        alias_text = self.query_one("#alias-input", Input).value.strip()
        error = check_alias(alias_text)
        if error:
            self.set_status(error, error=True)
            return
        n = self.session.count
        if n:
            self.app.confirm(
                f"A new target starts everything again.\n"
                f"The {n} decoy{'s' if n != 1 else ''} made so far will be deleted.\n\nContinue?",
                "Continue", "Cancel", on_yes=lambda: self._load(path, alias_text), back="target")
        else:
            self._load(path, alias_text)

    def _busy(self, on: bool) -> None:
        for wid in ("#target-ok", "#target-browse"):
            self.query_one(wid, Button).disabled = on
        self.app.job = "load" if on else None
        self.app.refresh_menu()

    def _load(self, path: Path, alias: str) -> None:
        self._busy(True)
        self.set_status("Loading the target...")
        self.app.run_worker(lambda: self._work(path, alias), thread=True)

    def _work(self, path: Path, alias: str) -> None:
        # Runs in a worker thread.
        try:
            handle = hooks.load_target(path)
            result = ("ok", handle)
        except hooks.TargetBrokenError:
            result = ("broken", None)
        except NotImplementedError:
            result = ("unconnected", None)
        except Exception as exc:        # noqa: BLE001 - shown to the user by name only
            result = ("error", type(exc).__name__)
        self.app.call_from_thread(self._loaded, path, alias, result)

    def _loaded(self, path: Path, alias: str, result) -> None:
        kind, value = result
        self._busy(False)
        if kind == "ok":
            self.session.reset_target()
            self.session.target_path, self.session.alias, self.session.handle = path, alias, value
            self.app.after_target_set()
        elif kind == "broken":
            self.set_status("This file is broken or has missing data. Choose another file.", error=True)
        elif kind == "unconnected":
            self.set_status("The backend is not connected yet. See hooks.py.", error=True)
        else:
            self.set_status(f"Could not read this file. ({value})", error=True)
