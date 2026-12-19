from dataclasses import InitVar, dataclass, field
from itertools import pairwise

import biotite.structure as struc
from biotite.structure import AtomArray
from exceptions import DataError
from numpy import ndarray
from preparing import noise_gaussian


@dataclass(slots=True)
class RADecoy:
    """ _summary_ """
    atoms : InitVar[AtomArray]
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
        
    def set_decoy(self, sigma: float = 0.04):
        self.decoy = noise_gaussian(self.guide, sigma)

    def opt_decoy(self) -> None:
        starts = struc.get_residue_starts(self.guide, add_exclusive_stop=True)
        for start, stop in pairwise(starts):
            guide_aa = self.guide[start:stop]
            decoy_aa = self.decoy[start:stop]
            is_bb = self._bb_mask[start:stop]
            is_sidechain = ~is_bb

            if is_bb.sum() == 3 and is_sidechain.any():
                _, transform = struc.superimpose(fixed=decoy_aa[is_bb], mobile=guide_aa[is_bb])
                moved_sidechain = transform.apply(guide_aa[is_sidechain])

                decoy_slice = self.decoy.coord[start:stop]
                decoy_slice[is_sidechain] = moved_sidechain.coord

    @property
    def guide_bb(self) -> AtomArray:
        return self.guide[self._bb_mask]
    @property
    def guide_ca(self) -> AtomArray:
        return self.guide[self._ca_mask]
    @property
    def decoy_bb(self) -> AtomArray:
        return self.decoy[self._bb_mask]
    @property
    def decoy_ca(self) -> AtomArray:
        return self.decoy[self._ca_mask]



    