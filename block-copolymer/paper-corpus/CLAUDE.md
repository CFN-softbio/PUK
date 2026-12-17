# CLAUDE.md

## What this directory actually contains

Two artifacts: `paths.txt` (541 MB, 7,500,658 lines) and `dropbox_download.py` (a downloader for fetching files from the corpus on demand). **No corpus file contents are stored locally** — `paths.txt` is only a recursive path listing. Treat every path below as a *claim about that corpus*, not something you can open directly.

### `paths.txt` format

- **Line 1** is a Dropbox URL (the origin of the corpus):
  `https://www.dropbox.com/scl/fo/rwfaabgkgrxj9sq2hhvv6/...`
- **Lines 2+** are tab-separated, one of two forms:
  - `d<TAB>/absolute/path` — directory
  - `f<TAB>/absolute/path` — file
- Absolute paths start at `/` (filesystem root of the source machine).

Totals: 7,484,409 files and 16,248 directories. Directory depth ranges from 1 to 18 (most leaves at depth 7–12).

When answering questions, **use `awk -F'\t'` to parse paths.txt**, not `grep` alone — the leading `d`/`f` column matters. `Grep` works but will hit many false positives in the massive dump-file list.

### `dropbox_download.py`

Fetcher for pulling individual corpus files into a local `downloads/` mirror. Reads the shared link from `paths.txt` line 1 and an API token from `.env` (key `DROPBOX_TOKEN`). Tokens are short-lived (~4 hours); when expired the user must refresh the value in `.env`.

Usage:
```bash
export $(grep DROPBOX_TOKEN .env)
python dropbox_download.py "$(head -1 paths.txt)" --token "$DROPBOX_TOKEN" \
  --path /absolute/corpus/path/to/file \
  --output-dir downloads
```
`--path` may be repeated to fetch multiple files in one call. Files land at `downloads/<corpus_path>` mirroring the corpus structure.

---

## Top-level layout

| Root | Files | Dirs | Nature |
|---|---:|---:|---|
| `/data` | 698,767 | 955 | LAMMPS sim data: `bcphomo/`, `blend/`, `blend_bilayer_alpha_5/`, `dev_bcpfilm/` |
| `/data2` | 710,976 | 973 | LAMMPS sim data: `bilayer_C20L22_combi/`, `bilayer_C20n7250L22n6591/` |
| `/data3` | 1,473,760 | 1,466 | LAMMPS sim data: `bilayer/`, `blend/` |
| `/data4` | 1,044,822 | 1,076 | LAMMPS sim data: `bilayer/`, `bilayer_C20n7250L22n6591/`, `blend/` |
| `/data5` | 894,676 | 999 | LAMMPS sim data: `bcp_in_bulk/`, `bilayer/`, `bilayer_C20n7250L22n6591/`, `blend/` |
| `/data6` | 2,591,199 | 4,659 | LAMMPS sim data: `bcp_pure/`, `bilayer/`, `phasemap/` |
| `/home/suwonbae` | 70,201 | 6,110 | User code, notebooks, venvs, scratch |
| `/lib/{apparmor,binfmt.d}` | 8 | 2 | OS residue. Ignore. |

The six `/dataN` trees are the scientific payload (~99% of files). The one user is `suwonbae`.

---

## Scientific domain (inferred)

This is a **block copolymer (BCP) molecular dynamics** corpus run with **LAMMPS**. Experiments span:

- `bcp_pure/` — pure block copolymer melts/films
- `bcphomo/` — BCP with added homopolymer (blends labeled A/B)
- `blend/` — polymer blends
- `bilayer*/` — "AonB" two-layer-film geometries
- `blend_bilayer_alpha_5/` — blend-on-bilayer with substrate parameter α=5
- `bcp_in_bulk/` — BCP in bulk (no film geometry)
- `phasemap/` — phase-diagram parameter sweeps across `fA`, `alpha`, `Gamma`
- `dev_bcpfilm/` — exploratory / development runs for BCP films (different substrate treatments: `explicit_substrate/neutral{1..4}`, `cool/`)

---

## Naming conventions (the most important thing)

### Chain / system identifiers
- `C<len>n<count>` — "cylinder-forming" BCP chains, `<len>` = chain length (beads), `<count>` = number of chains. E.g. `C20n4800` = length-20 chains, 4800 of them.
- `L<len>n<count>` — "lamellar-forming" BCP chains. E.g. `L22n4364`.
- `O<len>n<count>` — a third chain family (rarer). E.g. `O20n4800`.
- `A_on_B` and `AonB` — layered systems. `C20n4800onL22n4364` = C20-chains on top of L22-chains (bilayer). Triple stacks exist: `C20n4762onL22n4320onC20n1188L22n1080`.
- Atom-style suffixes: `a` (atomistic) vs `ua` (united-atom). E.g. `C20n7250a_on_L22n6591ua`, `L22n4364ua_on_C20n4800a`. Also appears as `_original` (`.lammps_original` script variants).
- `N<len1><len2>_f<fA_pct><fB_pct>_m<mix>` — blend composition encoding. E.g. `N2020_f2550_m5050` = both chains N=20, fA=25%/fB=50% of each block, mixing ratio 50/50.
- Rate variants on simulation names: `_<float>Mtau` suffix means barostat/thermostat coupling. E.g. `C20n7250onL22n6591_0.0003Mtau`, `_0.00003Mtau`, `_0.003Mtau`, `_0.03Mtau`, `_0.00954Mtau`.

### Parameter-sweep directory levels (used as nested axes)
- `eAB_<x>` — AB Flory–Huggins-like interaction ε_AB (values seen: 0.35, 0.45, 0.5, 0.6).
- `epsilon_AB_<x>` — synonym used in `bcp_in_bulk/` (values: 0.01, 0.05, 0.2, 0.35, …).
- `alpha_<x>` — substrate selectivity α (values: −3, −2, −1, −0.75, −0.5, 0, 0.5, 1, 5).
- `Gamma_<x>` — surface/constraint parameter Γ (many values from 0.3 to 0.6, incl. 0.3875, 0.39375).
- `T_<x>` — temperature (1.0, 1.2 …). Variants: `T_1.2_nvt`, `T_1.2_nvt_mix`, `T_1.0_iso`.
- `fA_<pct>` — A-block fraction (25, 30, 35, 40, 45, 50) used in `phasemap/`.
- `f_<x>` — mole/block fraction (0.2, 0.25, 0.3, 0.5) used in `bcp_in_bulk/`.
- `fraction_<x>` — homopolymer loading fraction in `bcphomo/` (0.1, 0.2, 0.25, 0.3, 0.5).
- `homo_<N>` — homopolymer chain length (1, 2, 4, 5, 10).
- `s_<N>` — seed/replica index (typically s_1…s_5).
- `AB` — child dir inside `bcphomo` indicating the A+B homopolymer blend variant.

Not every axis appears at every leaf. Hierarchy order varies by sub-project. Examples:
- `bcphomo/<N_tot>/eAB_<x>/fraction_<x>/homo_<N>/AB/equil_<T>/`
- `bcp_pure/<chain>/eAB_<x>/alpha_<x>/T_<x>/Gamma_<x>/equil_<N>/`
- `bilayer/<AonB>/Gamma_<x>/s_<N>/equil_<N>/`
- `phasemap/fA_<pct>/alpha_<x>/Gamma_<x>/s_<N>/equil_<N>/`
- `bcp_in_bulk/f_<x>/epsilon_AB_<x>/T_<x>[_iso|_nvt|_nvt_mix]/equil_<N>/`

### Simulation stage directories
- `equil_N` (N = 0, 1, 2, …) — sequential equilibration stages. 6,263 such dirs. Most common leaves: `equil_0` (894), `equil_1` (665), `equil_2` (618), up through `equil_40`+.
- `equil_N_quench_0` — quench continuation of a given equil stage (524 dirs). Variant: `equil_N_quench_0_gradual`.
- `equil_<float>` (46 dirs) — temperature-labeled equil stages; `equil_0.8`, `equil_1.2` in `bcphomo/`.
- `pre_<float>`, `pre_equil`, `preequil`, `pack` — pre-equilibration / packing stages.
- `quench` — directly under some equil dirs.
- `displ/` — mean-squared-displacement workspace. Contains `msd.txt`, `dis_end.txt`.
- `results/` — post-processing outputs (see below).

---

## What is inside a simulation leaf directory

A representative equil leaf (e.g. `/data/bcphomo/.../equil_0.8/`) holds ~1,000–2,500 files. Canonical inventory:

**Trajectory frames (dominant):**
- `dump.<timestep>` — LAMMPS text dump, one frame per timestep. 7,370,363 total across the corpus.
- `dump.<chunkID>.<timestep>` — dumps split across spatial/proc chunks, chunk IDs 0..115 observed. Present in some bilayer/phasemap runs.
- `dump_pre.<timestep>` — pre-equilibration trajectory (e.g. in `bcp_pure/L22n10900/...`).
- `dump_q.<timestep>` — quench trajectory (in `*_quench_0_gradual/`).
- Timesteps are multiples of 10,000 from `0` to as high as `40,000,000`. 103,001 distinct timestep values observed. A typical equil dir: timesteps 0, 10000, 20000, …, 10,000,000 (1,001 dumps).

**LAMMPS run artifacts:**
- `log.lammps` — thermo log (7,561 total across corpus).
- `balancing` — load-balance diagnostic output (6,660 files).
- `slurm-<jobid>.out` — SLURM stdout (6,428 total). Job IDs span hundreds of thousands; useful for reconstructing batch provenance.
- `restart_equil_<N>`, `restart_pre`, `restart_preequil`, `restart_quench`, `restart_equil` — binary restart files. `restart_equil_N` exists for N=0..~20+ (highest seen: `restart_equil_20` with 201 copies, tapering to `restart_equil_48` etc.).

**Initial-config / reference "data" files (LAMMPS `data` format):**
- `data`, `data.txt`, `data_pre`, `data_preequil`, `data_min`, `data_tuned.txt`, `data_equil`, `data_equil_<N>` (N=0..~4+), `data_quench`, `data_further3`. Also `data_<float>` (0.5, 0.6, …, 1.3) in `dev_bcpfilm/` — temperature-tagged data snapshots.

**LAMMPS input scripts** (rare — only a handful exist, mostly in `bcp_md/examples/`):
`in.equil.txt`, `in.welding.txt`, `in.glue.txt`, `in.test.txt`, `in.parameters`.

**Provenance file:**
- `sim_id` (758 total) — small text file at the seed level (`.../s_N/sim_id`) that records a database row id (see `bcp_md` SQLite DBs below).

### Analysis artifacts (not per-equil, usually one level up)

At the `<chain_combo>/` or `s_N/` level you will see:
- `angle_map.png`, `chisq.png`, `chisq.txt`, `chisq_low.txt`, `chisq_unnorm.txt`, `density_evol.png`, `l0.png`, `l0_high.txt`, `l0_low.txt`, `fraction_evol.png`, `fractional_area.txt`.

Under `.../equil_N_quench_0/results/` (312 such dirs):
- `fractional_area.txt`, `MD_sem_wo.png`, `MD_fft_interpolated.png`, `Iq.png`, `l0.txt`, `n_cyl.txt` — standard post-processing outputs (scattering Iq, domain spacing l₀, cylinder count, fractional area).

Under `.../equil_N/displ/`:
- `msd.txt` (mean-squared displacement), `dis_end.txt` (end-to-end displacement).

---

## Code corpus under `/home/suwonbae/Documents`

The user has **tools, not just data**. Key subtrees:

### `bcp_md/` — the in-house simulation / analysis package
- Standard Python package layout: `pyproject.toml`, `setup.py`, `MANIFEST.in`.
- `src/python/bcp_md/` → subpackages `analysis/` (`Colormaps.py`, `Data.py`, `test.py`), `model/` (`lmp.py`), `tools/` (`db.py`).
- `src/cpp/bcp_md/model/cpp_rw.{cpp,h}` + `src/python_ext/bcp_md/model/rw.cpp` — C++ extension for fast dump read/write. Built artifact `rw.cpython-38-x86_64-linux-gnu.so` lives under `build/lib.linux-x86_64-cpython-38/bcp_md/model/`.
- `build/lib.../bcp_md/model/genLammpsScript.py` is present but source not in `src/python/` — check `build/` for it.
- `examples/` — the *working reference* for how the corpus was produced. Notebooks: `example_model_run_db.ipynb`, `explore_db.ipynb`, `lmp_model_example_{1..5}.ipynb`, `plot_density_{1,2}.ipynb`, `plot_thermo.ipynb`, `plot_dumpprogress.ipynb`, `compute_L0_1.ipynb`, `compute_localfraction.ipynb`, `compute_perobject.ipynb`. Scripts: `run.py`, `query.py`.
- `examples/ingredients/` — canonical starting `data_*.txt` files (`data_pure_{1..3}.txt`, `data_blend_{1,2}.txt`).
- `examples/launch/equil_{0,1,2}/` — a mini end-to-end example of a launched simulation with `in.equil.txt`, `data_equil_N`, `dump.<N>.<timestep>`, `restart_equil_N`.
- SQLite provenance DBs: `BCP_MD.db`, `BCP_MD_backup.db`, `BCP_MD_backup_.db`, `example.db`. A `sim_id` file in each leaf likely joins to a row in one of these. `_null/BCP_MD.db` + `_null/ae_md_phasemap.db` are additional copies.

### `autonomous/` — active-learning / Bayesian experiment driver
- `Autonomous/`, `base/`, `corr_test/`, `gpcam_tutorial/`, `lammps_python/`, `paper4/`, `results/<id>/`, `example/`.
- `paper4/` has `run_jupyter.ipynb`, `test_async.ipynb` — the autonomous campaign entry points.
- **`venv_gpcam5/`, `venv_gpcam6/`, `test/`** are full Python 3.6/3.8 virtualenvs (≈54K files combined — numpy, torch, caffe2, PyQt5, matplotlib, numba). These are noise; exclude them from any search. `venv_gpcam7/` is an empty shell.
- `dask-worker-space/` — dask scratch artifacts.

### Smaller helper trees
- `scripts/`, `structurefactor/`, `freeenergy/` — each contains only a `.git/` tree (git objects + refs); no working-copy files. Treat as git bundles; history must be retrieved via git, not the filesystem.
- `povrayscripts/` — `lmp2pov.py`, `mol.pov`, `atoms.pov`, `molecules.pov`, rendered `imagemap.png`, plus a sample `dump.10000000` — POV-Ray rendering pipeline for snapshots.
- `vmdscripts/` — txt result files (e.g. `0.425_L22C20_equil_20.txt`) + a `.git/`. VMD workflow.
- `projects/` — subprojects `2_phase_study/`, `3_aqueduct/`, `4_priming/`, plus `scripts/`, `summary/`.
- `temp/` — mostly `.git/` objects.
- `_null/` — scratch: mixed dumps, PNGs, notebooks, `BCP_MD*.db` copies, `ae_md_phasemap.db`, POV-Ray pipeline duplicates, `data_from_dump.txt`, `density.png`, `Polymethyl_methacrylate.data`, `side+`, `side-`, `top`, `bottom`, `iso`, `render_mol.*`, `result1DFFT_*`, `testdb.py`, `rename.py`.

---

## Working with this corpus efficiently

**Scale discipline.** Any glob over `/data*` that includes dumps will return millions of hits. Filter first by stage (`equil_\d+`) or by filename stem (`^data_`, `^restart_`, `^log\.lammps$`, `^sim_id$`), then descend.

**Useful `awk` recipes** (against `paths.txt`):
- Directories only: `awk -F'\t' '$1=="d"'`
- Non-dump files only: `awk -F'\t' '$1=="f" && $2 !~ /\/dump[._]/'`
- Leaf equil dirs: `awk -F'\t' '$1=="d" {n=split($2,a,"/"); if (a[n] ~ /^equil_[0-9]+$/) print $2}'`
- All unique dump timesteps in a dir: extract the last `.` field of `^dump\.[0-9]+$`.

**Pattern gotchas:**
- `equil_0.8` vs `equil_0` look similar but live under different sub-projects (float form is a temperature, integer form is a stage index).
- `bcphomo/preequil/` and `bcp_pure/pre_equil/` are different conventions for the same idea. `bcphomo/pure/` contains pure-homopolymer reference runs (no BCP).
- `dump.<a>.<b>` — when both `a` and `b` are large, `a` is the per-processor chunk id (0..115 seen), `b` is the timestep. When `a` is 0 or small and consistent across a directory, it may still be a chunk id — don't assume it's a replica.
- `restart_equil_N` where N > 20 exists but is sparse; not every `equil_N/` has a same-N restart.

**What you cannot do from paths.txt alone:**
- Read LAMMPS dump contents (trajectory coordinates).
- Inspect `log.lammps` thermo output.
- Query `BCP_MD.db` or look up `sim_id` rows.
- Re-derive the parameter set used for a run that lacks directory-encoded params (some `dev_bcpfilm/` and `_null/` entries).

The Dropbox URL on line 1 of `paths.txt` is the authoritative source for actually fetching any file. There is no local copy of the payload in this working directory.
