#!/bin/bash
# Sequenced 6-stage cascade for fA=0.5, alpha=0, Gamma=0.5
# Each stage: 200k steps, timestep 0.006 -> 1200 tau per stage
#   equil_0..2: T=1.2 (anneal)
#   equil_3:    T=1.2 -> 0.8 (quench)
#   equil_4..5: T=0.8 (final)

set -euo pipefail
LMP=/home2/smathur/.local/bin/lmp
NP=32
ROOT=/home2/smathur/matagent-diy/runs/fA_50_alpha_0_Gamma_0.5_s_1
cd "$ROOT"

run_stage() {
  local n=$1 T_start=$2 T_end=$3 steps=$4
  local d="$ROOT/equil_${n}"
  mkdir -p "$d"
  cp "$ROOT/in.equil.txt" "$d/"
  if [ "$n" = "0" ]; then
    cp "$ROOT/data_pure_2.txt" "$d/"
  else
    local prev=$((n - 1))
    cp "$ROOT/equil_${prev}/restart_equil_${prev}" "$d/"
  fi
  cd "$d"
  echo "=== stage $n  T=$T_start -> $T_end  steps=$steps ==="
  /usr/bin/time -f '  wall=%E  cpu=%P' \
    mpirun -np "$NP" "$LMP" -in in.equil.txt \
      -v sim "$n" -v T_start "$T_start" -v T_end "$T_end" -v steps "$steps" \
      > run.out 2>&1
  if [ ! -f "restart_equil_${n}" ]; then
    echo "STAGE $n FAILED — no restart_equil_${n}"
    tail -40 run.out
    exit 1
  fi
  echo "  produced: $(ls dump.* | wc -l) dumps, restart present"
  cd "$ROOT"
}

run_stage 0 1.2 1.2 200000
run_stage 1 1.2 1.2 200000
run_stage 2 1.2 1.2 200000
run_stage 3 1.2 0.8 200000
run_stage 4 0.8 0.8 200000
run_stage 5 0.8 0.8 200000

echo "=== cascade complete ==="
ls -d equil_*/
