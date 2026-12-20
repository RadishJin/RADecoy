from __future__ import annotations

from typing import Callable

from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Button, Static

from panels.base import Panel


class ConfirmPanel(Panel):
    """A yes or no question shown inside the interaction area."""

    BINDINGS = [
        Binding("y", "yes", "Yes"),
        Binding("n", "no", "No"),
        Binding("escape", "no", "Back", show=False),
    ]

    def compose(self):
        yield Static("", id="confirm-text", classes="text")
        with Horizontal(classes="row buttons"):
            yield Button("Yes", id="confirm-yes", compact=True)
            yield Button("No", id="confirm-no", compact=True)

    def ask(self, message: str, yes: str, no: str, on_yes: Callable[[], None],
            back: str, on_no: Callable[[], None] | None = None) -> None:
        self._on_yes, self._on_no, self._back = on_yes, on_no, back
        self.query_one("#confirm-text", Static).update(message)
        self.query_one("#confirm-yes", Button).label = yes
        self.query_one("#confirm-no", Button).label = no

    def on_show(self) -> None:
        self.query_one("#confirm-no", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.action_yes() if event.button.id == "confirm-yes" else self.action_no()

    def action_yes(self) -> None:
        self.app.show(self._back)
        self._on_yes()

    def action_no(self) -> None:
        self.app.show(self._back)
        if self._on_no:
            self._on_no()
