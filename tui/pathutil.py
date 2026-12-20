"""Turning text from the keyboard or from a drag and drop into a usable path."""
from __future__ import annotations

import os
import re
import shlex
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlparse

ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def _candidates(text: str) -> list[str]:
    s = text.strip()
    if not s:
        return []
    s = s.splitlines()[0].strip()
    out = [s]
    if s.lower().startswith("file://"):
        p = unquote(urlparse(s).path)
        if os.name == "nt" and re.match(r"^/[A-Za-z]:", p):
            p = p[1:]
        out.append(p)
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        out.append(s[1:-1])
    if os.name != "nt":
        out.append(re.sub(r"\\(.)", r"\1", s))       # "My\ File" -> "My File"
        try:
            parts = shlex.split(s)
            if parts:
                out.append(parts[0])
        except ValueError:
            pass
    return [os.path.expanduser(c.strip()) for c in out if c.strip()]


def clean_path_text(text: str) -> str:
    """Best guess of the real path: the first candidate that exists, else the first one."""
    cands = _candidates(text)
    if not cands:
        return ""
    for c in cands:
        if Path(c).exists():
            return c
    # nothing exists: prefer the version without quotes or escapes
    return cands[-1] if len(cands) > 1 and os.name != "nt" else cands[0]


def check_folder(text: str) -> tuple[Path | None, str | None]:
    s = clean_path_text(text)
    if not s:
        return None, "Enter a folder path."
    p = Path(s)
    if not p.exists():
        return None, "This folder does not exist."
    if not p.is_dir():
        return None, "This path is not a folder."
    try:
        with tempfile.TemporaryFile(dir=p):
            pass
    except OSError:
        return None, "You cannot write in this folder."
    return p.resolve(), None


def check_cif_gz(text: str) -> tuple[Path | None, str | None]:
    s = clean_path_text(text)
    if not s:
        return None, "Enter a file path."
    p = Path(s)
    if not p.exists():
        return None, "This file does not exist."
    if not p.is_file():
        return None, "This path is not a file."
    if not p.name.lower().endswith(".cif.gz"):
        return None, "The file must end with .cif.gz."
    return p.resolve(), None


def check_alias(text: str) -> str | None:
    s = text.strip()
    if not s:
        return "Enter a name for this target."
    if not ALIAS_RE.match(s):
        return "Name can use letters, numbers, - and _ only."
    return None


def alias_from_file(p: Path) -> str:
    stem = p.name[: -len(".cif.gz")] if p.name.lower().endswith(".cif.gz") else p.stem
    return re.sub(r"[^A-Za-z0-9_-]", "_", stem)
