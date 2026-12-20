from dataclasses import InitVar, dataclass, field
from itertools import pairwise

import biotite.structure as struc
from biotite.structure import AtomArray, segments
from numpy import ndarray

from src.calc import (
    apply_global_torsion,
    apply_local_torsion,
    calc_metrics,
    check_steric_clash,
    noise_gaussian,
)
from src.exceptions import DataError


@dataclass(slots=True)
class RADecoy:
    """ _summary_ """
    atoms : InitVar[AtomArray]
    basic_sigma : float
    guide : AtomArray = field(init=False, repr=False)
    decoy : AtomArray = field(init=False, repr=False)
    _bb_mask : ndarray = field(init=False, repr=False)
    _ca_mask : ndarray = field(init=False, repr=False)

    def __post_init__(self, atoms: AtomArray):
        if len(atoms) == 0:
            raise DataError("AtomArray is empty.")

        aa_mask = struc.filter_amino_acids(atoms)
        if len(atoms[aa_mask]) == 0:
            raise DataError("No amino acid atoms found in AtomArray.")

        self.guide = atoms[aa_mask]
        self._bb_mask = struc.filter_peptide_backbone(self.guide)
        self._ca_mask = self.guide.get_annotation("atom_name") == "CA"
        self.reset_decoy()
        
    def _opt_decoy(self) -> None:
        starts = struc.get_residue_starts(self.guide, add_exclusive_stop=True)
        for start, stop in pairwise(starts):
            guide_aa = self.guide[start:stop]
            decoy_aa = self.decoy[start:stop]
            is_bb = self._bb_mask[start:stop]
            is_sidechain = ~is_bb

            if is_bb.sum() == 3 and is_sidechain.any():
                transform = struc.superimpose(fixed=decoy_aa[is_bb], mobile=guide_aa[is_bb])
                moved_sidechain = transform.apply(guide_aa[is_sidechain])

                decoy_slice = self.decoy.coord[start:stop]
                decoy_slice[is_sidechain] = moved_sidechain.coord

    def _align_chains(self) -> None:
        starts = segments.get_segment_starts(self.guide, add_exclusive_stop=True)
        for start, stop in pairwise(starts):
            is_ca = self._ca_mask[start:stop]
            if is_ca.sum() >= 3:
                guide_chain = self.guide[start:stop]
                decoy_chain = self.decoy[start:stop]
                transform = struc.superimpose(fixed=guide_chain[is_ca], mobile=decoy_chain[is_ca])
                moved_chain = transform.apply(decoy_chain)
                self.decoy.coord[start:stop] = moved_chain.coord

    def _check_steric(self, cutoff = 2.0):
        check_steric_clash(self.decoy, cutoff)

    def global_torsion(self, sigma_deg: float = 1.0, cutoff = 2.0):
        apply_global_torsion(self.decoy, self._bb_mask, sigma_deg)
        self._align_chains()
        self._opt_decoy()
        self._check_steric(cutoff)

    def local_torsion(self, range_deg: tuple[float] = (15.0, 30.0), cutoff = 2.0):         
        apply_local_torsion(self.decoy, self._bb_mask, range_deg)
        self._opt_decoy()
        self._check_steric(cutoff)

    def reset_decoy(self):
        self.decoy = noise_gaussian(self.guide, self._bb_mask, self.basic_sigma)

    def metrics(self):
        return calc_metrics(self.guide, self.decoy, self._ca_mask)
    