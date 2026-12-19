from domain import RADecoy
from parsing import load_structure

GAUSSIAN_NOISE = 0.04    # 최초 좌표 섭동할 기본값

raw_atoms = load_structure("1CRN")
decoy = RADecoy(raw_atoms, GAUSSIAN_NOISE)
decoy.global_torsion(1)

print(decoy.guide[:20])
print(decoy.decoy[:20])