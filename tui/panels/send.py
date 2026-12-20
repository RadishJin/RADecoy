from __future__ import annotations

from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, ContentSwitcher, ProgressBar, Static

import hooks
from config import MANIFEST_NAME
from panels.base import Panel


class SendPanel(Panel):
    """Save every decoy and the manifest into the output folder."""

    def compose(self):
        with ContentSwitcher(initial="send-ready", id="send-views"):
            with Vertical(id="send-ready"):
                yield Static("Send Decoy", classes="panel-title")
                yield Static("", id="send-folder", classes="text")
                with VerticalScroll(id="send-list"):
                    yield Static("", id="send-batches")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Send", id="send-go", compact=True)
                    yield Button("Change Folder", id="send-folder-change", compact=True)
                yield Static("", classes="status")
            with Vertical(id="send-run"):
                yield Static("Saving files", classes="panel-title")
                yield Static("", id="send-count", classes="text")
                yield ProgressBar(show_eta=False, id="send-bar")
            with Vertical(id="send-done"):
                yield Static("Done", classes="panel-title")
                yield Static("", id="send-done-text", classes="text")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Exit", id="send-exit", compact=True)
            with Vertical(id="send-fail"):
                yield Static("Could not save", classes="panel-title -error")
                yield Static("", id="send-fail-text", classes="text")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Try Again", id="send-retry", compact=True)
                    yield Button("Back", id="send-back", compact=True)

    def _view(self, name: str) -> None:
        self.query_one("#send-views", ContentSwitcher).current = name

    def on_show(self) -> None:
        if self.app.job == "send":
            return
        s = self.session
        n = s.count
        self._view("send-ready")
        self.query_one("#send-folder", Static).update(
            f"Folder: {s.output_dir}\n"
            f"Files: {n} decoy file{'s' if n != 1 else ''} (.cif.gz) and {MANIFEST_NAME}")
        lines = []
        for letter, params, count in s.batches():
            lines.append(f"{letter}   {count} decoy{'s' if count != 1 else ''}   {params.describe()}")
        self.query_one("#send-batches", Static).update("\n".join(lines))
        self.set_status("")
        self.query_one("#send-go", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        bid = event.button.id
        if bid in ("send-go", "send-retry"):
            self._check_then_send()
        elif bid == "send-folder-change":
            self.app.open_folder_step(return_to="send")
        elif bid == "send-back":
            self.on_show()
        elif bid == "send-exit":
            s = self.session
            self.app.exit(message=f"Saved {s.count} decoys and {MANIFEST_NAME} to {s.output_dir}")

    def _check_then_send(self) -> None:
        s = self.session
        names = [r.filename for r in s.records] + [MANIFEST_NAME]
        clash = [n for n in names if (s.output_dir / n).exists()]
        if clash:
            self.app.confirm(
                f"{len(clash)} file{'s' if len(clash) != 1 else ''} with the same name "
                f"already exist in the folder.\nThey will be overwritten.\n\nContinue?",
                "Overwrite", "Cancel", on_yes=self._send, back="send")
        else:
            self._send()

    def _send(self) -> None:
        s = self.session
        records, folder = list(s.records), s.output_dir
        self.app.job = "send"
        self.app.refresh_menu()
        self.query_one("#send-count", Static).update(f"Saved 0 / {len(records)}")
        self.query_one("#send-bar", ProgressBar).update(total=len(records), progress=0)
        self._view("send-run")
        self.app.run_worker(lambda: self._work(records, folder), thread=True)

    def _work(self, records, folder) -> None:
        # Runs in a worker thread.
        try:
            for i, rec in enumerate(records, 1):
                hooks.save_decoy(rec.atoms, folder / rec.filename)
                self.app.call_from_thread(self._progress, i, len(records))
            hooks.write_manifest(records, folder / MANIFEST_NAME)
            outcome = ("ok", None)
        except NotImplementedError:
            outcome = ("fail", "The backend is not connected yet. See hooks.py.")
        except OSError:
            outcome = ("fail", "The files could not be written.\nCheck that the folder is still there and not full.")
        except Exception as exc:        # noqa: BLE001 - shown by name only
            outcome = ("fail", f"An unexpected error happened. ({type(exc).__name__})")
        self.app.call_from_thread(self._finished, outcome)

    def _progress(self, n: int, total: int) -> None:
        self.query_one("#send-count", Static).update(f"Saved {n} / {total}")
        self.query_one("#send-bar", ProgressBar).update(progress=n)

    def _finished(self, outcome) -> None:
        self.app.job = None
        kind, text = outcome
        s = self.session
        if kind == "ok":
            self.query_one("#send-done-text", Static).update(
                f"Saved {s.count} decoys and {MANIFEST_NAME}.\nFolder: {s.output_dir}\n\nPress Enter to exit.")
            self._view("send-done")
            self.query_one("#send-exit", Button).focus()
        else:
            self.query_one("#send-fail-text", Static).update(text)
            self._view("send-fail")
            self.query_one("#send-retry", Button).focus()
        self.app.refresh_menu()
