from itertools import pairwise

import biotite.structure as struc
import numpy as np
from biotite.structure import AtomArray, segments

from exceptions import DataError, NotAvailError, StericClashError

_RNG = np.random.default_rng()

def _rodrigues_rotate(coords: np.ndarray, pivot: np.ndarray, axis: np.ndarray, radian: float) -> None:
    """In-place Rodrigues' rotation of 3D coordinates around an arbitrary axis."""
    if coords.shape[0] == 0 or radian == 0.0:
        return

    norm = np.linalg.norm(axis)
    if norm < 1e-12:
        return
    k = axis / norm

    v = coords - pivot
    cos_theta = np.cos(radian)
    sin_theta = np.sin(radian)

    # v_rot = v*cos + (k x v)*sin + k*(k . v)*(1 - cos)
    k_dot_v = v @ k  # shape: (M,)
    coords[:] = (
        v * cos_theta
        + np.cross(k, v) * sin_theta
        + np.outer(k_dot_v, k) * (1.0 - cos_theta)
        + pivot
    )

def _find_rotatable(atoms: AtomArray, bb_mask: np.ndarray) -> list[tuple[int, int]]:
    sse_list = struc.annotate_sse(atoms)
    bb_atoms = atoms[bb_mask]
    res_name = bb_atoms.res_name

    chain_idx = segments.get_segment_starts(bb_atoms, add_exclusive_stop=True)
    omited = np.asarray(struc.check_backbone_continuity(bb_atoms), dtype = int)
    seg_idx = np.unique(np.concatenate([chain_idx, omited]))

    cand_list = [] ; res_offset = 0
    for seg_start, seg_stop in pairwise(seg_idx):
        seg_bb = bb_atoms[seg_start:seg_stop]
        res_starts = struc.get_residue_starts(seg_bb, add_exclusive_stop=True)
        n_res = len(res_starts) - 1

        if n_res < 8:
            res_offset += n_res
            continue

        for i in range(3, n_res - 4):
            if sse_list[res_offset + i] != 0 or sse_list[res_offset + i + 1] != 0:
                continue

            r1_start = seg_start + res_starts[i]
            r2_start = seg_start + res_starts[i+1]
            r2_stop = seg_start + res_starts[i+2]
            if (r2_start - r1_start == 3) and (r2_stop - r2_start == 3):  # noqa: SIM102
                if not (res_name[r1_start] == 'PRO' and res_name[r2_start] == 'PRO'):
                    cand_list.append((int(seg_stop), int(r1_start)))

        res_offset += n_res

    return cand_list

def noise_gaussian(atoms: AtomArray, bb_mask: np.ndarray, sigma: float = 0.02) -> AtomArray:
    if sigma <= 0:
        raise DataError(f"Sigma must be a positive value, got {sigma}.")
    pre = atoms.copy()
    idx = np.count_nonzero(bb_mask)
    noise = _RNG.normal(size=(idx, 3), scale=sigma)
    pre.coord[bb_mask] += noise

    return pre

def calc_metrics(ans: struc.AtomArray, decoy: struc.AtomArray, ca_mask: np.ndarray) -> tuple[float, float, float]:
    ans_ca = ans[ca_mask] ; decoy_ca = decoy[ca_mask]
    transform = struc.superimpose(ans, decoy)
    fitted_decoy = transform.apply(decoy)
    fitted_decoy_ca = transform.apply(decoy_ca)

    rmsd = float(struc.rmsd(ans, fitted_decoy))
    lddt = float(struc.lddt(ans, fitted_decoy))

    n_range = np.arange(len(ans_ca))
    tm = float(struc.tm_score(ans_ca, fitted_decoy_ca, n_range, n_range))

    return rmsd, lddt, tm

def apply_global_torsion(atoms : AtomArray, bb_mask: np.ndarray, sigma_deg: float) -> None:
    bb_atoms = atoms[bb_mask]
    if sigma_deg <= 0:
        raise DataError("sigma must be positive")
    sigma_rad = np.deg2rad(sigma_deg)
    coords = bb_atoms.coord
    res_names = bb_atoms.res_name

    chain_idx = segments.get_segment_starts(bb_atoms, add_exclusive_stop=True)
    omited = struc.check_backbone_continuity(bb_atoms)
    seg_idx = np.unique(np.concatenate([chain_idx, omited]))
    for seg_start, seg_stop in pairwise(seg_idx):
        res_idx = struc.get_residue_starts(bb_atoms[seg_start:seg_stop], add_exclusive_stop=True)

        for start, stop in pairwise(res_idx):
            if stop - start != 3:
                continue

            idx_n = seg_start + start
            idx_ca = idx_n + 1
            idx_c = idx_n + 2
            next_res_idx = seg_start + stop

            if start > 0 and res_names[idx_n] != 'PRO':
                phi = _RNG.normal(0.0, sigma_rad)
                axis_phi = coords[idx_ca] - coords[idx_n]
                support_phi = coords[idx_ca]
                _rodrigues_rotate(coords[idx_c:seg_stop], support_phi, axis_phi, phi)

            if next_res_idx < seg_stop:
                psi = _RNG.normal(0.0, sigma_rad)
                axis_psi = coords[idx_c] - coords[idx_ca]
                support_psi = coords[idx_c]
                _rodrigues_rotate(coords[next_res_idx:seg_stop], support_psi, axis_psi, psi) 

    atoms.coord[bb_mask] = bb_atoms.coord

def apply_local_torsion(atoms : AtomArray, bb_mask: np.ndarray, range_deg : tuple[float, float] = (15, 30)):
    hinge_idx = _find_rotatable(atoms, bb_mask)
    bb_atoms = atoms[bb_mask]

    if not hinge_idx:
        raise NotAvailError('Local Torsion 적용 가능한 Hindge Site 불분명')
    
    seg_stop, r1_start = hinge_idx[int(_RNG.integers(len(hinge_idx)))]
    coords = bb_atoms.coord
    res_name = bb_atoms.res_name

    joints = []
    if res_name[r1_start] != 'PRO':
        joints.append((r1_start, r1_start + 1, r1_start + 2))      
    joints.append((r1_start + 1, r1_start + 2, r1_start + 3))      
    if res_name[r1_start + 3] != 'PRO':
        joints.append((r1_start + 3, r1_start + 4, r1_start + 5))  
    joints.append((r1_start + 4, r1_start + 5, r1_start + 6))     

    total_rad = np.deg2rad(_RNG.uniform(range_deg[0], range_deg[1]))
    weights = _RNG.dirichlet(np.ones(len(joints)))
    signs = _RNG.choice([-1.0, 1.0], size=len(joints))
    angles = total_rad * weights * signs

    for (p1, p2, rot_start), rad in zip(joints, angles):
        if rot_start >= seg_stop:
            continue
        pivot = coords[p1].copy()
        axis = coords[p2] - pivot
        _rodrigues_rotate(coords[rot_start:seg_stop], pivot, axis, float(rad))

    atoms.coord[bb_mask] = coords

def check_steric_clash(atoms : AtomArray, cutoff: float = 2.0) -> None:
    heavy = atoms[atoms.element != 'H']
    n_atoms = len(heavy)
    if n_atoms < 2:
        return

    cell_list = struc.CellList(heavy, cell_size=cutoff)
    neighbors = cell_list.get_atoms(heavy.coord, radius=cutoff)

    chain_ids = heavy.chain_id
    res_ids = heavy.res_id
    is_cys_sg = (heavy.res_name == 'CYS') & (heavy.atom_name == 'SG')

    for i in range(n_atoms):
        nbrs = neighbors[i]
        valid_j = nbrs[nbrs > i]
        if valid_j.size == 0:
            continue

        diff_chain = chain_ids[valid_j] != chain_ids[i]
        non_adjacent_res = np.abs(res_ids[valid_j] - res_ids[i]) >= 2
        clash_j = valid_j[diff_chain | non_adjacent_res]

        if is_cys_sg[i] and clash_j.size > 0:
            clash_j = clash_j[~is_cys_sg[clash_j]]

        if clash_j.size > 0:
            raise StericClashError('Not Biophysically Available Decoy')