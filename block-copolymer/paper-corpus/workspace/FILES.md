# Files inventory

## Files I created (9 files, ~46 KB)

| Path | Purpose |
|---|---|
| `REPRODUCTION.md` | Quick-start playbook tying everything together |
| `workspace/WORKLOG.md` | Running log of corpus exploration and decisions |
| `workspace/FILES.md` | This file |
| `skills/bcp-md/SKILL.md` | Long-form skill: decision tree, paper↔code mapping, pitfalls, defaults |
| `skills/bcp-md/templates/in.equil.txt` | Canonical phasemap LAMMPS input (verbatim from corpus `bcp_md/examples/launch/`) |
| `skills/bcp-md/templates/job_local.sh` | Local mpirun wrapper replacing SLURM `job.sh` |
| `skills/bcp-md/scripts/edit_in_equil.py` | Patches alpha/Gamma/data into a copy of the template |
| `skills/bcp-md/scripts/run_sequence.py` | Sequenced equil_0..N runner with paper protocol |
| `skills/bcp-md/scripts/compute_fv.py` | Standalone vertical-fraction computer |
| `skills/bcp-md/scripts/requirements.txt` | numpy/scipy/lmfit/matplotlib |

## Files I downloaded from the corpus (95 files, ~70 MB)

All paths are relative to `downloads/`. The original corpus paths are listed first; the local cache mirrors them.

### `bcp_md` package source (16 files)

- `home/suwonbae/Documents/bcp_md/setup.py`
- `home/suwonbae/Documents/bcp_md/pyproject.toml`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/__init__.py`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/__init__.py`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py` — Data, Layer, Script classes (canonical input-script generator)
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/analysis/__init__.py`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/analysis/Data.py` — Data2D, Data_TimeSeries{1,2,3}D
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/analysis/Colormaps.py`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/analysis/test.py` — Dump, DumpProgress, Thermo (the main analysis module)
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/tools/__init__.py`
- `home/suwonbae/Documents/bcp_md/src/python/bcp_md/tools/db.py` — Sqldb wrapper, parse_log, parse_path
- `home/suwonbae/Documents/bcp_md/src/cpp/bcp_md/model/cpp_rw.cpp`
- `home/suwonbae/Documents/bcp_md/src/cpp/bcp_md/model/cpp_rw.h`
- `home/suwonbae/Documents/bcp_md/src/python_ext/bcp_md/model/rw.cpp`
- `home/suwonbae/Documents/bcp_md/build/lib.linux-x86_64-cpython-38/bcp_md/model/genLammpsScript.py` (older `LMPscript` variant of `Script` class)

### `bcp_md/examples/` (24 files)

- `home/suwonbae/Documents/bcp_md/examples/BCP_MD.db` — master sqlite registry, 11 tables, 781 sims
- `home/suwonbae/Documents/bcp_md/examples/run.py` — DB-aware run registration helper
- `home/suwonbae/Documents/bcp_md/examples/query.py` — read-side example
- `home/suwonbae/Documents/bcp_md/examples/in.parameters` (130 B template)
- `home/suwonbae/Documents/bcp_md/examples/in.test.txt`
- `home/suwonbae/Documents/bcp_md/examples/in.glue.txt`
- `home/suwonbae/Documents/bcp_md/examples/in.welding.txt`
- `home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_1.txt` — fA=0.25 starting config (no substrate)
- `home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt` — **paper's reference: fA=0.5 + substrate**
- `home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_3.txt` — alternate fA
- `home/suwonbae/Documents/bcp_md/examples/launch/launch.py` — sequenced run driver (corpus master)
- `home/suwonbae/Documents/bcp_md/examples/launch/job.sh` — SLURM job script
- `home/suwonbae/Documents/bcp_md/examples/launch/in.equil.txt` — canonical phasemap LAMMPS input
- `home/suwonbae/Documents/bcp_md/examples/launch/equil_0/in.equil.txt` (copy)
- `home/suwonbae/Documents/bcp_md/examples/launch/equil_1/in.equil.txt` (copy)
- `home/suwonbae/Documents/bcp_md/examples/launch/equil_2/in.equil.txt` (copy)
- `home/suwonbae/Documents/bcp_md/examples/launch/equil_0/log.lammps` (small reference log)
- `home/suwonbae/Documents/bcp_md/examples/launch/sim_id`
- `home/suwonbae/Documents/bcp_md/examples/launch/launch_simulation.ipynb`
- `home/suwonbae/Documents/bcp_md/examples/lmp_model_example_1.ipynb` — Data + Layer + add_substrate
- `home/suwonbae/Documents/bcp_md/examples/lmp_model_example_2.ipynb`
- `home/suwonbae/Documents/bcp_md/examples/lmp_model_example_3.ipynb` — Data.tailor for fA/types
- `home/suwonbae/Documents/bcp_md/examples/lmp_model_example_4.ipynb`
- `home/suwonbae/Documents/bcp_md/examples/lmp_model_example_5.ipynb` — Script.save end-to-end
- `home/suwonbae/Documents/bcp_md/examples/example_model_run_db.ipynb` — DB-registration walkthrough
- `home/suwonbae/Documents/bcp_md/examples/explore_db.ipynb` — canonical DB reader
- `home/suwonbae/Documents/bcp_md/examples/compute_L0_1.ipynb` — l₀ via 2D-FFT
- `home/suwonbae/Documents/bcp_md/examples/compute_localfraction.ipynb` — A/B local fraction map
- `home/suwonbae/Documents/bcp_md/examples/compute_perobject.ipynb` — chain enrichment per object
- `home/suwonbae/Documents/bcp_md/examples/plot_density_1.ipynb` — density vs z (paper Fig 5 a/c)
- `home/suwonbae/Documents/bcp_md/examples/plot_density_2.ipynb`
- `home/suwonbae/Documents/bcp_md/examples/plot_dumpprogress.ipynb`
- `home/suwonbae/Documents/bcp_md/examples/plot_thermo.ipynb` — thermo log plots

### `autonomous/` driver (24 files)

- `home/suwonbae/Documents/autonomous/Autonomous/dbquery.py` — sqldb wrapper for ae_md_phasemap.db
- `home/suwonbae/Documents/autonomous/Autonomous/digit.py` — **TRJ2FFT class with TRJ2fractionalarea (paper's fv metric)**
- `home/suwonbae/Documents/autonomous/Autonomous/tools.py`
- `home/suwonbae/Documents/autonomous/base/automation.py` — staged equil_0..N+quench launcher (sbatch-based)
- `home/suwonbae/Documents/autonomous/base/zmq_server.py` — orchestration state machine
- `home/suwonbae/Documents/autonomous/base/zmq_remote_client.py`
- `home/suwonbae/Documents/autonomous/base/decision/job_decision.sh`
- `home/suwonbae/Documents/autonomous/base/decision/launch_decision.py`
- `home/suwonbae/Documents/autonomous/base/decision/run_decision.py`
- `home/suwonbae/Documents/autonomous/base/decision/run_decision_.py` — **GP-cam loop with symmetric_kernel3**
- `home/suwonbae/Documents/autonomous/base/decision/report_decision.py`
- `home/suwonbae/Documents/autonomous/base/simulation/job_simulation.sh`
- `home/suwonbae/Documents/autonomous/base/simulation/launch_simulation.py`
- `home/suwonbae/Documents/autonomous/base/simulation/run_simulation.py` — **mpirun -np 16 lmp_mpi …**
- `home/suwonbae/Documents/autonomous/base/simulation/report_simulation.py`
- `home/suwonbae/Documents/autonomous/lammps_python/funcs.py` — in-script genscript helper
- `home/suwonbae/Documents/autonomous/lammps_python/run.py` — driver for in.phasemap
- `home/suwonbae/Documents/autonomous/lammps_python/in.phasemap` — alternate one-shot LAMMPS template
- `home/suwonbae/Documents/autonomous/paper4/run.py` — 4D GP variant (h1, h2, t_anneal, Preanneal)
- `home/suwonbae/Documents/autonomous/paper4/test.py`
- `home/suwonbae/Documents/autonomous/paper4/run_jupyter.ipynb`
- `home/suwonbae/Documents/autonomous/paper4/test_async.ipynb`
- `home/suwonbae/Documents/autonomous/paper4/requirements.txt` — pinned versions for the AE loop

### `povrayscripts/` (9 files)

- `home/suwonbae/Documents/povrayscripts/lmp2pov.py` — extracts a chain from a dump → mol.pov
- `home/suwonbae/Documents/povrayscripts/render_mol.pov` — full lighting/camera scene that includes mol.pov
- `home/suwonbae/Documents/povrayscripts/mol.pov` — sample chain output
- `home/suwonbae/Documents/povrayscripts/example/structure_vector-LAMMPS_3D.py` — full-system POV writer
- `home/suwonbae/Documents/povrayscripts/example/POV/atoms.pov`
- `home/suwonbae/Documents/povrayscripts/example/POV/molecules.pov`
- `home/suwonbae/Documents/povrayscripts/example/POV/render_atoms.pov`
- `home/suwonbae/Documents/povrayscripts/example/POV/render_molecules.pov`
- `home/suwonbae/Documents/povrayscripts/example/POV/povray.ini`

### `vmdscripts/` (10 files)

- `home/suwonbae/Documents/vmdscripts/README`
- `home/suwonbae/Documents/vmdscripts/single.tcl` — top/bottom/side TGAs (paper-style snapshots)
- `home/suwonbae/Documents/vmdscripts/single_side.tcl` — side cross-section
- `home/suwonbae/Documents/vmdscripts/perspective.tcl` — paper-cover-style 3D
- `home/suwonbae/Documents/vmdscripts/movie_evol.tcl` — time evolution
- `home/suwonbae/Documents/vmdscripts/movie_evol2.tcl`
- `home/suwonbae/Documents/vmdscripts/movie_cut.tcl` — moving cutting plane
- `home/suwonbae/Documents/vmdscripts/movie_grow.tcl`
- `home/suwonbae/Documents/vmdscripts/movie_zrotate.tcl`
- `home/suwonbae/Documents/vmdscripts/rotate.py` — rotate trajectories about an axis

### Representative phasemap leaf for verification (6 files, under `/data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1/`)

- `equil_0/log.lammps` (15 MB) — confirms input-script convention, atom counts, box dims
- `equil_0/slurm-661430.out` — example SLURM stdout
- `equil_3/log.lammps`
- `equil_3_quench_0/log.lammps` — quench stage log
- `equil_3_quench_0/results/fractional_area.txt` — `0.4678362573099415` (paper's fv for this point)
- `sim_id` — `672` (joins to BCP_MD.db row whose path is exactly this leaf)
