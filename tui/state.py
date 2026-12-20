"""Data the front end keeps. Nothing here touches the backend."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from config import (
    DEFAULT_CUTOFF,
    DEFAULT_GT_SIGMA_DEG,
    DEFAULT_LT_MAX_DEG,
    DEFAULT_LT_MIN_DEG,
    DEFAULT_METHOD,
)


@dataclass(frozen=True)
class Params:
    """The values chosen on the Generate Decoy screen."""
    method: str = DEFAULT_METHOD            # "GT" or "LT"
    gt_sigma_deg: float = DEFAULT_GT_SIGMA_DEG
    lt_min_deg: float = DEFAULT_LT_MIN_DEG
    lt_max_deg: float = DEFAULT_LT_MAX_DEG
    cutoff: float = DEFAULT_CUTOFF

    def key(self) -> tuple:
        """Two runs with the same key share the same letter.
        Only the values the chosen method really uses are compared."""
        if self.method == "GT":
            return ("GT", self.gt_sigma_deg, self.cutoff)
        return ("LT", self.lt_min_deg, self.lt_max_deg, self.cutoff)

    def describe(self) -> str:
        if self.method == "GT":
            return f"GT, sigma {self.gt_sigma_deg:g} deg, cutoff {self.cutoff:g} A"
        return f"LT, range {self.lt_min_deg:g}-{self.lt_max_deg:g} deg, cutoff {self.cutoff:g} A"


DEFAULT_PARAMS = Params()


def letters_for(n: int) -> str:
    """1 -> A, 2 -> B, ... 26 -> Z, 27 -> AA, 28 -> AB ..."""
    out = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(ord("A") + r) + out
    return out


@dataclass
class DecoyRecord:
    letter: str
    number: int
    stem: str                       # for example "1CRN_D_A1" (no extension)
    params: Params
    atoms: Any                      # whatever the backend returns for a decoy (opaque here)
    metrics: dict = field(default_factory=dict)   # rmsd, lddt, tmscore

    @property
    def label(self) -> str:
        return f"{self.letter}{self.number}"

    @property
    def filename(self) -> str:
        return f"{self.stem}.cif.gz"


class Session:
    """Everything that belongs to the current target. Replaced when a new target is set."""

    def __init__(self) -> None:
        self.output_dir: Path | None = None
        self.reset_target()

    def reset_target(self) -> None:
        self.target_path: Path | None = None
        self.alias: str = ""
        self.handle: Any = None             # object returned by hooks.load_target
        self.records: list[DecoyRecord] = []
        self.letter_by_key: dict[tuple, str] = {}
        self.params: Params = DEFAULT_PARAMS
        self.quantity: int | None = None    # last quantity typed (UI convenience)

    # ---- state questions the menu asks -------------------------------------------------
    @property
    def has_folder(self) -> bool:
        return self.output_dir is not None

    @property
    def has_target(self) -> bool:
        return self.handle is not None

    @property
    def count(self) -> int:
        return len(self.records)

    # ---- letters and numbering -----------------------------------------------------------
    def peek_letter(self, params: Params) -> tuple[str, int]:
        """Letter and first number the next run would use. Changes nothing."""
        key = params.key()
        letter = self.letter_by_key.get(key)
        if letter is None:
            letter = letters_for(len(self.letter_by_key) + 1)
        used = sum(1 for r in self.records if r.letter == letter)
        return letter, used + 1

    def commit_run(self, params: Params, records: list[DecoyRecord]) -> None:
        self.letter_by_key.setdefault(params.key(), records[0].letter)
        self.records.extend(records)

    def batches(self) -> list[tuple[str, Params, int]]:
        """(letter, params, count) for each letter, in order of first use."""
        out: dict[str, list] = {}
        for r in self.records:
            if r.letter not in out:
                out[r.letter] = [r.params, 0]
            out[r.letter][1] += 1
        return [(k, v[0], v[1]) for k, v in out.items()]
