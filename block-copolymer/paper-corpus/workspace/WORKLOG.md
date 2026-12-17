# Worklog

## Goal
Extract reproducible procedural knowledge from the corpus and paper so a future Claude session can:
1. Set up a new BCP thin-film simulation matching the researcher's conventions.
2. Launch it locally (corpus uses SLURM; we adapt to mpirun/lmp).
3. Run the same analysis pipeline (vertical fraction, density profiles, MSD, Iq, l₀, fractional area).
4. Render snapshots the same way (POV-Ray, VMD).

## Paper anchor — Bae, Noack, Yager, *Nanoscale* 15, 6901 (2023)
Coarse-grained Kremer-Grest A-b-B chains. N=20, 1800 chains, hex substrate of 5928 beads. Box 57×57×90σ. NVT 1.2→0.8 ε/kB. Sweeps fA × α × Γ; 359 runs selected by GP-cam; metric is vertical fraction fv.

## Findings (in order of discovery)

### 1. The bcp_md package is the canonical toolkit
- `model/lmp.py`: `Data` (read/write/probe LAMMPS data files; `tailor` for fA/types), `Layer` (compose layers, add hex substrate via `add_substrate`, support `/` operator for AonB stacking), `Script` (build the parameterised input script — produces exactly the `in.equil.txt` used in `examples/launch/`).
- `analysis/test.py` (despite the name, it's the main module): `Dump` (single-frame analyses: density, pattern/l₀ via 2D-FFT, localfraction, perobject), `DumpProgress` (over a sequence of stages: density, localfraction, orientation, alignment, S+phi, lambda, objsize), `Thermo` (log readers).
- `tools/db.py`: `Sqldb` wraps `BCP_MD.db`; `parse_log`/`parse_path` extract α, Γ, ε_AB, T, steps from log files and directory names.
- C++ extension `rw.cpython-38…so` for self-avoiding random walk generation of new starting configs (used by `Data.generate`).

### 2. Two LAMMPS input scripts coexist in the corpus
- `bcp_md/examples/launch/in.equil.txt` — the **clean, sequenced** template. Reads `data_pure_2.txt` if `${sim}==0` else `restart_equil_${sim-1}`. Variables `sim`, `T_start`, `T_end`, `steps`, `alpha`, `Gamma`, `epsilon_AB` are settable from the command line. Matches `Script.save()` output verbatim.
- `autonomous/lammps_python/in.phasemap` — **GP-loop-time** template. Always reads `restart_preequil`, fixed `run 10000000`. Used by the autonomous driver.

Use the first for sequenced equil_0…equil_N protocols; the second for one-shot points off a pre-equilibrated restart.

### 3. The α convention differs between paper and storage
Paper text quotes physical α (typically ~0.01). The corpus directory tree (`alpha_<x>/`) and the input scripts use **α × 100** (i.e. `alpha_-0.5` ⇔ paper α=−0.005). The script's `epsilon_AA equal "1.00 + v_alpha/100"` divides it back. Confirmed from `/data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1/equil_0/log.lammps` showing `variable alpha equal -0.5` ⇒ `epsilon_AA = 0.995`.

### 4. Default thermal protocol
- equil_0…equil_3: T=1.2 ε/kB, 10M steps each (cumulative 40M × 0.006 = 240,000 τ — paper §4.3).
- equil_quench: 1.2 → 0.8 ramp.
- equil_4+: T=0.8, 10M steps (60,000 τ at 0.8).
- The corpus often goes further (equil_6, equil_20+) for thicker thermal histories or longer relaxations.

### 5. Vertical-fraction metric (paper's primary observable)
Implemented in `autonomous/Autonomous/digit.py:TRJ2FFT.TRJ2fractionalarea`:
1. Histogram polymer beads in z; fit a sigmoid to find film thickness h.
2. Slice the film into a 2σ-thick "core" near z=h/2 and the rest as "shell".
3. Project A-bead positions onto xy in each slice → binary maps.
4. fv = #(core ∧ shell) / (Lx Ly) / fA.

Saved per-leaf as `equil_N_quench_0/results/fractional_area.txt` (one float). 312 such directories in the corpus.

### 6. The autonomous driver
- `autonomous/base/zmq_server.py` is a state machine with a ZMQ socket. States: `decision` → `decision launched` → `decision made` → `submitted equil_0 simulation` → loop.
- `autonomous/base/decision/run_decision_.py` is the actual GP step: reads `(alpha, Gamma, fA, fv)` from `ae_md_phasemap.db`, builds a `gpcam.GPOptimizer(3, 1, 1, ...)` with kernel `symmetric_kernel3` enforcing `M(fA,α,Γ)=M(1−fA,−α,1−Γ)` symmetry, asks for next point by maximizing posterior covariance.
- A pile of zero-fv anchor points is hand-coded into the Python — they pin the model at known boundary conditions.
- `paper4/run.py` is a different (4D) GP for a follow-on study (h1, h2, t_anneal, Preanneal — not the paper's 3D space).

### 7. Visualization
- VMD: `single.tcl` for top/bottom/side TGAs; `single_side.tcl` for cross-sections; `perspective.tcl` for paper-cover-style 3D; `movie_*.tcl` for time evolutions, cutting planes, rotations. All renders use Tachyon Internal, orthographic, white background. Color palette: type 1 yellow, type 2 purple, types 3/4 gray (substrate); for blends, types 3/4 are green/magenta2.
- POV-Ray: `lmp2pov.py` extracts a single chain (default `mol_id=1500`) from a dump file and writes `mol.pov`; `render_mol.pov` includes it with full lighting/camera setup. Used for paper cover.

### 8. The SQLite registry
`BCP_MD.db` (in `bcp_md/examples/`) has 11 tables: `chains`, `layers`, `films`, `film_info`, `sims`, `sim_dynamics`, `sim_parameters`, `presims`, `presim_dynamics`, `presim_parameters`, `substrates`. 781 sims registered. `sims.path` is the leaf directory; the `sim_id` file in each leaf joins back. Verified: leaf `s_1/sim_id` contains `672`, `sims.sim_id=672` has `path = /data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1`.

## Deliverables

1. **`skills/bcp-md/SKILL.md`** — long-form skill with decision tree, value tables, common pitfalls. Triggers on "reproduce a phasemap point", "compute vertical fraction", etc.
2. **`skills/bcp-md/templates/in.equil.txt`** — canonical phasemap LAMMPS input, verbatim from `bcp_md/examples/launch/in.equil.txt`.
3. **`skills/bcp-md/templates/job_local.sh`** — local mpirun wrapper.
4. **`skills/bcp-md/scripts/edit_in_equil.py`** — patches alpha/Gamma/data file into a copy of the template. Tested.
5. **`skills/bcp-md/scripts/run_sequence.py`** — local replacement for `examples/launch/launch.py`; iterates equil_0..N with the paper protocol. No DB writes.
6. **`skills/bcp-md/scripts/compute_fv.py`** — standalone fv computer, extracted from `digit.TRJ2FFT.TRJ2fractionalarea`. Reads dumps from a leaf, writes `results/fractional_area.txt`.
7. **`skills/bcp-md/scripts/requirements.txt`** — numpy, scipy, lmfit, matplotlib.
8. **`REPRODUCTION.md`** — quick-start playbook tying it all together.

## Choices made (and why)

- **Reused over re-implemented** wherever the corpus already has the function:
  - `in.equil.txt` is copied verbatim; `edit_in_equil.py` just patches scalar variables.
  - The fv math in `compute_fv.py` is a literal port from `digit.py:TRJ2fractionalarea` (preserves the same `bins=np.linspace(0,15,36)`, sigmoid fit, h/2 slice cut). The corpus implementation is a class wired to ZMQ/sqlite; the standalone strips that.
- **Did not** wrap `Dump.compute_density` / `compute_pattern` / `compute_perobject` — they're already callable from the bcp_md package; the better path is for a future Claude to install bcp_md and use its notebooks. Documented this in SKILL.md §C.
- **Did not** vendor the C++ `rw` extension — its job is initial-config generation, which the researcher only does occasionally (paper used 3 fixed `data_pure_*.txt`). Documented as a non-reproducible step that can be sidestepped.
- **Did not** reproduce the GP-cam autonomous loop — it requires `gpcam` and `dask.distributed` and is not needed to reproduce a single paper data point. Documented in SKILL.md §C / REPRODUCTION.md.
- **Did not** reimplement VMD/POV-Ray scripts — they're TCL/POV files and are downloaded as-is; the SKILL points to them.

## Verification done
- `edit_in_equil.py` patches alpha/Gamma/epsilon_AB and `read_data` correctly (tested on a copy of the template).
- The phasemap leaf log confirms the input-script convention (alpha × 100, the ε formulae, atom types, box dims).
- BCP_MD.db schema confirmed via sqlite3; `sim_id=672` ↔ `s_1` leaf path verified.
- All Python scripts pass `ast.parse` syntax check.
- `compute_fv.py` not run end-to-end (no LAMMPS dump locally; would need to download a dump or run a fresh sim).

## What I'd do next if continuing
1. Smoke-test `compute_fv.py` against a downloaded dump from a leaf with a known `fractional_area.txt` (e.g. value 0.4678 at `/data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1/equil_3_quench_0/`). Tolerance ~5%.
2. Write `compute_density.py` and `compute_l0.py` as standalone analogues of the bcp_md.analysis methods, in case the user can't install bcp_md.
3. Pull a couple of `examples/lmp_model_example_*.ipynb` examples into a `walkthroughs/` dir so a user trying to generate a fresh data file has a working reference.
