from domain import RADecoy
from fileio import load_atom, save_atom

SIGMA_NOISE = 0.02
GT_SIGMA_DEG = 1
LT_RANGE_DEG = (10, 20) # 15 30
CUTOFF = 2.0

raw_atoms = load_atom("raw_dataset/5DK3.cif.gz")
decoy = RADecoy(raw_atoms, 0.02)
save_atom(decoy.guide, "result/5DK3_OG.cif.gz")

# decoy.global_torsion(GT_SIGMA_DEG)
# gt_decoy = decoy.decoy
# save_atom(gt_decoy, "result/5DK3_GT.cif.gz")

decoy.reset_decoy()

decoy.local_torsion(LT_RANGE_DEG)
lt_decoy = decoy.decoy
save_atom(lt_decoy, "result/5DK3_LT.cif.gz")

print(decoy.metrics())

# 초주보

# (1.1152516603469849, 0.8801495988808633, 0.861584124357804) - 0.02, 1, (15,30), 2.0
# (1.2701479196548462, 0.9465262685846355, 0.947300910949707) - 0.02, 1, (15,30), 2.0
# (0.08480209112167358, 0.9997925347160275, 0.9999827337808935) - 0.02, (10, 20), 2.0