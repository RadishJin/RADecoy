from __future__ import annotations

from textual.containers import Vertical
from textual.widgets import Static


class Panel(Vertical):
    """One screen inside the interaction area."""

    def on_show(self) -> None:
        """Called every time this panel is brought to the front."""

    def accept_drop(self, text: str) -> bool:
        """A paste that no input caught. Return True if this panel used it."""
        return False

    def set_status(self, text: str = "", error: bool = False) -> None:
        status = self.query(".status").first(Static)
        status.set_class(error, "-error")
        status.update(text)

    @property
    def session(self):
        return self.app.session
