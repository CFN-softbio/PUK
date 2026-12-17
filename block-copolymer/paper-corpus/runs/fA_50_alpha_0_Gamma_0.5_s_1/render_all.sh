#!/bin/bash
# Render the final dump of each completed stage with VMD.
set -uo pipefail
ROOT=/home2/smathur/matagent-diy/runs/fA_50_alpha_0_Gamma_0.5_s_1
VMD=/home2/smathur/ENTER/envs/vmd/bin/vmd
cd "$ROOT"
mkdir -p renders

for n in 0 1 2 3 4 5; do
  if [ ! -f "equil_${n}/restart_equil_${n}" ]; then
    echo "stage $n: not yet done — skipping"
    continue
  fi
  last=$(ls equil_${n}/dump.${n}.* 2>/dev/null | awk -F. '{print $NF, $0}' | sort -n | tail -1 | awk '{print $2}')
  if [ -z "$last" ]; then
    echo "stage $n: no dumps found"; continue
  fi
  echo "$(date +%H:%M:%S) rendering stage $n  ($last)"
  "$VMD" -dispdev text -e render_stage.tcl -args "$last" "renders/stage_${n}" \
    > "renders/stage_${n}_vmd.log" 2>&1
  python3 - <<EOF
from PIL import Image
import os
for v in ['persp', 'top', 'side']:
    p = f'renders/stage_${n}_{v}.tga'
    if os.path.exists(p):
        Image.open(p).save(p.replace('.tga', '.png'))
        os.remove(p)
EOF
  echo "  stage $n rendered"
done
echo "done"
