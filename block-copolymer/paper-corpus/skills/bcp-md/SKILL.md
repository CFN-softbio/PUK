---
name: bcp-md
description: Reproduce the BCP thin-film MD workflow used in Bae-Noack-Yager 2023 (Nanoscale 15, 6901) — set up a coarse-grained Kremer-Grest BCP film simulation in LAMMPS at a specific (fA, α, Γ) point, run it locally with mpirun/lmp, run the canonical analyses (vertical fraction, density profiles, l₀/Iq, MSD, per-object), and render snapshots with VMD or POV-Ray. Triggers when the user wants to "reproduce a phasemap point", "run a new BCP simulation", "compute vertical fraction", "render a BCP snapshot", or asks about the corpus convention for fA/alpha/Gamma/equil_N.
---

# BCP thin-film MD reproduction skill

## Scope

The corpus is one researcher's working environment for coarse-grained BCP thin-film MD (paper: Bae, Noack, Yager — *Nanoscale* **15**, 6901, 2023). All conventions in this skill are extracted from `/home/suwonbae/Documents/bcp_md/`, `/home/suwonbae/Documents/autonomous/`, `/home/suwonbae/Documents/{povrayscripts,vmdscripts}/`, and inspected leaf data under `/data6/phasemap/`. Files referenced by `corpus:/path` live on the Dropbox in `paths.txt`; download with `dropbox_download.py`. Files referenced by `local:scripts/...` ship with this skill.

## Mental model

Each simulation point is a tuple **(fA, α, Γ, seed)**. The hierarchy in storage:

```
fA_<pct>/alpha_<x>/Gamma_<x>/s_<N>/
  equil_0/   ← reads data file (initial config), writes restart_equil_0
  equil_1/   ← reads restart_equil_0, writes restart_equil_1
  ...
  equil_N_quench_0/        ← optional cool-down stage (T_start≠T_end)
  equil_N_quench_0/results ← post-processing artifacts (fractional_area.txt, Iq.png, l0.txt, n_cyl.txt)
  sim_id                    ← provenance (joins to BCP_MD.db row)
```

**The relationship to paper variables:**
- `fA` — block-A fraction. Paper sweeps 5/20=0.25 → 10/20=0.50 (increment 1/20).
- `alpha` — surface-tension disparity. εAA=(1+α)ε, εBB=(1-α)ε. **The corpus stores α multiplied by 100** (i.e. `alpha_-0.5/` means physical α=−0.005). Verify by reading `log.lammps`: `variable alpha equal -0.5`, then `epsilon_AA equal "1.00 + v_alpha/100"` ⇒ εAA = 0.995. So `alpha_<x>` directories carry `x = 100·α_paper`.
- `Gamma` — substrate selectivity. εSA=(1−Γ)εAB+ΓεAA, εSB=ΓεAB+(1−Γ)εBB. Stored at face value (e.g. `Gamma_0.325`).
- `s_<N>` — replica seed (typically s_1…s_5).
- `equil_N` — sequential equilibration stage. Each stage runs 10⁶–10⁷ τ; restarts chain so longer thermal histories are built up by stacking stages.

**Box, atom counts, types** (paper Methods, confirmed in `data_pure_2.txt` and any phasemap log):
- Box: Lx=Ly=57σ, Lz=90σ, periodic in xy, fixed-fluxes (`p p f`) in z.
- 1800 BCP chains × N=20 = 36,000 polymer beads.
- Substrate: hex-packed 5928 immobile beads, 2 types (3 and 4) used as "S" with random A/B-preferring assignment.
- Total 41,928 atoms, 34,200 bonds (3 bond types: AA, AB, BB).
- LJ ε,σ,τ units; cutoff 2.5σ for non-bonded LJ; FENE bonded with r0=1.5, k=30.
- Thermostat: Nose–Hoover NVT, T_damp=10.0, timestep=0.006τ.

**Default thermal protocol** (paper §4.3, also `bcp_md/examples/run.py`):
1. T=1.2 ε/kB for ≥240,000 τ (40 M steps × 0.006 = 240,000 τ — i.e. 4×10⁷ steps).
2. T=0.8 ε/kB for ≥60,000 τ (10 M steps).
   In the equil_N convention, this is typically split: equil_0…equil_3 at T=1.2, then equil_quench at 1.2→0.8 ramp, then equil_4… at 0.8.

## Decision tree — when to use which corpus tool

| Need to … | Use |
|---|---|
| Generate a fresh starting `data.txt` (pure or blend, with substrate) | `bcp_md/model/lmp.py` Data + Layer (see §A) |
| Edit fA / bond types of an existing data file | `Data.tailor()` in `lmp.py` |
| Write a parameterised LAMMPS input script | `bcp_md/model/lmp.py` Script class (see §A) — produces the same template as `examples/launch/in.equil.txt` |
| Sequence multiple equil stages | adapt `bcp_md/examples/launch/launch.py` (clones data → equil_0 → restart → equil_1 …) |
| Compute fv (paper Fig 2/3) | `Autonomous.digit.TRJ2FFT.TRJ2fractionalarea` (see §C) |
| Compute density profile through z | `bcp_md.analysis.Dump.compute_density` (notebook: `plot_density_1.ipynb`) |
| Compute l₀ via 2D-FFT of top-view | `bcp_md.analysis.Dump.compute_pattern` (notebook: `compute_L0_1.ipynb`) |
| Per-chain enrichment near interfaces (Fig 5b,d) | `Dump.compute_perobject` (notebook: `compute_perobject.ipynb`) |
| Local fraction map (paper ESI S2) | `Dump.compute_localfraction` (notebook: `compute_localfraction.ipynb`) |
| Plot thermo log | `Thermo` class + `plot_thermo.ipynb` |
| Drive an autonomous GP-cam loop | `autonomous/base/decision/run_decision_.py` + `gpcam.GPOptimizer` |
| Render VMD snapshot/movie | `vmdscripts/single.tcl` etc. (see §D) |
| POV-Ray molecular render | `povrayscripts/lmp2pov.py` + `render_mol.pov` (see §D) |

## §A — Build a starting data file and input script (without re-implementing)

The researcher's pipeline starts from a pre-generated **bulk-disordered** film already adhered to a substrate. Three of these ship in `corpus:/home/suwonbae/Documents/bcp_md/examples/ingredients/`:

- `data_pure_1.txt` — fA=0.25, 2400 chains, no substrate (you'd add one with `Layer.add_substrate`)
- `data_pure_2.txt` — fA=0.50, 1800 chains + substrate already present (this is the **paper's reference file**, used in `examples/launch/`)
- `data_pure_3.txt` — alternate fA setup

Download it once:
```bash
export $(grep DROPBOX_TOKEN .env)
python dropbox_download.py "$(head -1 paths.txt)" --token "$DROPBOX_TOKEN" \
  --path /home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt -o downloads
```

For a different fA, use `Data.tailor()`:
```python
from bcp_md import model
data = model.Data("data_pure_2.txt")           # fA=0.5
data.tailor(0, f_A=0.35,                        # retarget block A fraction
            bond_types={'AA': 1, 'AB': 3, 'BB': 2})
data.write("data.txt")
```
**Caveat:** `tailor` only relabels bead types within existing molecules; it cannot change chain count or box size. Use a different `data_pure_*.txt` ingredient or generate one with `Layer.add_substrate` if you need a different chain population.

The input script template **`local:templates/in.equil.txt`** is the canonical phasemap script — it reads variables `sim`, `T_start`, `T_end`, `steps`, `alpha`, `epsilon_AB`, `Gamma` from the command line. **Do not modify in-place; copy and edit alpha, Gamma, steps, T_start/end.**

## §B — Launch on this host (mpirun/lmp adaptation)

The corpus uses SLURM (`examples/launch/job.sh` ⇒ `srun -n 144 lmp_mpi -in in.equil.txt -v sim $1 ...`). Locally, `autonomous/base/simulation/run_simulation.py` already shows the unprivileged form:

```bash
mpirun -np 16 lmp_mpi -in in.equil.txt -v sim 0 -v T_start 1.2 -v T_end 1.2 -v steps 10000000
```

Three concrete differences from the paper environment:
1. **`-np 16`** instead of 144 — match to local core count.
2. **No `srun`/SLURM** — run directly. For long sequences, use `local:scripts/run_sequence.py` which iterates over a `sim_list`, copies `restart_equil_{i-1}` into `equil_i/`, and shells out to mpirun.
3. **No DB writes** — the corpus's `launch.py` registers each run in `BCP_MD.db` (see `tools/db.py`). For local reproduction this is optional; `local:scripts/run_sequence.py` skips it.

`local:scripts/run_sequence.py` accepts `--alpha`, `--Gamma`, `--fA-data`, `--np`, `--lmp` and writes the standard `equil_0/…/equil_N/` tree.

**Verify your build first:** the corpus was built with LAMMPS 19Sep2019 / 29Oct2020 (`build_2020`). Any modern `lmp_mpi` with `MOLECULE` (FENE bonds) and `EXTRA-FIX` (wall/reflect) packages works. Quick sanity: `lmp_mpi -h | grep -i fene`.

## §C — Analysis pipeline (paper figure ↔ corpus tool)

| Paper figure | What it shows | Corpus tool | How to reproduce |
|---|---|---|---|
| Fig 1 left, Fig 3, Fig 4 | fv vs Γ at fixed α | `TRJ2FFT.TRJ2fractionalarea` (`autonomous/Autonomous/digit.py`) | one fv per sim; aggregate with GP regression on (fA, α, Γ) → fv |
| Fig 1 a/b, Fig 5 b/d | MD snapshot (perspective / cross-section) | `vmdscripts/single.tcl`, `single_side.tcl`, `perspective.tcl` | see §D |
| Fig 2 a–d | Tiled snapshots in (fA, α, Γ) | VMD batch → ImageMagick montage |
| Fig 5 a, c, Fig 6 b/c | Density vs z | `Dump.compute_density` (`bcp_md.analysis`) | `plot_density_1.ipynb` |
| ESI S2 | Local A/B fraction map | `Dump.compute_localfraction` | `compute_localfraction.ipynb` |
| Fig 5 b/d distortion analysis | per-object chain enrichment | `Dump.compute_perobject` | `compute_perobject.ipynb` |
| ESI S3 | GP posterior over fv | `gpcam.GPOptimizer` | `autonomous/base/decision/run_decision_.py` (uses `symmetric_kernel3` to enforce M(fA, α, Γ) = M(1−fA, −α, 1−Γ)) |

The **vertical fraction** is the key paper metric. Implementation summary (from `digit.TRJ2fractionalarea`):
1. Load 1–5 final dumps (e.g. `dump.9960000`…`dump.10000000`), polymer beads only (types 1,2).
2. Histogram beads in z, fit a sigmoid → film thickness h.
3. Slice the film around z = h/2: a 2σ-thick "core" and the rest as "shell".
4. Project onto xy (count_2D), threshold ≥1 ⇒ bead present, ⇒ binary maps `core` and `shell`.
5. fv = #(core ∧ shell) / (Lx·Ly·fA). Saved as `results/fractional_area.txt` (one float).

Wrapper script: `local:scripts/compute_fv.py` (a stripped-down callable replacement; takes a leaf path, writes `results/fractional_area.txt`).

The **l₀ / Iq pipeline** (Fig 2 c/d, ESI Fig S5):
- `Dump.compute_pattern(types=[1, 3])` ⇒ produces top-view image, applies 2D-FFT, radial average, fits Gaussian+line to first peak ⇒ l₀ in σ.

The **MSD** (corpus has many `equil_N/displ/msd.txt`):
- LAMMPS `compute msd` + post-processing isn't packaged in `bcp_md`; the corpus has a one-off `displ/` workflow per run. If a fresh MSD is needed, add `compute msd_id all msd` and `fix ave/time` to the input script.

## §D — Rendering

**VMD (preferred for paper-style snapshots).** The README at `vmdscripts/` is short:

| Goal | Script | Invocation |
|---|---|---|
| top + bottom + side TGAs | `single.tcl` | `vmd -dispdev text -e single.tcl -args 0 dump.10000000` (`0` = pure film, `1` = blend, `L`/`I` = special palettes) |
| side cross-section | `single_side.tcl` | as above |
| perspective view (Fig 1, paper cover) | `perspective.tcl` | as above |
| time-evolution movie | `movie_evol.tcl`, `movie_evol2.tcl` | iterates timesteps |
| moving cutting plane | `movie_cut.tcl`, `movie_grow.tcl` | exposes interior |
| z-rotation | `movie_zrotate.tcl` | for figure spinners |

Defaults: orthographic projection, white background, Tachyon internal renderer. Color palette: type 1 yellow, type 2 purple, types 3/4 gray (matches paper figures). For blends, types 3/4 = green/magenta2.

**POV-Ray (for high-res molecular renders, paper cover).** `povrayscripts/lmp2pov.py` extracts a single chain (`mol_id = 1500` by default) from a dump, writes `mol.pov` with sphere primitives, then runs `povray render_mol.pov` (uses lights, camera at zoom*<20,60,48>, look_at <0,0,0>, angle=10).

```bash
python lmp2pov.py dump.10000000
# produces mol.pov in cwd; render_mol.pov #include's it.
```

For a full-system render, see `povrayscripts/example/structure_vector-LAMMPS_3D.py` (writes `atoms.pov`, `molecules.pov`, `surface.pov`).

## §E — Provenance / database

`bcp_md/examples/BCP_MD.db` (sqlite, 11 tables) is the master registry. 781 sims, joined via `sims.path` → leaf directory. Notable joins:

- `sims.sim_id` ↔ contents of any `sim_id` file in the leaf (e.g. `/data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1/sim_id` contains `672` — that row's `path` is exactly that directory).
- `sim_parameters` carries `(e_AB, alpha, Gamma)` (note: alpha here is the **stored, paper-×100** convention — verify per-row against the leaf's `log.lammps` if uncertain).
- `sim_dynamics` carries the (T_start, T_end, steps) sequence.
- `chains` table indexes (N, fA) ⇒ chain_id, used by `tools/db.identify_chain`.

To work with the DB: `corpus:/home/suwonbae/Documents/bcp_md/examples/explore_db.ipynb` is the canonical reader. `bcp_md.tools.Sqldb.report_sim(sim_id)` prints the thermal protocol and saves `sim_id_<N>_dynamics.png`.

## §F — Common pitfalls

1. **Alpha-scale confusion**: directory names use 100α. The paper text quotes physical α (e.g. α=0.01). When comparing leaves to paper figures, divide directory α by 100.
2. **The substrate is type 3 and 4 in single-layer scripts but type 5 and 6 in blends/bilayers** (`lmp_model_example_5.ipynb`). When wiring `pair_coeff` or VMD selections, read the actual data file's atom types — don't hardcode.
3. **`bcp_md` package depends on a C++ extension `rw.cpython-38-x86_64-linux-gnu.so`** for self-avoiding random-walk generation. Without it, `Data.generate()` is unavailable, but reading existing data files and `Data.tailor` work fine. Pre-built `.so` is at `corpus:/home/suwonbae/Documents/bcp_md/build/lib.linux-x86_64-cpython-38/bcp_md/model/`.
4. **`equil_0` reads `data.txt` (or `data_pure_*.txt`)**; `equil_N>0` reads `restart_equil_{N-1}`. The input script's `if "${sim} == 0" ...` branch handles both — pass `-v sim N` correctly.
5. **`autonomous/lammps_python/in.phasemap`** is a one-shot variant that always reads `restart_preequil`, used during the GP-driven phasemap sweep. It's NOT the bcp_md `examples/launch/in.equil.txt`. Use the latter for sequenced equil_N stages.
6. **`Data.read_data` shells out to grep/awk** and writes `atoms.txt`/`bonds.txt` then deletes them. Run from a writable cwd.
7. `comm_style tiled` is required (used by `fix balance rcb`). Some old LAMMPS builds need `package omp` to use OpenMP.

## §G — Default values cheat sheet

```
ε = 1.0 (LJ unit)
ε_AB = 0.5
ε_AA = (1 + α)ε     # α typically ±0.01 → ε_AA ≈ 0.99–1.01
ε_BB = (1 − α)ε
ε_SA = (1 − Γ)ε_AB + Γ ε_AA
ε_SB = (1 − Γ)ε_BB + Γ ε_AB    # note paper eq.6 uses (1−Γ)ε_BB + Γ ε_AB
Γ ∈ [0.2, 0.8] (vertical window centered around Γ* = 0.5)
fA ∈ {0.25, 0.30, 0.35, 0.40, 0.45, 0.50}
N = 20
1800 chains, hexagonal substrate of 5928 beads
Lx=Ly=57σ, Lz=90σ
boundary p p f
T_damp = 10.0, timestep = 0.006
T = 1.2 (NVT, ≥240,000τ) → 0.8 (≥60,000τ)
Cutoffs: LJ 2.5σ, FENE-bonded LJ 2^(1/6)σ (shifted)
Random seed for `velocity create`: 900531 (the corpus's recurring seed)
```

## §H — Quick start: reproduce one phasemap point

To reproduce the paper-equivalent of `(fA=0.5, α=0, Γ=0.5)`:

```bash
# 1. Pull ingredients
python dropbox_download.py "$(head -1 paths.txt)" --token "$DROPBOX_TOKEN" \
  --path /home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt \
  --path /home/suwonbae/Documents/bcp_md/examples/launch/in.equil.txt -o downloads

# 2. Stage the run
mkdir -p phasemap/fA_50/alpha_0/Gamma_0.5/s_1/equil_0
cp downloads/.../data_pure_2.txt   phasemap/.../s_1/equil_0/data_pure_2.txt
cp downloads/.../in.equil.txt      phasemap/.../s_1/equil_0/

# 3. Edit alpha=0, Gamma=0.5 in the script's variable block (or pass via -v)
# 4. Run
cd phasemap/fA_50/alpha_0/Gamma_0.5/s_1/equil_0
mpirun -np 16 lmp_mpi -in in.equil.txt -v sim 0 -v T_start 1.2 -v T_end 1.2 -v steps 10000000

# Or use the wrapper:
python skills/bcp-md/scripts/run_sequence.py \
  --root phasemap/fA_50/alpha_0/Gamma_0.5/s_1 \
  --data data_pure_2.txt --alpha 0 --Gamma 0.5 --np 16

# 5. Compute fv
python skills/bcp-md/scripts/compute_fv.py phasemap/fA_50/alpha_0/Gamma_0.5/s_1/equil_3_quench_0
# writes results/fractional_area.txt

# 6. Render
vmd -dispdev text -e downloads/.../single.tcl -args 0 dump.10000000
```

---

## Files in this skill

- `templates/in.equil.txt` — the canonical phasemap LAMMPS input script (copied verbatim from `bcp_md/examples/launch/in.equil.txt`)
- `templates/job_local.sh` — local mpirun wrapper (analog of corpus's SLURM `job.sh`)
- `scripts/run_sequence.py` — replicate `examples/launch/launch.py` for local execution
- `scripts/compute_fv.py` — standalone vertical-fraction computer (extracted from `digit.TRJ2fractionalarea`)
- `scripts/edit_in_equil.py` — patch alpha/Gamma in a copy of `in.equil.txt`
