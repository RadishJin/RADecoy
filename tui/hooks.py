"""
Connection points to the backend.

The front end calls ONLY the functions in this file. Each one is an empty shell that
explains what the screen expects. Put the real calls inside.

All of these run in a worker thread, not in the UI thread, so it is fine if they are slow.
Do not touch any widget from here.

The front end knows three kinds of failure. Raise these (not the backend ones) so the
screens can show the right message:

    TargetBrokenError          <- backend DataError raised while reading the target
    DecoyRejectedError         <- backend StericClashError
    MethodNotApplicableError   <- backend NotAvailError
                                  NOTE: StericClashError is a subclass of NotAvailError,
                                  so catch StericClashError FIRST.

Anything else that is raised is shown as "Unexpected error".
"""
from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Any

from state import DecoyRecord, Params

from src.domain import RADecoy
from src.fileio import load_atom, save_atom
from src.exceptions import DataError, NotAvailError, StericClashError

# Basic noise sigma. Not adjustable by the user (it is the fixed default of the backend).
SIGMA_NOISE = 0.02

class TargetBrokenError(Exception):
    """The .cif.gz file is damaged or has missing data."""


class DecoyRejectedError(Exception):
    """The decoy is not physically possible (atoms overlap)."""


class MethodNotApplicableError(Exception):
    """The chosen method cannot be used on this target (for example no hinge site)."""


def load_target(path: Path) -> Any:
    """
    Called when the user presses "Set Target" with a .cif.gz file.

    Expected work:
        raw_atoms = load_structure(str(path))
        handle = RADecoy(raw_atoms, SIGMA_NOISE)     # this also checks the file
        return handle
    Return the RADecoy object (the front end keeps it and passes it back below).
    A broken file (backend DataError) -> raise TargetBrokenError.
    """
    raw_atoms = load_atom(path)
    try:
        handle = RADecoy(raw_atoms, SIGMA_NOISE)
        return handle
    except DataError:
        raise TargetBrokenError

def generate_one(handle: RADecoy, params: Params) -> Any:
    handle.reset_decoy()

    if params.method == "GT":
        try:
            handle.global_torsion(params.gt_sigma_deg, params.cutoff)
        except StericClashError:
            raise DecoyRejectedError
    else:
        try:
            handle.local_torsion((params.lt_min_deg, params.lt_max_deg), params.cutoff)
        except NotAvailError:
            raise MethodNotApplicableError
        except StericClashError:
            raise DecoyRejectedError

    return handle.decoy

def compute_metrics(handle: RADecoy) -> dict[str, float]:
    rmsd, lddt, tmscore = handle.metrics()
    return {"rmsd": rmsd, "lddt": lddt, "tmscore": tmscore}

def save_decoy(decoy_atoms: Any, path: Path) -> None:
    save_atom(decoy_atoms, path)

MANIFEST_COLUMNS = [
    "file", "decoy", "rmsd", "lddt", "tmscore", "method"]

def write_manifest(records: list[DecoyRecord], path: Path) -> None:
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        for r in records:
            m = r.metrics
            writer.writerow({
                "file": r.filename,
                "decoy": r.label,
                "rmsd": m.get("rmsd", ""),
                "lddt": m.get("lddt", ""),
                "tmscore": m.get("tmscore", ""),
                "method": r.params.method,
            })
    os.replace(tmp, path)
