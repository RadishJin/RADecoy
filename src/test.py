from domain import RADecoy
from fileio import load_atom, save_atom

SIGMA_NOISE = 0.02
GT_SIGMA_DEG = 1
LT_RANGE_DEG = (15, 30)
CUTOFF = 2.0

raw_atoms = load_atom("1CLL")
decoy = RADecoy(raw_atoms, 0.02)
gt_decoy = decoy.global_torsion(GT_SIGMA_DEG)
decoy.reset_decoy()
lt_decoy = decoy.local_torsion(LT_RANGE_DEG)


# save_cif_gz(decoy.guide, "decoy/1cll_guide.cif.gz")
save_atom(decoy.decoy, "result/1cll_lt_decoy.cif.gz")
