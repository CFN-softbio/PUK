---
name: run-lammps-cascade
description: Execute a LAMMPS equilibration cascade on this machine, given an in.equil.txt and an initial data_*.txt file. Two modes: smoke (toolchain test, ~10 sec) and production (4 equil stages at T=1.2 plus 1 quench at T=0.8, all 10^7 steps, ~1-2 days wall time). Use whenever a new BCP run needs to actually be launched — when the user asks to "run the simulation", "launch the cascade", "kick off a production run", "kick off a smoke test", "include the quench", or whenever Claude is mid-task and needs to produce trajectory data after generating input scripts. Stages directories, copies inputs, chains restart files between stages, and invokes mpirun + the local lmp binary. Does not generate input scripts or initial data files (use generate-lammps-input-script and fetch-bcp-canonical for those); does not submit to a scheduler (this host has no SLURM); does not analyze trajectories afterwards (use visualize-bcp-simulation or write ad-hoc analysis).
---

# run-lammps-cascade

Drive a multi-stage LAMMPS equilibration cascade on this single-host workstation. Wraps `mpirun + lmp` with the same per-stage staging logic the corpus's `bcp_md/examples/launch/launch.py` uses, minus the SLURM submission and the SQLite DB integration.

## When to use

- After `generate-lammps-input-script` has produced `in.equil.txt`.
- When the user has a `data_*.txt` initial config and wants to kick off the cascade.
- For smoke tests (small step counts) before a long production run.
- For production runs (10^7 steps per stage; many hours of wall time).

Do NOT use for:
- Submitting jobs to a SLURM cluster — this host has no scheduler. The corpus `job.sh` patterns don't apply.
- Generating `in.equil.txt` — that's `generate-lammps-input-script`'s job.
- Generating `data_*.txt` from scratch — needs the C++ random-walk extension; out of scope. Reuse one of the canned `bcp_md/examples/ingredients/data_pure_{1,2,3}.txt` files instead (see "Picking a data file" below).
- The autonomous active-learning loop (`run_autonomous.py`'s `sbatch ...` pattern). Different skill, different host assumptions.

## Inputs the caller must supply

- `out_dir` — absolute path of the run's root directory (will contain `equil_0/`, `equil_1/`, …). Must already contain `in.equil.txt` and a data file.
- `data_filename` — basename of the data file inside `out_dir`. Must match the `read_data` line at the top of `in.equil.txt`. Default `data_pure_X.txt`.

Optional:
- `mode` — either `smoke` (default) or `production`. Smoke uses a 3-stage example schedule (~400 steps total, ~10 sec wall time) for verifying the toolchain. Production runs the full 5-stage cascade.
- `ranks` — MPI rank count. Default 16. This host has 32 cores (AMD EPYC 9124, 2 sockets × 16). 8–16 ranks is the sweet spot for ~42k-atom polymer melts; past 16 the communication overhead starts to dominate.
- `steps_override` — if set, replaces every stage's step count regardless of mode. Useful for short tests of the production schedule (e.g. `--mode production --steps-override 10000`).

## Cascade modes

### Smoke mode (default)

A 3-stage example schedule, very short, for testing that the LAMMPS toolchain is set up correctly:

```python
[{'name':'equil_0', 'T_start':1.2, 'T_end':1.2, 'steps':100},
 {'name':'equil_1', 'T_start':1.2, 'T_end':1.0, 'steps':200},
 {'name':'equil_2', 'T_start':1.0, 'T_end':1.0, 'steps':100}]
```

Runs in ~10 seconds at 8 ranks. Output is not scientifically meaningful — the morphology has no time to form.

### Production mode

A 5-stage cascade matching the schedule used in the published phasemap study:

```python
[{'name':'equil_0',          'T_start':1.2, 'T_end':1.2, 'steps':10_000_000},
 {'name':'equil_1',          'T_start':1.2, 'T_end':1.2, 'steps':10_000_000},
 {'name':'equil_2',          'T_start':1.2, 'T_end':1.2, 'steps':10_000_000},
 {'name':'equil_3',          'T_start':1.2, 'T_end':1.2, 'steps':10_000_000},
 {'name':'equil_3_quench_0', 'T_start':0.8, 'T_end':0.8, 'steps':10_000_000}]
```

Notes on the production schedule:
- All four equil stages run at constant T=1.2. There is no cooling ramp inside the equil cascade.
- The quench is a sudden drop to T=0.8 (`T_start = T_end = 0.8`), then a long anneal at the cold temperature.
- The fifth stage's directory is `equil_3_quench_0/`, matching the corpus convention.
- Each stage runs 10^7 steps; total wall time at 16 ranks is roughly 1-2 days for the full cascade.

## Prerequisites (verify at start)

```bash
command -v /home2/smathur/.local/bin/lmp     # → exists, v22 Jul 2025
command -v /usr/bin/mpirun                    # → OpenMPI 4.1.2 (system)
test -f $out_dir/in.equil.txt
test -f $out_dir/$data_filename
```

If `lmp` isn't where this skill expects it, check:
```bash
which lmp
ls -la /home2/smathur/.local/bin/lmp /home2/smathur/bin/lmp /usr/local/bin/lmp 2>/dev/null
```
Use whichever is most recent; pass via `--lmp` to the wrapper.

**Important:** use `/usr/bin/mpirun` (system OpenMPI), not `~/ENTER/bin/mpirun` (conda OpenMPI). The local `lmp` binary is dynamically linked against `libmpi.so.40` from `/lib/x86_64-linux-gnu/`, which is the system one. Mixing conda's MPI with a system-MPI-linked `lmp` causes either subtle crashes or runtime warnings about CMA support.

## How it works

The skill is a thin wrapper. Reference implementation: `run_local.py` at the project root. Per-stage logic mirrors `bcp_md/examples/launch/launch.py`:

```python
for seq_ind in range(len(sim_list)):
    os.makedirs(f"equil_{seq_ind}", exist_ok=True)
    os.chdir(f"equil_{seq_ind}")
    shutil.copy(f"../in.equil.txt", ".")
    if seq_ind == 0:
        shutil.copy(f"../{data_filename}", ".")
    else:
        shutil.copy(f"../equil_{seq_ind-1}/restart_equil_{seq_ind-1}", ".")

    subprocess.run([
        "/usr/bin/mpirun", "-np", str(ranks),
        "/home2/smathur/.local/bin/lmp",
        "-in", "in.equil.txt",
        "-v", "sim", str(seq_ind),
        "-v", "T_start", str(T_start),
        "-v", "T_end", str(T_end),
        "-v", "steps", str(steps),
    ], check=True)

    while not os.path.exists(f"restart_equil_{seq_ind}"):
        time.sleep(2)

    os.chdir("..")
```

Three things to know:
1. **The same `in.equil.txt` is copied into every stage's directory.** Per-stage behavior comes entirely from the `-v sim N -v T_start ... -v T_end ... -v steps ...` overrides on the LAMMPS command line. The script's `if "${sim} == 0" then read_data ... else read_restart ...` block decides whether to load the data file or a restart from the previous stage.
2. **The driver blocks on each stage** (`subprocess.run(..., check=True)` waits for LAMMPS to exit; the `while not os.path.exists` loop is defensive against filesystem flush latency).
3. **Outputs land in the per-stage directory:** `dump.<sim>.<timestep>`, `data_equil_<sim>`, `restart_equil_<sim>`, `log.lammps`, `balancing`.

## CLI usage

Smoke test (default mode, ~10 seconds at 8 ranks):
```bash
cd $out_dir
python /path/to/run_local.py data_pure_X.txt --ranks 8
```

Production cascade (5 stages × 10^7 steps; ~1-2 days at 16 ranks):
```bash
cd $out_dir
python /path/to/run_local.py data_pure_X.txt --mode production --ranks 16
```

Short test of the production schedule (5 stages × 1000 steps; ~1 minute):
```bash
python /path/to/run_local.py data_pure_X.txt --mode production --steps-override 1000 --ranks 8
```

## Picking a data file

Out of scope for this skill — staging the right initial configuration is `fetch-bcp-canonical`'s job (or `relabel-bcp-canonical` for fA values not in the canonical table). Invoke those skills first; they leave a `data_*.txt` in `out_dir` ready to be consumed.

## Estimating runtime

From a smoke test on this host: 8 ranks × ~42k atoms × 1000 steps = 3 seconds. Linear extrapolation:

| Configuration | Wall time |
|---|---|
| Smoke mode (3 stages × ~100 steps, 8 ranks) | ~10 seconds total |
| Production stage (10^7 steps, 8 ranks) | ~8 hours per stage |
| Production stage (10^7 steps, 16 ranks) | ~4-5 hours per stage |
| Full production cascade (5 stages × 10^7 steps, 16 ranks) | **~1-2 days** total |

Benchmark `--mode production --steps-override 10000 --ranks <N>` for various N before committing to a multi-day run.

## Benchmarking before committing

For a long run, time 10,000 steps at np=4, 8, 16, 32 first:
```bash
for N in 4 8 16 32; do
  rm -rf equil_0
  /usr/bin/time -v python /path/to/run_local.py data_pure_X.txt --ranks $N --steps-override 10000 2>&1 | grep -E "Elapsed|Maximum"
done
```
Pick the smallest `np` whose wall time is within 10% of the optimum, to leave headroom for other work.

## Failure modes

| Symptom | Diagnosis | Fix |
|---|---|---|
| `data_pure_X.txt: No such file` | `data_filename` doesn't match what's in `in.equil.txt` line 29 | Check `grep read_data in.equil.txt`; rename file or regenerate script with correct `--data-filename` |
| `WARNING: Linux kernel CMA support was requested but not available` | Mixed conda/system MPI | Use `/usr/bin/mpirun`, not `~/ENTER/bin/mpirun` |
| `Authorization required, but no authorization protocol specified` | Cosmetic; X11 missing in headless | Ignore — LAMMPS doesn't need X |
| LAMMPS exits cleanly but `restart_equil_N` not created | Out-of-memory, segfault | Check `log.lammps` for the actual error |
| First stage finishes but stage 1 hangs | `restart_equil_0` not in expected location | Verify driver's `os.chdir` is back to the parent before next stage; check that `equil_0/restart_equil_0` exists |
| `pair_coeff` errors at startup | Components dict / atom-type mismatch between `in.equil.txt` and data file | Regenerate `in.equil.txt` to match the data file's atom types |

## What this skill produces

For a production cascade starting from `data_pure_X.txt`:

```
out_dir/
├── data_pure_X.txt
├── in.equil.txt
├── equil_0/                     # T=1.2, 10^7 steps
│   ├── data_pure_X.txt          # staged copy (stage 0 only)
│   ├── in.equil.txt             # staged copy
│   ├── data_equil_0             # final-state data file
│   ├── restart_equil_0          # binary restart for next stage
│   ├── dump.0.<timestep>        # trajectory frames (one per 10^4 steps)
│   ├── log.lammps
│   └── balancing
├── equil_1/                     # T=1.2, 10^7 steps
│   ├── in.equil.txt
│   ├── restart_equil_0          # staged from equil_0
│   ├── data_equil_1
│   ├── restart_equil_1
│   └── …
├── equil_2/                     # T=1.2, 10^7 steps
├── equil_3/                     # T=1.2, 10^7 steps
└── equil_3_quench_0/            # T=0.8, 10^7 steps
    ├── in.equil.txt
    ├── restart_equil_3          # staged from equil_3
    ├── data_equil_4
    ├── restart_equil_4
    ├── dump.4.<timestep>
    └── …
```

Smoke mode produces just `equil_0/`, `equil_1/`, `equil_2/` (no quench).

## What this skill does NOT do

- Generate `in.equil.txt` — use `generate-lammps-input-script`.
- Generate `data_*.txt` from scratch — use `fetch-bcp-canonical` (or `relabel-bcp-canonical` for fA values not in the canonical table).
- SLURM submission — there is no scheduler on this host. For cluster runs, adapt `data6/.../job.sh` separately.
- Trajectory analysis — separate workflow.
- Resume / restart from a partial cascade — driver always starts from stage 0. Manually delete completed stage directories before re-running, or edit `SIM_LIST_*` in `run_local.py` to skip them.
- Custom thermal schedules — the two modes (smoke, production) are hardcoded. For non-standard schedules edit `SIM_LIST_PRODUCTION` in `run_local.py`.

## Hardware reference (this machine)

- **CPUs:** 32 cores (AMD EPYC 9124, 2× 16-core sockets, 1 thread/core).
- **RAM:** 1 TB (983 GB free).
- **GPUs:** 2× NVIDIA H100 NVL — present but not used by the local `lmp` build (no Kokkos/CUDA accelerators). CPU-only.
- **MPI:** OpenMPI 4.1.2 (system, `/usr/bin/mpirun`) or 4.1.6 (conda; don't use).
- **Scheduler:** none. SLURM not installed.

## Related skills

- `generate-lammps-input-script` — produces the `in.equil.txt` consumed here.
- `visualize-bcp-simulation` — renders `dump.*` frames produced by this skill.

Together these three cover the full lifecycle: generate input → run cascade → visualize results.

## Reference files

- `run_local.py` — the wrapper this skill invokes. Project root.
- `downloads/home/suwonbae/Documents/bcp_md/examples/launch/launch.py` — the corpus's reference cascade driver (sequential, no SLURM).
- `downloads/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_{1,2,3}.txt` — canned starting configurations.
- `downloads/data6/phasemap/suggestions/131/job.sh` — what cluster jobs look like (not used here, kept for reference).
