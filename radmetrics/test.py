from domain import RADecoy
from parsing import load_structure

GAUSSIAN_NOISE = 0.04    # 최초 좌표 섭동할 기본값

raw_atoms = load_structure("1CRN")
decoy = RADecoy(raw_atoms)
decoy.set_decoy(sigma=GAUSSIAN_NOISE)
decoy.opt_decoy()

print(decoy.guide[:20])
print(decoy.decoy[:20])