from __future__ import annotations

import math
import threading

from textual.containers import Horizontal, Vertical
from textual.widgets import Button, ContentSwitcher, Input, ProgressBar, RadioButton, RadioSet, Static

import hooks
from config import DEFAULT_QUANTITY
from panels.base import Panel
from state import DEFAULT_PARAMS, DecoyRecord, Params

METHOD_TEXT = {
    "GT": "GT bends every backbone angle a little.",
    "LT": "LT bends one hinge site by a larger angle.",
}


class GeneratePanel(Panel):
    """Choose method, quantity and values. Then watch the progress."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._bound_handle = None       # the target these inputs were filled for
        self._cancel = threading.Event()
        self.running = False

    # ---- layout -------------------------------------------------------------------
    def compose(self):
        with ContentSwitcher(initial="gen-setup", id="gen-views"):
            with Vertical(id="gen-setup"):
                yield Static("", id="gen-title", classes="panel-title")
                with Horizontal(classes="row"):
                    yield Static("Method", classes="label")
                    with RadioSet(id="method", compact=True):
                        yield RadioButton("Global Torsion (GT)", value=True, id="method-gt")
                        yield RadioButton("Local Torsion (LT)", id="method-lt")
                yield Static("", id="method-desc", classes="hint indent")
                with Horizontal(classes="row"):
                    yield Static("Quantity", classes="label")
                    yield Input(str(DEFAULT_QUANTITY), type="integer", id="qty", max_length=9, compact=True)
                yield Static("", classes="spacer")
                with Horizontal(classes="row param", id="row-gt"):
                    yield Static("GT sigma (deg)", classes="label")
                    yield Input(type="number", id="gt-sigma", compact=True)
                    yield Button("Reset", id="reset-gt", compact=True)
                yield Static("Random change of each backbone angle. Larger is bigger.",
                             classes="hint indent", id="desc-gt")
                with Horizontal(classes="row param", id="row-lt"):
                    yield Static("LT range (deg)", classes="label")
                    yield Input(type="number", id="lt-min", compact=True)
                    yield Static("to", classes="between")
                    yield Input(type="number", id="lt-max", compact=True)
                    yield Button("Reset", id="reset-lt", compact=True)
                yield Static("Total bend at one hinge, picked between min and max.",
                             classes="hint indent", id="desc-lt")
                with Horizontal(classes="row param", id="row-cutoff"):
                    yield Static("Clash cutoff (A)", classes="label")
                    yield Input(type="number", id="cutoff", compact=True)
                    yield Button("Reset", id="reset-cutoff", compact=True)
                yield Static("Atoms closer than this are a clash and are rejected.",
                             classes="hint indent")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Start", id="gen-start", compact=True)
                    yield Button("Reset All", id="reset-all", compact=True)
                yield Static("", classes="status")
            with Vertical(id="gen-run"):
                yield Static("Generating decoys", classes="panel-title")
                yield Static("", id="run-info", classes="text")
                yield Static("", id="run-count", classes="text")
                yield ProgressBar(show_eta=False, id="run-bar")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Cancel", id="gen-cancel", compact=True)
                yield Static("", id="run-note", classes="hint")
            with Vertical(id="gen-fail"):
                yield Static("Generation failed", classes="panel-title -error")
                yield Static("", id="fail-text", classes="text")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Change Target", id="fail-target", compact=True)
                    yield Button("Edit Parameters", id="fail-edit", compact=True)
            with Vertical(id="gen-done"):
                yield Static("Done", classes="panel-title")
                yield Static("", id="done-text", classes="text")
                yield Static("", classes="spacer")
                with Horizontal(classes="row buttons"):
                    yield Button("Generate More", id="done-more", compact=True)
                    yield Button("Go to Send Decoy", id="done-send", compact=True)

    # ---- showing ------------------------------------------------------------------
    def on_show(self) -> None:
        if self.running:
            return
        if self._bound_handle is not self.session.handle:
            self._bound_handle = self.session.handle
            self.query_one("#qty", Input).value = str(DEFAULT_QUANTITY)
            self._fill(DEFAULT_PARAMS)
        self._view("gen-setup")
        self.query_one("#gen-title", Static).update(f"Generate Decoy   Target: {self.session.alias}")
        self._sync_method()
        self.set_status("")
        self.query_one("#qty", Input).focus()

    def _view(self, name: str) -> None:
        self.query_one("#gen-views", ContentSwitcher).current = name

    def _fill(self, p: Params) -> None:
        self.query_one("#method", RadioSet).query_one(
            "#method-gt" if p.method == "GT" else "#method-lt", RadioButton).value = True
        self.query_one("#gt-sigma", Input).value = f"{p.gt_sigma_deg:g}"
        self.query_one("#lt-min", Input).value = f"{p.lt_min_deg:g}"
        self.query_one("#lt-max", Input).value = f"{p.lt_max_deg:g}"
        self.query_one("#cutoff", Input).value = f"{p.cutoff:g}"
        self._sync_method()

    def _method(self) -> str:
        return "GT" if self.query_one("#method-gt", RadioButton).value else "LT"

    def _sync_method(self) -> None:
        m = self._method()
        self.query_one("#method-desc", Static).update(METHOD_TEXT[m])
        for row, desc, used in (("#row-gt", "#desc-gt", m == "GT"), ("#row-lt", "#desc-lt", m == "LT")):
            self.query_one(row).set_class(not used, "-unused")
            self.query_one(desc).set_class(not used, "-unused")
            for inp in self.query_one(row).query(Input):
                inp.disabled = not used
            self.query_one(row).query_one(Button).disabled = not used

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        event.stop()
        self._sync_method()

    # ---- reading values -----------------------------------------------------------
    def _read(self) -> tuple[Params | None, int | None, str | None]:
        def num(wid: str, name: str) -> float:
            try:
                value = float(self.query_one(wid, Input).value)
            except ValueError:
                raise ValueError(f"{name} must be a number.") from None
            if not math.isfinite(value):
                raise ValueError(f"{name} must be a normal number.")
            return value
        try:
            qty_text = self.query_one("#qty", Input).value.strip()
            if not qty_text.isdigit() or int(qty_text) < 1:
                raise ValueError("Quantity must be a whole number, 1 or more.")
            method = self._method()
            sigma, lo, hi = DEFAULT_PARAMS.gt_sigma_deg, DEFAULT_PARAMS.lt_min_deg, DEFAULT_PARAMS.lt_max_deg
            if method == "GT":
                sigma = num("#gt-sigma", "GT sigma")
                if sigma <= 0:
                    raise ValueError("GT sigma must be more than 0.")
            else:
                lo, hi = num("#lt-min", "LT min"), num("#lt-max", "LT max")
                if lo <= 0 or hi <= 0:
                    raise ValueError("LT range values must be more than 0.")
                if lo > hi:
                    raise ValueError("LT min must not be larger than LT max.")
            cutoff = num("#cutoff", "Clash cutoff")
            if cutoff <= 0:
                raise ValueError("Clash cutoff must be more than 0.")
        except ValueError as exc:
            return None, None, str(exc)
        return Params(method, sigma, lo, hi, cutoff), int(qty_text), None

    # ---- buttons ------------------------------------------------------------------
    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        bid = event.button.id
        if bid == "reset-gt":
            self.query_one("#gt-sigma", Input).value = f"{DEFAULT_PARAMS.gt_sigma_deg:g}"
        elif bid == "reset-lt":
            self.query_one("#lt-min", Input).value = f"{DEFAULT_PARAMS.lt_min_deg:g}"
            self.query_one("#lt-max", Input).value = f"{DEFAULT_PARAMS.lt_max_deg:g}"
        elif bid == "reset-cutoff":
            self.query_one("#cutoff", Input).value = f"{DEFAULT_PARAMS.cutoff:g}"
        elif bid == "reset-all":
            self._fill(DEFAULT_PARAMS)
            self.set_status("All values are back to their defaults.")
        elif bid == "gen-start":
            self._start()
        elif bid == "gen-cancel":
            self._cancel.set()
            event.button.disabled = True
            self.query_one("#run-note", Static).update("Canceling... the decoys of this run will be deleted.")
        elif bid == "fail-target":
            self.app.show("target")
        elif bid in ("fail-edit", "done-more"):
            self.on_show()
        elif bid == "done-send":
            self.app.show("send")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self._start()

    # ---- running ------------------------------------------------------------------
    def _start(self) -> None:
        params, qty, error = self._read()
        if error:
            self.set_status(error, error=True)
            return
        letter, first = self.session.peek_letter(params)
        self.session.params = params
        self.running = True
        self._cancel = threading.Event()
        self.app.job = "generate"
        self.app.cancel_event = self._cancel
        self.app.refresh_menu()
        last = f"{letter}{first + qty - 1}"
        self.query_one("#run-info", Static).update(f"{params.describe()}\nNames: {letter}{first} to {last}")
        self.query_one("#run-count", Static).update(f"Made 0 / {qty}")
        self.query_one("#run-bar", ProgressBar).update(total=qty, progress=0)
        self.query_one("#run-note", Static).update("")
        self.query_one("#gen-cancel", Button).disabled = False
        self._view("gen-run")
        self.query_one("#gen-cancel", Button).focus()
        alias, handle, cancel = self.session.alias, self.session.handle, self._cancel
        self.app.run_worker(lambda: self._work(handle, alias, params, qty, letter, first, cancel), thread=True)

    def _work(self, handle, alias, params, qty, letter, first, cancel) -> None:
        made: list[DecoyRecord] = []
        rejected = 0
        outcome = None
        while len(made) < qty:
            if cancel.is_set():
                outcome = ("cancelled", None)
                break
            try:
                atoms = hooks.generate_one(handle, params)
                metrics = hooks.compute_metrics(handle)
            except (hooks.DecoyRejectedError, hooks.MethodNotApplicableError):
                rejected += 1       # no limit: try again until it works or the user cancels
                self.app.call_from_thread(self._progress, len(made), qty, rejected)
                continue
            except NotImplementedError:
                outcome = ("failed", "unconnected")
                break
            except Exception as exc:    # noqa: BLE001 - shown by name only
                outcome = ("failed", f"error:{type(exc).__name__}")
                break
            number = first + len(made)
            made.append(DecoyRecord(letter, number, f"{alias}_D_{letter}{number}", params, atoms, metrics))
            self.app.call_from_thread(self._progress, len(made), qty, rejected)
        if outcome is None:
            outcome = ("done", made)
        self.app.call_from_thread(self._finished, outcome, params)

    def _progress(self, n: int, qty: int, rejected: int = 0) -> None:
        extra = f"   Rejected and retried: {rejected}" if rejected else ""
        self.query_one("#run-count", Static).update(f"Made {n} / {qty}{extra}")
        self.query_one("#run-bar", ProgressBar).update(progress=n)

    def _finished(self, outcome, params: Params) -> None:
        self.running = False
        self.app.job = None
        self.app.cancel_event = None
        kind, value = outcome
        if kind == "done":
            self.session.commit_run(params, value)
            self.query_one("#done-text", Static).update(
                f"{len(value)} decoys made: {value[0].label} to {value[-1].label}.\n"
                f"Decoys ready to send: {self.session.count}")
            self._view("gen-done")
            self.query_one("#done-send", Button).focus()
        elif kind == "cancelled":
            self.on_show()
            self.set_status("Canceled. The decoys of that run were deleted.")
        else:
            self.query_one("#fail-text", Static).update(self._fail_text(value))
            self._view("gen-fail")
            self.query_one("#fail-edit", Button).focus()
        self.app.refresh_menu()

    @staticmethod
    def _fail_text(kind: str) -> str:
        if kind == "unconnected":
            return "The backend is not connected yet. See hooks.py."
        advice = "\n\nChange the target, or edit the parameters and try again.\nThe decoys of this run were deleted."
        return f"An unexpected error happened. ({kind.split(':', 1)[-1]})" + advice
