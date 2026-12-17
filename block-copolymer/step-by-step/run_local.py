"""Local LAMMPS cascade driver. Mirrors bcp_md/examples/launch/launch.py
without SLURM or DB integration."""

import argparse
import os
import shutil
import subprocess
import sys
import time


LMP = "/home2/smathur/.local/bin/lmp"
MPIRUN = "/usr/bin/mpirun"


SIM_LIST_SMOKE = [
    {"name": "equil_0", "T_start": 1.2, "T_end": 1.2, "steps": 100},
    {"name": "equil_1", "T_start": 1.2, "T_end": 1.0, "steps": 200},
    {"name": "equil_2", "T_start": 1.0, "T_end": 1.0, "steps": 100},
]

SIM_LIST_PRODUCTION = [
    {"name": "equil_0",          "T_start": 1.2, "T_end": 1.2, "steps": 10_000_000},
    {"name": "equil_1",          "T_start": 1.2, "T_end": 1.2, "steps": 10_000_000},
    {"name": "equil_2",          "T_start": 1.2, "T_end": 1.2, "steps": 10_000_000},
    {"name": "equil_3",          "T_start": 1.2, "T_end": 1.2, "steps": 10_000_000},
    {"name": "equil_3_quench_0", "T_start": 0.8, "T_end": 0.8, "steps": 10_000_000},
]


def _restart_basename(prev_name):
    # restart files are written as restart_equil_<sim_index>; the driver passes
    # sim_index = the loop index, so the filename matches the previous loop's index.
    # We just look up whatever restart file the previous stage produced.
    return None  # placeholder; actual filename derived from sim_index in run()


def run(out_dir, data_filename, sim_list, ranks, lmp_path=LMP, mpirun_path=MPIRUN):
    out_dir = os.path.abspath(out_dir)
    if not os.path.isfile(os.path.join(out_dir, "in.equil.txt")):
        sys.exit(f"in.equil.txt not found in {out_dir}")
    if not os.path.isfile(os.path.join(out_dir, data_filename)):
        sys.exit(f"data file {data_filename} not found in {out_dir}")

    cwd_before = os.getcwd()
    os.chdir(out_dir)

    try:
        for seq_ind, stage in enumerate(sim_list):
            stage_dir = stage["name"]
            os.makedirs(stage_dir, exist_ok=True)
            os.chdir(stage_dir)

            shutil.copy("../in.equil.txt", ".")
            if seq_ind == 0:
                shutil.copy(f"../{data_filename}", ".")
            else:
                prev_dir = sim_list[seq_ind - 1]["name"]
                prev_restart = f"restart_equil_{seq_ind - 1}"
                src = os.path.join("..", prev_dir, prev_restart)
                if not os.path.isfile(src):
                    sys.exit(f"missing restart from previous stage: {src}")
                shutil.copy(src, ".")

            cmd = [
                mpirun_path, "-np", str(ranks),
                lmp_path,
                "-in", "in.equil.txt",
                "-v", "sim", str(seq_ind),
                "-v", "T_start", str(stage["T_start"]),
                "-v", "T_end", str(stage["T_end"]),
                "-v", "steps", str(stage["steps"]),
            ]
            print(f"[stage {seq_ind}: {stage_dir}] {' '.join(cmd)}", flush=True)
            subprocess.run(cmd, check=True)

            expected_restart = f"restart_equil_{seq_ind}"
            t0 = time.time()
            while not os.path.exists(expected_restart):
                if time.time() - t0 > 60:
                    sys.exit(f"stage {seq_ind} finished but {expected_restart} not produced")
                time.sleep(2)

            os.chdir("..")
    finally:
        os.chdir(cwd_before)

    print("Cascade complete.")


def _parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("data_filename")
    p.add_argument("--mode", choices=("smoke", "production"), default="smoke")
    p.add_argument("--ranks", type=int, default=16)
    p.add_argument("--steps-override", type=int, default=None)
    p.add_argument("--out-dir", default=".")
    p.add_argument("--lmp", default=LMP)
    p.add_argument("--mpirun", default=MPIRUN)
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    sim_list = (SIM_LIST_PRODUCTION if args.mode == "production" else SIM_LIST_SMOKE)
    if args.steps_override is not None:
        sim_list = [dict(s, steps=args.steps_override) for s in sim_list]
    run(args.out_dir, args.data_filename, sim_list, ranks=args.ranks,
        lmp_path=args.lmp, mpirun_path=args.mpirun)
