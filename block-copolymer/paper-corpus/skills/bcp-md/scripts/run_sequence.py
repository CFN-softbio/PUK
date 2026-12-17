#!/usr/bin/env python3
"""
Local analogue of corpus's bcp_md/examples/launch/launch.py — runs equil_0…equil_N
sequentially with mpirun, hopping restart files between stages. No SLURM, no
sqlite registration. The default sequence reproduces the paper's thermal protocol:

  equil_0..3: T=1.2, 10M steps each (cumulative 24M = 240,000 τ)
  equil_4   : T=1.2 → 0.8 quench, 5M steps
  equil_5   : T=0.8, 10M steps (60,000 τ)

Usage:
  run_sequence.py --root /path/to/fA_50/alpha_0/Gamma_0.5/s_1 \\
                  --data data_pure_2.txt --alpha 0 --Gamma 0.5 \\
                  --template templates/in.equil.txt --np 16

The data file should already be in --root. The script:
1. Patches alpha/Gamma in a copy of the template.
2. For each stage: makes equil_N/, copies the input script and (for equil_0) the
   data file, or (for equil_N>0) the prior restart_equil_{N-1}; then runs
   mpirun -np <NP> <LMP> -in in.equil.txt -v sim N -v T_start ... -v T_end ... -v steps ...
3. Stops if a stage fails to produce its restart_equil_N file.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


DEFAULT_SEQUENCE = [
    {"T_start": 1.2, "T_end": 1.2, "steps": 10000000},
    {"T_start": 1.2, "T_end": 1.2, "steps": 10000000},
    {"T_start": 1.2, "T_end": 1.2, "steps": 10000000},
    {"T_start": 1.2, "T_end": 1.2, "steps": 10000000},
    {"T_start": 1.2, "T_end": 0.8, "steps": 5000000},
    {"T_start": 0.8, "T_end": 0.8, "steps": 10000000},
]


def patch_template(template_path: Path, out_path: Path, alpha: float, Gamma: float, eps_AB: float, data_file: str):
    edit = Path(__file__).resolve().parent / "edit_in_equil.py"
    cmd = [sys.executable, str(edit),
           "--in", str(template_path), "--out", str(out_path),
           "--alpha", str(alpha), "--Gamma", str(Gamma),
           "--epsilon-AB", str(eps_AB), "--data", data_file]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--data", required=True, help="basename of data file (already in --root)")
    ap.add_argument("--alpha", type=float, required=True)
    ap.add_argument("--Gamma", type=float, required=True)
    ap.add_argument("--epsilon-AB", type=float, default=0.5)
    ap.add_argument("--template", type=Path, default=Path(__file__).resolve().parent.parent / "templates" / "in.equil.txt")
    ap.add_argument("--np", type=int, default=16)
    ap.add_argument("--lmp", default=os.environ.get("LMP", "lmp_mpi"))
    ap.add_argument("--stages", type=int, default=len(DEFAULT_SEQUENCE), help="how many equil_N stages to run")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    args.root.mkdir(parents=True, exist_ok=True)
    if not (args.root / args.data).exists():
        sys.exit(f"data file {args.root / args.data} missing")

    # Build the patched input script in args.root (single copy, parameterised by -v sim N at runtime)
    in_path = args.root / "in.equil.txt"
    patch_template(args.template, in_path, args.alpha, args.Gamma, args.epsilon_AB, args.data)
    print(f"patched template -> {in_path}")

    sequence = DEFAULT_SEQUENCE[: args.stages]

    for n, stage in enumerate(sequence):
        stage_dir = args.root / f"equil_{n}"
        stage_dir.mkdir(exist_ok=True)
        shutil.copy(in_path, stage_dir / "in.equil.txt")
        if n == 0:
            shutil.copy(args.root / args.data, stage_dir / args.data)
        else:
            prev = args.root / f"equil_{n-1}" / f"restart_equil_{n-1}"
            if not prev.exists():
                sys.exit(f"missing prior restart {prev}; stop")
            shutil.copy(prev, stage_dir / f"restart_equil_{n-1}")

        cmd = ["mpirun", "-np", str(args.np), args.lmp,
               "-in", "in.equil.txt",
               "-v", "sim", str(n),
               "-v", "T_start", str(stage["T_start"]),
               "-v", "T_end", str(stage["T_end"]),
               "-v", "steps", str(stage["steps"])]
        print(f"\n[stage {n}] {' '.join(cmd)}\n  cwd={stage_dir}")
        if args.dry_run:
            continue
        rc = subprocess.run(cmd, cwd=stage_dir).returncode
        produced = stage_dir / f"restart_equil_{n}"
        if rc != 0 or not produced.exists():
            sys.exit(f"stage {n} failed (rc={rc}, restart present={produced.exists()})")

    print("\nall stages complete.")


if __name__ == "__main__":
    main()
