from __future__ import annotations

import threading
from pathlib import Path
from collections.abc import Callable

from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import ContentSwitcher, Footer, Static

import art
from config import STAGE_HEIGHT, STAGE_WIDTH
from panels import (BrowserPanel, ConfirmPanel, FolderPanel, GeneratePanel, Panel, SendPanel,
                    TargetPanel)
from state import Session
from theme import RADECOY_THEME
from widgets import ArtView, Menu

import os
import sys

def get_path(relative_path: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

MENU_PANELS = ("target", "generate", "send")
BLOCKED_NOTE = {
    "target": "Choose the output folder first.",
    "generate": "Set a target first.",
    "send": "Make at least one decoy first.",
}


class TooSmallScreen(Screen):
    """Shown while the terminal is smaller than the fixed layout."""

    def compose(self) -> ComposeResult:
        yield Static("", id="too-small-text")

    def on_mount(self) -> None:
        self._update(self.app.size)

    def on_resize(self, event: events.Resize) -> None:
        self._update(event.size)

    def _update(self, size) -> None:
        self.query_one("#too-small-text", Static).update(
            f"The terminal is too small.\n\n"
            f"Needed: {STAGE_WIDTH} x {STAGE_HEIGHT}\n"
            f"Now:    {size.width} x {size.height}\n\n"
            f"Make the window larger.")


class RADecoyApp(App):
    CSS_PATH = get_path("tui/styles.tcss") if hasattr(sys, "_MEIPASS") else "styles.tcss"
    TITLE = "RADecoy 1.0"
    BINDINGS = [Binding("ctrl+q", "request_quit", "Quit", priority=True)]
    ENABLE_COMMAND_PALETTE = False

    def __init__(self) -> None:
        super().__init__()
        self.session = Session()
        self.job: str | None = None                      # "load", "generate", "send" or None
        self.cancel_event: threading.Event | None = None
        self.menu_current: str | None = None
        self.current_panel = "folder"

    # ---- layout -------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        with Vertical(id="stage"):
            with Horizontal(id="cols"):
                with Vertical(id="left"):
                    with Horizontal(id="header"):
                        yield ArtView(art.HEADER_R, tip=True, id="mark")
                        yield ArtView(art.TITLE, id="title")
                    yield Menu(id="menu")
                    yield Static("", id="menu-note")
                    with ContentSwitcher(initial="folder", id="panels"):
                        yield FolderPanel(id="folder")
                        yield TargetPanel(id="target")
                        yield GeneratePanel(id="generate")
                        yield SendPanel(id="send")
                        yield BrowserPanel(id="browse")
                        yield ConfirmPanel(id="confirm")
                with Vertical(id="right"):
                    yield ArtView(art.BIG_SYMBOL, tip=True, id="symbol")
            yield Footer()

    def on_mount(self) -> None:
        self.register_theme(RADECOY_THEME)
        self.theme = "radecoy"
        self.show("folder")
        self._check_size(self.size)

    # ---- fixed size ---------------------------------------------------------------
    def on_resize(self, event: events.Resize) -> None:
        self._check_size(event.size)

    def _check_size(self, size) -> None:
        small = size.width < STAGE_WIDTH or size.height < STAGE_HEIGHT
        showing = isinstance(self.screen, TooSmallScreen)
        if small and not showing:
            self.push_screen(TooSmallScreen())
        elif not small and showing:
            self.pop_screen()

    # ---- moving between panels ----------------------------------------------------
    def panel(self, panel_id: str) -> Panel:
        return self.query_one(f"#{panel_id}", Panel)

    def show(self, panel_id: str) -> None:
        self.current_panel = panel_id
        if panel_id in MENU_PANELS:
            self.menu_current = panel_id
        elif panel_id == "folder":
            self.menu_current = None
        self.query_one("#panels", ContentSwitcher).current = panel_id
        self.panel(panel_id).on_show()
        self.refresh_menu()

    def refresh_menu(self) -> None:
        s = self.session
        free = self.job is None
        enabled = {
            "target": s.has_folder and free,
            "generate": s.has_target and free,
            "send": s.count > 0 and free,
        }
        if self.job and self.menu_current:
            enabled[self.menu_current] = True       # the running one stays readable
        n = s.count
        suffix = {"generate": f"{n} decoy{'s' if n != 1 else ''}" if n else ""}
        self.query_one(Menu).update_state(self.menu_current, enabled, suffix)

    def on_menu_selected(self, message: Menu.Selected) -> None:
        if message.key == self.menu_current and self.current_panel == message.key:
            return
        self.show(message.key)

    def on_menu_blocked(self, message: Menu.Blocked) -> None:
        if self.job is not None:
            text = "Please wait, or cancel the running job first."
        elif not self.session.has_folder:
            text = BLOCKED_NOTE["target"]
        else:
            text = BLOCKED_NOTE[message.key]
        note = self.query_one("#menu-note", Static)
        note.update(text)
        self.set_timer(3.0, lambda: note.update(""))

    # ---- steps used by the panels -------------------------------------------------
    def open_folder_step(self, return_to: str | None = None) -> None:
        folder = self.query_one("#folder", FolderPanel)
        folder.return_to = return_to
        self.show("folder")

    def after_folder_set(self, return_to: str | None) -> None:
        self.show(return_to or "target")

    def after_target_set(self) -> None:
        self.show("generate")

    def open_browser(self, mode: str, start: str, on_pick: Callable[[Path], None], back: str) -> None:
        self.query_one("#browse", BrowserPanel).open(mode, start, on_pick, back)
        self.show("browse")

    def confirm(self, message: str, yes: str, no: str, on_yes: Callable[[], None], back: str,
                on_no: Callable[[], None] | None = None) -> None:
        self.query_one("#confirm", ConfirmPanel).ask(message, yes, no, on_yes, back, on_no)
        self.show("confirm")

    # ---- a paste that no input caught (for example a drop while the menu has focus)
    def on_paste(self, event: events.Paste) -> None:
        if self.current_panel in ("folder", "target") and self.job is None:
            if self.panel(self.current_panel).accept_drop(event.text):
                event.stop()

    # ---- quitting -----------------------------------------------------------------
    def action_request_quit(self) -> None:
        if self.current_panel == "confirm":
            self._quit()
        elif self.job == "generate":
            self.confirm("Decoys are being generated.\nIf you quit now they are lost.\n\nQuit?",
                         "Quit", "Stay", on_yes=self._quit, back=self.current_panel)
        elif self.session.count:
            n = self.session.count
            self.confirm(f"{n} decoy{'s' if n != 1 else ''} not sent yet.\nThey are lost if you quit.\n\nQuit?",
                         "Quit", "Stay", on_yes=self._quit, back=self.current_panel)
        else:
            self._quit()

    def _quit(self) -> None:
        if self.cancel_event is not None:
            self.cancel_event.set()
        self.exit()
