"""Headless walk through the whole flow with a pretend backend.

    python tests/smoke_flow.py

It replaces the functions in hooks.py with small fakes so the screens can be checked
without the real backend. It does not change any project file.
"""
from __future__ import annotations

import asyncio
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from textual import events
from textual.widgets import Input, RadioButton

import hooks
from app import RADecoyApp, TooSmallScreen
from widgets import Menu, PathInput


class Fake:
    mode = "ok"            # "ok", "flaky", "always_clash", "slow", "broken"

    @staticmethod
    def load_target(path):
        if Fake.mode == "broken":
            raise hooks.TargetBrokenError()
        return {"path": str(path)}

    @staticmethod
    def generate_one(handle, params):
        if Fake.mode == "always_clash":
            raise hooks.DecoyRejectedError()
        if Fake.mode == "flaky" and random.random() < .5:
            raise hooks.DecoyRejectedError()
        if Fake.mode == "slow":
            time.sleep(.3)
        return object()

    @staticmethod
    def compute_metrics(handle, atoms):
        return {"rmsd": 1.0, "lddt": .9, "tmscore": .8}

    @staticmethod
    def save_decoy(atoms, path):
        Path(path).write_text("x")

    @staticmethod
    def write_manifest(records, path):
        Path(path).write_text("manifest")


for name in ("load_target", "generate_one", "compute_metrics", "save_decoy", "write_manifest"):
    setattr(hooks, name, getattr(Fake, name))


def screen_text(app) -> str:
    return "\n".join("".join(seg.text for seg in strip) for strip in app.screen._compositor.render_strips())


async def wait_until(pilot, cond, timeout=8.0):
    end = time.time() + timeout
    while time.time() < end:
        await pilot.pause(0.05)
        if cond():
            await pilot.pause(0.15)     # let the layout settle before the next click
            return
    raise AssertionError("timeout")


async def click(pilot, selector: str) -> None:
    """Buttons ignore a second click for 0.2 s while they flash, so wait a little."""
    await pilot.click(selector)
    await pilot.pause(0.3)


async def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    out = tmp / "out folder"
    out.mkdir()
    target = tmp / "my target.cif.gz"
    target.write_bytes(b"x")

    # ---- too small terminal
    app = RADecoyApp()
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, TooSmallScreen), "should warn"
        assert "100 x 30" in screen_text(app)
        await pilot.resize_terminal(120, 36)
        await pilot.pause()
        assert not isinstance(app.screen, TooSmallScreen), "should recover"
    print("ok too small")

    app = RADecoyApp()
    async with app.run_test(size=(130, 40)) as pilot:
        await pilot.pause()
        menu = app.query_one(Menu)
        assert not any(menu.enabled.values()), "menu locked before folder"

        # ---- folder: bad then good (a dropped path with escaped space)
        box = app.query_one("#folder-input", PathInput)
        box.post_message(events.Paste(str(tmp / "nope")))
        await pilot.pause()
        assert "does not exist" in screen_text(app)
        assert app.current_panel == "folder"
        dropped = str(out).replace(" ", "\\ ")
        box.post_message(events.Paste(dropped))
        await wait_until(pilot, lambda: app.current_panel == "target")
        assert app.session.output_dir == out.resolve()
        print("ok folder")

        # ---- target: drop with quotes, alias filled, then confirm
        tbox = app.query_one("#target-input", PathInput)
        tbox.post_message(events.Paste(f"'{target}'"))
        await pilot.pause()
        assert app.query_one("#alias-input", Input).value == "my_target", app.query_one("#alias-input", Input).value
        app.query_one("#alias-input", Input).value = "1CRN"
        await click(pilot, "#target-ok")
        await wait_until(pilot, lambda: app.current_panel == "generate")
        assert app.session.alias == "1CRN"
        print("ok target")

        # ---- generate: bad value, then 5 decoys
        app.query_one("#qty", Input).value = "0"
        await click(pilot, "#gen-start")
        await pilot.pause()
        assert "Quantity" in screen_text(app)
        app.query_one("#qty", Input).value = "5"
        Fake.mode = "flaky"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 5)
        await wait_until(pilot, lambda: app.job is None)
        assert [r.label for r in app.session.records] == ["A1", "A2", "A3", "A4", "A5"]
        assert "5 decoys" in screen_text(app)
        assert app.query_one(Menu).enabled["send"]
        print("ok generate A")

        # ---- same values again continues numbering, new values give letter B
        await click(pilot, "#done-more")
        await pilot.pause(0.2)
        app.query_one("#qty", Input).value = "2"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 7 and app.job is None)
        assert [r.label for r in app.session.records][-2:] == ["A6", "A7"]
        await click(pilot, "#done-more")
        await pilot.pause(0.2)
        app.query_one("#cutoff", Input).value = "2.5"
        app.query_one("#qty", Input).value = "3"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 10 and app.job is None)
        assert [r.label for r in app.session.records][-3:] == ["B1", "B2", "B3"]
        await click(pilot, "#done-more")
        await pilot.pause(0.2)
        app.query_one("#cutoff", Input).value = "2"
        app.query_one("#qty", Input).value = "1"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 11 and app.job is None)
        assert app.session.records[-1].label == "A8"
        print("ok letters")

        # ---- LT method
        await click(pilot, "#done-more")
        await pilot.pause(0.2)
        app.query_one("#method-lt", RadioButton).value = True
        await pilot.pause()
        assert app.query_one("#gt-sigma", Input).disabled and not app.query_one("#lt-min", Input).disabled
        app.query_one("#lt-min", Input).value = "40"
        await click(pilot, "#gen-start")
        await pilot.pause()
        assert "min must not be larger" in screen_text(app)
        app.query_one("#lt-min", Input).value = "15"
        app.query_one("#qty", Input).value = "1"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 12 and app.job is None)
        assert app.session.records[-1].label == "C1"
        print("ok LT")

        # ---- failure after 10 in a row: nothing of the run is kept
        await click(pilot, "#done-more")
        await pilot.pause(0.2)
        app.query_one("#qty", Input).value = "3"
        app.query_one("#cutoff", Input).value = "1.5"
        Fake.mode = "always_clash"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.job is None)
        assert "does not fit this target" in screen_text(app)
        assert app.session.count == 12
        await click(pilot, "#fail-edit")
        await pilot.pause()
        assert "Generate Decoy" in screen_text(app)
        print("ok failure")

        # ---- cancel mid run
        Fake.mode = "slow"
        app.query_one("#qty", Input).value = "20"
        await click(pilot, "#gen-start")
        await pilot.pause(0.8)
        assert app.job == "generate"
        await click(pilot, "#gen-cancel")
        await wait_until(pilot, lambda: app.job is None)
        assert app.session.count == 12
        assert "Canceled" in screen_text(app)
        print("ok cancel")

        # ---- send, with an existing file to overwrite
        Fake.mode = "ok"
        (out / "1CRN_D_A1.cif.gz").write_text("old")
        app.show("send")
        await pilot.pause(0.2)
        await click(pilot, "#send-go")
        await pilot.pause()
        assert app.current_panel == "confirm"
        assert "overwritten" in screen_text(app)
        await pilot.press("y")
        await wait_until(pilot, lambda: app.job is None and app.current_panel == "send")
        files = sorted(p.name for p in out.iterdir())
        assert "manifest.csv" in files and "1CRN_D_A1.cif.gz" in files and "1CRN_D_C1.cif.gz" in files, files
        assert len([f for f in files if f.endswith(".cif.gz")]) == 12
        assert "Press Enter to exit" in screen_text(app)
        print("ok send", len(files), "files")

    # ---- new target after decoys asks first
    app = RADecoyApp()
    async with app.run_test(size=(120, 36)) as pilot:
        app.session.output_dir = out
        Fake.mode = "ok"
        app.show("target")
        await pilot.pause(0.3)
        app.query_one("#target-input", PathInput).fill(str(target))
        app.query_one("#alias-input", Input).value = "AAA"
        await click(pilot, "#target-ok")
        await wait_until(pilot, lambda: app.current_panel == "generate")
        app.query_one("#qty", Input).value = "2"
        await click(pilot, "#gen-start")
        await wait_until(pilot, lambda: app.session.count == 2 and app.job is None)
        app.show("target")
        await pilot.pause(0.3)
        app.query_one("#alias-input", Input).value = "BBB"
        await click(pilot, "#target-ok")
        await pilot.pause()
        assert app.current_panel == "confirm" and "deleted" in screen_text(app)
        await pilot.press("escape")
        await pilot.pause()
        assert app.current_panel == "target" and app.session.count == 2
        await click(pilot, "#target-ok")
        await pilot.pause(0.4)
        await pilot.press("y")
        await wait_until(pilot, lambda: app.current_panel == "generate")
        assert app.session.count == 0 and app.session.alias == "BBB"
        Fake.mode = "broken"
        app.show("target")
        await pilot.pause(0.3)
        await click(pilot, "#target-ok")
        await wait_until(pilot, lambda: app.job is None)
        assert "broken" in screen_text(app)
        print("ok new target")
        await pilot.press("ctrl+q")
    print("ALL OK")


asyncio.run(main())
