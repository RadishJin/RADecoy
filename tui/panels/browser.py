from __future__ import annotations

from pathlib import Path
from typing import Callable

from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Button, DirectoryTree, Static

from panels.base import Panel


class BrowseTree(DirectoryTree):
    mode = "folder"     # "folder" shows folders only, "file" shows folders and .cif.gz files
    ICON_NODE = "+ "            # plain marks instead of the default emoji icons
    ICON_NODE_EXPANDED = "- "
    ICON_FILE = "  "

    def filter_paths(self, paths):
        keep = []
        for p in paths:
            if p.name.startswith("."):
                continue
            if p.is_dir() or (self.mode == "file" and p.name.lower().endswith(".cif.gz")):
                keep.append(p)
        return keep


class BrowserPanel(Panel):
    """A folder or file picker that lives inside the interaction area."""

    BINDINGS = [Binding("escape", "back", "Back")]

    def compose(self):
        yield Static("", id="browse-title", classes="panel-title")
        yield Static("", id="browse-path", classes="hint")
        yield BrowseTree(Path.home(), id="browse-tree")
        with Horizontal(classes="row buttons"):
            yield Button("Up", id="browse-up", compact=True)
            yield Button("Home", id="browse-home", compact=True)
            yield Button("Select this folder", id="browse-select", compact=True)
            yield Button("Back", id="browse-back", compact=True)

    def open(self, mode: str, start: str, on_pick: Callable[[Path], None], back: str) -> None:
        self._on_pick, self._back = on_pick, back
        tree = self.query_one(BrowseTree)
        tree.mode = mode
        self.query_one("#browse-title", Static).update("Select Folder" if mode == "folder" else "Select File")
        self.query_one("#browse-select", Button).display = mode == "folder"
        self.query_one("#browse-path", Static).set_class(False, "-error")
        self._go(self._start_dir(start))

    @staticmethod
    def _start_dir(text: str) -> Path:
        from pathutil import clean_path_text
        s = clean_path_text(text) if text.strip() else ""
        if s:
            p = Path(s)
            for cand in (p, p.parent):
                if cand.is_dir():
                    return cand
        return Path.home()

    def _go(self, path: Path) -> None:
        tree = self.query_one(BrowseTree)
        tree.path = path
        tree.reload()
        self.query_one("#browse-path", Static).update(str(path))

    def on_show(self) -> None:
        self.query_one(BrowseTree).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        tree = self.query_one(BrowseTree)
        bid = event.button.id
        if bid == "browse-up":
            self._go(Path(tree.path).parent)
        elif bid == "browse-home":
            self._go(Path.home())
        elif bid == "browse-back":
            self.action_back()
        elif bid == "browse-select":
            node = tree.cursor_node
            path = Path(node.data.path) if node is not None and node.data is not None else Path(tree.path)
            self._finish(path if path.is_dir() else path.parent)

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        event.stop()
        self._finish(Path(event.path))

    def action_back(self) -> None:
        self.app.show(self._back)

    def _finish(self, path: Path) -> None:
        self.app.show(self._back)
        self._on_pick(path)
