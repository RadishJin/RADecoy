from itertools import pairwise

import biotite.structure as struc
import numpy as np
from biotite.structure import AtomArray, segments
from exceptions import DataError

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

def noise_gaussian(atoms: AtomArray, sigma: float = 0.04) -> AtomArray:
    if sigma <= 0:
        raise DataError(f"Sigma must be a positive value, got {sigma}.")
    
    pre = atoms.copy()
    bb_mask = struc.filter_peptide_backbone(pre)

    idx = np.count_nonzero(bb_mask)
    noise = _RNG.normal(size=(idx, 3), scale=sigma)
    pre.coord[bb_mask] += noise

    return pre

def apply_global_torsion(atoms : AtomArray, bb_mask: np.ndarray, sigma_deg: float) -> None:
    bb_atoms = atoms[bb_mask]
    if sigma_deg <= 0:
        raise DataError("sigma must be positive")
    sigma_rad = np.deg2rad(sigma_deg)
    coords = bb_atoms.coord
    res_names = bb_atoms.res_name

    chain_idx = segments.get_segment_starts(bb_atoms, add_exclusive_stop=True)
    for seg_start, seg_stop in pairwise(chain_idx):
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

def apply_local_torsion(atoms : AtomArray, bb_mask: np.ndarray, radian: float) -> AtomArray:

    pre = atoms.copy()

    mid = int(len(pre)/2)

    downstream = pre[mid:]
    axis = pre[mid - 1].coord - pre[mid - 2].coord
    support = pre[mid-1].coord
    downstream = struc.rotate_about_axis(
        downstream,
        angle = radian,
        axis = axis,
        support = support
    )
    struc.coord(pre[mid:])[:] = struc.coord(downstream)

    return pre
