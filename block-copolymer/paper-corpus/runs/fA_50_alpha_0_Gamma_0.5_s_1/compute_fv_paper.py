"""Vertical fraction fv per stage, using paper's eq. 8 directly:
   fv = sum_xy [ A(x,y) ∩ B(x,y)^C / (Lx Ly) ] / fA
   A(x,y), B(x,y) = projection along z (any A or B bead at xy), B^C = no B at xy.
"""
import numpy as np, json, sys
from pathlib import Path
sys.path.insert(0, '/home2/smathur/matagent-diy/skills/bcp-md/scripts')
from compute_fv import load_trj, count_2D

ROOT = Path('/home2/smathur/matagent-diy/runs/fA_50_alpha_0_Gamma_0.5_s_1')
fA = 0.5
delta = [0.25, 0.25, 0.25]
results = []

for n in range(6):
    leaf = ROOT / f'equil_{n}'
    cands = sorted(leaf.glob(f'dump.{n}.*'),
                   key=lambda p: int(p.name.rsplit('.',1)[1]), reverse=True)
    # Average over last 5 dumps
    A_acc = None; B_acc = None
    for f in cands[:5]:
        trj, box = load_trj(f)
        if A_acc is None:
            A_acc = count_2D(trj[trj[:,2]==1], box, delta)
            B_acc = count_2D(trj[trj[:,2]==2], box, delta)
        else:
            A_acc += count_2D(trj[trj[:,2]==1], box, delta)
            B_acc += count_2D(trj[trj[:,2]==2], box, delta)
    A_bin = (A_acc > 0).astype(int)
    B_bin = (B_acc > 0).astype(int)
    notB = 1 - B_bin
    inter = int(np.logical_and(A_bin, notB).sum())
    npix = A_bin.size
    fv = inter / npix / fA
    print(f"stage {n}: step {cands[0].name}  pixels(A)={A_bin.sum()}  pixels(notB)={notB.sum()}  intersection={inter}  fv={fv:.4f}")
    results.append({'stage': n, 'step': int(cands[0].name.rsplit('.',1)[1]), 'fv': fv})

(ROOT / 'fv_per_stage.json').write_text(json.dumps(results, indent=2))
print(f"\nwrote {ROOT/'fv_per_stage.json'}")
