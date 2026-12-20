import gzip
from pathlib import Path

from biotite.structure import AtomArray
from biotite.structure.io import pdbx


def load_atom(file_path: Path) -> AtomArray:
    with gzip.open(file_path, "rt", encoding="utf-8") as f:
        raw = pdbx.CIFFile.read(f)

    return pdbx.get_structure(raw, model=1)


def save_atom(atoms: AtomArray, filepath: Path) -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)

    cif_file = pdbx.CIFFile()
    pdbx.set_structure(cif_file, atoms, data_block="decoy")

    with gzip.open(filepath, "wt", encoding="utf-8", compresslevel=6) as f:
        cif_file.write(f)



# columns = ["rmsd", "tmscore", "lddt"]
# indices = pd.MultiIndex.from_tuples([
#     ('noise', '0.5Å'),
#     ('noise', '1.0Å'),
#     ('noise', '2.0Å'),
#     ('noise', '5.0Å'),
#     ('global torsion', "5°"),
#     ('global torsion', "10°"),
#     ('local torsion', "30°"),
#     ('local torsion', "60°")
# ], names = ['Type', 'Perturbation'])

# for id in id_list:
#     data = np.column_stack((rmsd_bb_dict[id], rmsd_ca_dict[id], tm_dict[id], lddt_bb_dict[id], lddt_ca_dict[id]))
#     df = pd.DataFrame(data, index= indices, columns = columns)
#     df.to_csv(f'result/{id}_result.csv', index= True, encoding='utf-8-sig')

