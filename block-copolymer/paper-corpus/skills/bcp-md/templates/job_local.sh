#!/bin/bash
# Local-host analogue of the corpus's examples/launch/job.sh (which uses SLURM).
# Usage: ./job_local.sh <input_script> <sim_index> <T_start> <T_end> <steps> [np]
# Example: ./job_local.sh in.equil.txt 0 1.2 1.2 10000000 16

set -euo pipefail
INPUT=${1:-in.equil.txt}
SIM=${2:-0}
T_START=${3:-1.2}
T_END=${4:-1.2}
STEPS=${5:-10000000}
NP=${6:-16}
LMP=${LMP:-lmp_mpi}

mpirun -np "$NP" "$LMP" -in "$INPUT" \
    -v sim "$SIM" -v T_start "$T_START" -v T_end "$T_END" -v steps "$STEPS"
