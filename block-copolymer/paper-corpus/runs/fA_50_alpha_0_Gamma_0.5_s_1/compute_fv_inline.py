"""Inline fv per stage — adapts compute_fv.py to dump.<sim>.<step> naming."""
import re, sys
from pathlib import Path
sys.path.insert(0, '/home2/smathur/matagent-diy/skills/bcp-md/scripts')
from compute_fv import compute_fv

ROOT = Path('/home2/smathur/matagent-diy/runs/fA_50_alpha_0_Gamma_0.5_s_1')
fA = 0.5
results = []
for n in range(6):
    leaf = ROOT / f'equil_{n}'
    # find dump.<n>.<step>, take last 5 by step
    pat = re.compile(rf'dump\.{n}\.(\d+)$')
    cands = []
    for p in leaf.iterdir():
        m = pat.match(p.name)
        if m:
            cands.append((int(m.group(1)), p))
    cands.sort(reverse=True)
    files = [p for _, p in cands[:5]]
    fv = compute_fv(files, fA)
    print(f"stage {n}  step {cands[0][0]}  fv = {fv:.4f}")
    results.append((n, cands[0][0], fv))

import json
(ROOT / 'fv_per_stage.json').write_text(json.dumps(results, indent=2))
