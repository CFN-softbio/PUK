# BCP thin-film MD: reproduction playbook

This is the executable summary for reproducing the workflow behind Bae, Noack, Yager — *Surface enrichment dictates block copolymer orientation*, **Nanoscale 15, 6901 (2023)**. Use it together with `skills/bcp-md/SKILL.md`.

## Three things to know first

1. **The corpus is one researcher's working environment.** It contains the input-script generator (`bcp_md.model.lmp`), the analysis library (`bcp_md.analysis`), the autonomous-experiment driver (`autonomous/`), the visualization pipelines (`vmdscripts/`, `povrayscripts/`), and a SQLite registry of every run (`BCP_MD.db`, 781 sims). Reuse — don't rewrite.

2. **The paper's data lives under `/data6/phasemap/`** (and a smaller amount in `/data*` siblings for follow-up studies). Each leaf is `fA_<pct>/alpha_<x>/Gamma_<x>/s_<seed>/equil_N/`. The `alpha_<x>` directory uses **paper α × 100** as its label — the input script then divides it back. So `alpha_-0.5` ⇔ paper α=−0.005. Always verify against the leaf's `log.lammps`.

3. **The simulation is reproducible from three things**: a starting `data_pure_*.txt`, the `in.equil.txt` template, and the (alpha, Gamma) pair. The corpus's launch.py runs LAMMPS via SLURM; locally we use `mpirun -np <N> lmp_mpi …` — see `skills/bcp-md/scripts/run_sequence.py`.

## Setup

```bash
# Optional: install runtime deps for analysis (compute_fv, density profiles, etc.)
pip install -r skills/bcp-md/scripts/requirements.txt

# LAMMPS: any modern build with MOLECULE (FENE) and EXTRA-FIX (wall/reflect)
which lmp_mpi
lmp_mpi -h | grep -iE "fene|MOLECULE"
```

To download arbitrary corpus files:
```bash
export $(grep DROPBOX_TOKEN .env)
python dropbox_download.py "$(head -1 paths.txt)" --token "$DROPBOX_TOKEN" \
  --path /absolute/corpus/path -o downloads
# tokens last ~4h; refresh by re-pasting from the Dropbox app into .env
```

## Reproduce one paper data point

The example below targets the symmetric-lamellar reference: **fA=0.5, α=0, Γ=0.5**.

```bash
# 1. Pull the canonical starting file and input template
python dropbox_download.py "$(head -1 paths.txt)" --token "$DROPBOX_TOKEN" \
  --path /home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt \
  -o downloads
DATA=downloads/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt

# 2. Stage and run (default thermal protocol: 4×10M @T=1.2, 5M ramp, 10M @T=0.8)
RUN=phasemap/fA_50/alpha_0/Gamma_0.5/s_1
mkdir -p $RUN && cp $DATA $RUN/data_pure_2.txt
python skills/bcp-md/scripts/run_sequence.py \
  --root $RUN --data data_pure_2.txt \
  --alpha 0 --Gamma 0.5 --np 16

# 3. (Optional) Render
vmd -dispdev text -e <(curl -s file://$PWD/downloads/.../single.tcl) \
    -args 0 $RUN/equil_5/dump.10000000

# 4. Compute paper's vertical fraction
python skills/bcp-md/scripts/compute_fv.py $RUN/equil_5
# writes results/fractional_area.txt — that single number is the fv plotted in Fig 2/3/4
```

## Reproduce paper figures

| Figure | Pipeline (corpus tool) |
|---|---|
| Fig 1 left, 3, 4 | scan (fA, α, Γ); per-leaf `compute_fv.py`; aggregate |
| Fig 1 a–b, 2 a–d, ESI S6–S15 snapshots | VMD via `vmdscripts/single.tcl` (perspective, top, side renders) |
| Fig 5 a, c, 6 b–c (density profiles) | `bcp_md.analysis.Dump.compute_density` — see `examples/plot_density_1.ipynb` |
| Fig 5 b, d (cross-section + per-object) | `Dump.compute_perobject` — `examples/compute_perobject.ipynb` |
| Fig 6 left (3D fv volume) | GP regression — `gpcam.GPOptimizer` with `symmetric_kernel3` from `autonomous/base/decision/run_decision_.py` |
| ESI S2 (local fraction map) | `Dump.compute_localfraction` — `examples/compute_localfraction.ipynb` |
| ESI S3 (kernel correlation lengths) | `autonomous/corr_test/corr.py` |

## How the autonomous loop works (paper §4.5)

`autonomous/base/zmq_server.py` orchestrates the cycle:
1. `decision/run_decision_.py` reads `(alpha, Gamma, fA, fv)` triples from `ae_md_phasemap.db`, builds a GP with the symmetric kernel `M(fA, α, Γ) = M(1−fA, −α, 1−Γ)`, and asks for the next high-information point (objective="covariance").
2. `simulation/launch_simulation.py` stages a new run at that point and submits.
3. After the run finishes, `digit.TRJ2FFT.TRJ2fractionalarea` computes fv; the result is appended back to the DB and the loop repeats.
4. Paper trained 359 simulations this way; manual seeds (~22 hand-picked points) were merged in.

For a local non-cluster reproduction, replace step (2) with `skills/bcp-md/scripts/run_sequence.py` and the SLURM job script.

## Known traps

- Multiplying alpha by 100 in directory names (see point 2 above).
- `data_pure_2.txt` is the paper's go-to ingredient (fA=0.5 + substrate). For other fA, either start from `data_pure_1.txt`/`data_pure_3.txt` or use `Data.tailor()` — tailor only relabels existing chains, it cannot change chain count.
- Substrate atom types differ between single-layer (3, 4) and bilayer/blend (5, 6) data files. Always read the actual file.
- `restart_equil_{n-1}` must be present in `equil_n/` before LAMMPS launches stage n. `run_sequence.py` handles this automatically.
- `comm_style tiled` + `fix balance rcb` are both needed; ancient LAMMPS builds without `MOLECULE`/`EXTRA-FIX` will error on FENE bonds and `wall/reflect`.

## Files this report produced

- `skills/bcp-md/SKILL.md` — long-form, decision-tree-style reference
- `skills/bcp-md/templates/in.equil.txt` — canonical phasemap LAMMPS input (verbatim from corpus)
- `skills/bcp-md/templates/job_local.sh` — local mpirun replacement for SLURM `job.sh`
- `skills/bcp-md/scripts/edit_in_equil.py` — patches alpha/Gamma/data into a copy of `in.equil.txt`
- `skills/bcp-md/scripts/run_sequence.py` — sequenced equil_0…equil_N runner with default paper protocol
- `skills/bcp-md/scripts/compute_fv.py` — standalone vertical-fraction computer extracted from `digit.TRJ2FFT`
- `skills/bcp-md/scripts/requirements.txt` — Python deps for the analysis scripts
- `workspace/WORKLOG.md` — running log of corpus exploration

## What is *not* reproducible from this skill alone

- Generating the bulk-disordered initial film from scratch needs the C++ `rw.cpython-38-x86_64-linux-gnu.so` extension (in `corpus:bcp_md/build/lib.linux-*-cpython-38/bcp_md/model/`) — or a re-compile of `src/cpp/bcp_md/model/cpp_rw.cpp` via `pyproject.toml`. Easier to start from a corpus `data_pure_*.txt`.
- The full GP-driven autonomous loop requires `gpcam` (~v6 era) and a `dask.distributed` cluster — `autonomous/paper4/requirements.txt` lists exact versions.
- Paper-cover-style POV-Ray renders take ~20–60 min/frame at 1600×1200; budget accordingly.
