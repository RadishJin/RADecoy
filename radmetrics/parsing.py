import gzip

import biotite.structure as struc
from biotite.structure.io import pdbx


def load_structure(id: str) -> struc.AtomArray:

    with gzip.open(f"raw_dataset/{id}.cif.gz", "rt", encoding = "utf-8") as f:
        raw = pdbx.CIFFile.read(f)

    atoms = pdbx.get_structure(raw, model= 1)

    return atoms
