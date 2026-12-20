from __future__ import annotations

from textual.containers import Horizontal
from textual.widgets import Button, Static

from pathutil import check_folder
from panels.base import Panel
from widgets import PathInput


class FolderPanel(Panel):
    """First step: where the decoy files will be saved."""

    return_to: str | None = None    # panel to open after the folder is accepted

    def compose(self):
        yield Static("Output Folder", classes="panel-title")
        yield Static("Choose the folder where the decoys will be saved.\n"
                     "The folder must already exist.", classes="text")
        with Horizontal(classes="row"):
            yield PathInput(placeholder="Type a folder path", id="folder-input", compact=True)
            yield Button("Browse", id="folder-browse", compact=True)
        with Horizontal(classes="row buttons"):
            yield Button("Confirm", id="folder-ok", compact=True)
        yield Static("", classes="status")

    def on_show(self) -> None:
        box = self.query_one("#folder-input", PathInput)
        if self.session.output_dir is not None and not box.value:
            box.fill(str(self.session.output_dir))
        self.set_status("")
        box.focus()

    def accept_drop(self, text: str) -> bool:
        self.query_one("#folder-input", PathInput).accept_text(text)
        return True

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "folder-browse":
            self.app.open_browser("folder", self.query_one("#folder-input", PathInput).value,
                                  self._picked, back="folder")
        else:
            self._confirm()

    def on_input_submitted(self, event) -> None:
        event.stop()
        self._confirm()

    def on_path_input_dropped(self, event: PathInput.Dropped) -> None:
        event.stop()
        self._confirm()

    def _picked(self, path) -> None:
        self.query_one("#folder-input", PathInput).fill(str(path))
        self._confirm()

    def _confirm(self) -> None:
        path, error = check_folder(self.query_one("#folder-input", PathInput).value)
        if error:
            self.set_status(error, error=True)
            return
        self.session.output_dir = path
        self.app.after_folder_set(self.return_to)

