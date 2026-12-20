"""Small custom widgets: the artwork, the left menu and the path input."""
from __future__ import annotations

from rich.style import Style
from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Input, Static

from pathutil import clean_path_text
from theme import DISABLED, INK, INK_RGB, MUTED, RED, RED_TIP_RGB

TIP_FRACTION = 0.12     # the top 12 percent of the symbol fades from red to black


def _tip_color(row: int, total: int) -> str:
    t = min(1.0, row / max(1.0, total * TIP_FRACTION))
    r, g, b = (round(a + (c - a) * t) for a, c in zip(RED_TIP_RGB, INK_RGB))
    return f"#{r:02x}{g:02x}{b:02x}"


def art_text(rows: tuple[str, ...], tip: bool) -> Text:
    width = max(len(r) for r in rows)
    text = Text(no_wrap=True, overflow="crop")
    for i, row in enumerate(rows):
        color = _tip_color(i, len(rows)) if tip else INK
        text.append(row.ljust(width), style=Style(color=color))
        if i < len(rows) - 1:
            text.append("\n")
    return text


class ArtView(Static):
    """Static artwork made of half-block characters."""

    def __init__(self, rows: tuple[str, ...], *, tip: bool = False, **kwargs) -> None:
        super().__init__(art_text(rows, tip), **kwargs)
        self.styles.width = max(len(r) for r in rows)
        self.styles.height = len(rows)


class Menu(Widget, can_focus=True):
    """The three choices on the left. Up and Down move, Enter opens, a click opens."""

    ITEMS = (("target", "Set Target"), ("generate", "Generate Decoy"), ("send", "Send Decoy"))
    BINDINGS = [
        Binding("up", "move(-1)", "Move", show=False),
        Binding("down", "move(1)", "Move", show=False),
        Binding("enter", "activate", "Open"),
    ]

    class Selected(Message):
        def __init__(self, key: str) -> None:
            super().__init__()
            self.key = key

    class Blocked(Message):
        def __init__(self, key: str) -> None:
            super().__init__()
            self.key = key

    cursor = reactive(0)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.current: str | None = None
        self.enabled: dict[str, bool] = {}
        self.suffix: dict[str, str] = {}

    def update_state(self, current: str | None, enabled: dict[str, bool], suffix: dict[str, str]) -> None:
        self.current, self.enabled, self.suffix = current, enabled, suffix
        self.refresh()

    def action_move(self, step: int) -> None:
        self.cursor = (self.cursor + step) % len(self.ITEMS)

    def action_activate(self) -> None:
        key = self.ITEMS[self.cursor][0]
        self.post_message(self.Selected(key) if self.enabled.get(key) else self.Blocked(key))

    def on_click(self, event: events.Click) -> None:
        if 0 <= event.y < len(self.ITEMS):
            self.cursor = event.y
            self.focus()
            self.action_activate()

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()

    def watch_cursor(self) -> None:
        self.refresh()

    def render(self) -> Text:
        width = max(self.size.width, 1)
        out = Text(no_wrap=True, overflow="crop")
        for i, (key, label) in enumerate(self.ITEMS):
            on = self.enabled.get(key, False)
            here = key == self.current
            mark = ">" if here else " "
            line = Text(f" {mark} {label}", style=Style(color=INK if on else DISABLED, bold=here))
            extra = self.suffix.get(key, "")
            if extra:
                line.append(f"   {extra}", style=Style(color=RED if on else DISABLED, bold=False))
            line.pad_right(max(0, width - line.cell_len))
            if self.has_focus and i == self.cursor:
                line.stylize(Style(color="#ffffff", bgcolor=RED, bold=True))
            out.append_text(line)
            if i < len(self.ITEMS) - 1:
                out.append("\n")
        return out


class PathInput(Input):
    """Text input for a path. A drag and drop arrives as a paste and is cleaned here."""

    class Dropped(Message):
        def __init__(self, source: "PathInput", path: str) -> None:
            super().__init__()
            self.source = source
            self.path = path

    def on_paste(self, event: events.Paste) -> None:
        event.prevent_default()
        event.stop()
        self.accept_text(event.text)

    def accept_text(self, text: str) -> None:
        cleaned = clean_path_text(text)
        if cleaned:
            self.fill(cleaned)
            self.post_message(self.Dropped(self, cleaned))

    def fill(self, text: str) -> None:
        self.value = text
        self.cursor_position = len(text)
