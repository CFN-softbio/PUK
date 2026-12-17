---
name: generate-lammps-input-script
description: Generate a LAMMPS in.equil.txt input script for a suwonbae block-copolymer simulation by calling the corpus's bcp_md.model.Script class. Use whenever a new run needs to be set up — when the user asks to "make an input script", "set up a simulation", "run a new (fA, alpha, Gamma) point", "sweep over parameters", "configure a LAMMPS run", or whenever Claude is composing a simulation pipeline mid-task and needs LAMMPS input. Caller specifies physical parameters (alpha, Gamma, epsilon_AB, fA, chain length, number of chains); the skill produces in.equil.txt by invoking the existing Script class — no new template logic. Does not generate initial-configuration data files (data_pure_*.txt), quench scripts, the Python launcher, or SLURM job files; produces only the equilibration LAMMPS script.
---

# generate-lammps-input-script

Generate `in.equil.txt` for a new LAMMPS run by parameterizing `bcp_md.model.Script.save()` from the suwonbae corpus. No new templating logic — the skill is a thin caller around code already in the corpus.

## When to use

- User asks to set up a new BCP simulation at specific (fA, α, Γ) parameters.
- User wants to sweep over a parameter range and needs one input script per point.
- Claude is mid-task assembling a simulation workflow and needs LAMMPS input.
- User asks to reproduce or extend a published phasemap / bilayer / blend run.

Do NOT use for:
- Generating initial atomic configurations (`data_*.txt`) — those need `bcp_md.model.Data.generate()` plus the C++ random-walk extension.
- Quench-stage scripts — `Script` doesn't emit those; reuse `in.equil.txt` with different `-v` overrides or hand-write.
- `launch.py` driver scripts or SLURM `job.sh` files.

## Inputs the caller must supply

Required:
- `out_dir` — absolute path of the directory where `in.equil.txt` should be written (created if missing).
- `alpha`, `Gamma`, `epsilon_AB` — the three primary force-field parameters.
- `fA` — A-block fraction.
- `n_chains` — number of polymer chains.

Optional (sensible defaults from the corpus):
- `N` — chain length, default 20.
- `T_start`, `T_end`, `T_damp` — thermostat schedule, default 1.2/1.2/10.0.
- `timestep` — default 0.006.
- `steps` — default 10_000_000 (production). Override to 100 for a smoke test.
- `bc` — boundary conditions, default `('p','p','f')`.
- `data_filename` — name of the initial-config file the script will `read_data`. Default `data_init.txt`. Set this to whatever data file actually exists in the run directory (e.g. `data_pure_2.txt`).
- `polymer_types`, `bond_types`, `substrate_types`, `substrate_atoms` — atom-type layout for non-default systems.

## Prerequisites

The corpus must be mirrored locally so the skill can load `Script` from `lmp.py`:
- `downloads/home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py` exists.

If the corpus isn't downloaded, fetch just `lmp.py` from Dropbox first:
```bash
export $(grep DROPBOX_TOKEN .env)
python dropbox_download.py "<shared-link>" --token "$DROPBOX_TOKEN" \
  --path "/home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py" \
  --output-dir downloads
```

## How it works (recipe)

The skill is a thin wrapper: it loads `bcp_md.model.Script` directly from `lmp.py` and calls `set_variables → set_components → set_bc → set_timestep → save`.

**One-time bypass for the C++ extension.** `lmp.py` opens with `from . import rw` — that import requires the compiled `rw.cpython-38…so` extension which is only needed for `Data.generate()`, not for `Script`. The skill loads `lmp.py` via `exec()` after stripping those two import lines, so `Script` is usable without building the C++ extension.

Reference Python wrapper at `generate_in_equil.py` in the project root. Its core:

```python
def _load_script_class():
    with open("downloads/.../bcp_md/src/python/bcp_md/model/lmp.py") as f:
        src = f.read()
    src = src.replace("from . import rw\n", "").replace("from .rw import *\n", "")
    ns = {"__name__": "lmp_inline"}
    exec(src, ns)
    return ns["Script"]


def pure_bcp_components(N, fA, n_chains,
                        polymer_types=(1,2),
                        bond_types=(1,2,3),
                        substrate_types=(3,4),
                        substrate_atoms=5928):
    return {
        0: {
            "N": N, "f_A": fA, "n": n_chains,
            "block_types": {"A": polymer_types[0], "B": polymer_types[1]},
            "bond_types": {"AA": bond_types[0], "BB": bond_types[1], "AB": bond_types[2]},
        },
        "substrate": {
            "N": substrate_atoms, "f_A": 0.5, "n": 1,
            "block_types": {"A": substrate_types[0], "B": substrate_types[1]},
        },
    }


def generate_in_equil(out_dir, components, alpha, Gamma, epsilon_AB,
                      T_start=1.2, T_end=1.2, T_damp=10.0,
                      timestep=0.006, steps=10_000_000,
                      bc=("p","p","f"), data_filename="data_init.txt"):
    Script = _load_script_class()
    s = Script()
    s.set_variables("index", sim=0, T_start=T_start, T_end=T_end, steps=steps)
    s.set_variables("equal", T_damp=T_damp, alpha=alpha,
                    epsilon_AB=epsilon_AB, Gamma=Gamma)
    s.set_components(components)
    s.set_bc(*bc)
    s.set_timestep(timestep)
    os.makedirs(out_dir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(out_dir)
    try:
        s.save(lmp_data_name=data_filename, output="equil")
    finally:
        os.chdir(cwd)
    return os.path.join(out_dir, "in.equil.txt")
```

## CLI usage

```bash
python generate_in_equil.py \
  --out-dir new_run/fA_25_alpha_0_Gamma_0.3875 \
  --fA 0.25 --n-chains 1800 \
  --alpha 0 --Gamma 0.3875 --epsilon-AB 0.5 \
  --data-filename data_pure_X.txt
```

## Library usage

```python
from generate_in_equil import generate_in_equil, pure_bcp_components

components = pure_bcp_components(N=20, fA=0.25, n_chains=1800)
generate_in_equil("new_run/fA_25_alpha_0_Gamma_0.3875", components,
                  alpha=0.0, Gamma=0.3875, epsilon_AB=0.5,
                  data_filename="data_pure_X.txt")
```

## Sweeps

For a parameter sweep, loop over the wrapper:

```python
for Gamma in [0.3, 0.35, 0.4, 0.45, 0.5]:
    out = f"sweep/fA_25_alpha_0_Gamma_{Gamma}"
    generate_in_equil(out, pure_bcp_components(N=20, fA=0.25, n_chains=1800),
                      alpha=0.0, Gamma=Gamma, epsilon_AB=0.5,
                      data_filename="data_pure_X.txt")
```

## Verifying the generated script

After writing, diff against the corpus's reference template:
```bash
diff <out_dir>/in.equil.txt downloads/home/suwonbae/Documents/bcp_md/examples/launch/in.equil.txt
```
Expected differences:
- The four parameter values you supplied (`steps`, `alpha`, `Gamma`, the `read_data` filename).
- A trailing newline (cosmetic).

Any *other* difference is a problem — the structural skeleton must match. Common causes:
- `components` dict missing required keys (`bond_types`, `block_types`).
- Numeric types wrong (pass floats for parameters, ints for counts).

## Components dict structure

For a pure BCP + substrate (the most common case in this corpus):
- Key `0`: a dict with `N`, `f_A`, `n`, `block_types={"A":int,"B":int}`, `bond_types={"AA":int,"BB":int,"AB":int}`.
- Key `'substrate'`: a dict with `N`, `f_A`, `n`, `block_types={"A":int,"B":int}`.

For blends (two chain species), key `0` becomes a *list* of two dicts. The `Script.set_components()` code branches on `isinstance(value, list)`. Use a helper analogous to `pure_bcp_components` but build a list under key `0`.

For bilayers / no-substrate runs, the dict shape changes accordingly. Read `lmp.py:Script.set_components` (line 910) for the full branching logic before constructing the dict.

## Parameter conventions

- `alpha` is the surface-tension disparity. The corpus expresses it as a *number*, not divided by 100 — but the script internally writes `epsilon_AA = 1 + v_alpha/100`. So `alpha=5` in the dict becomes effective ε_AA = 1.05.
- `Gamma` is the substrate energy directly, no division.
- `epsilon_AB` is the A/B incompatibility, used both as a pair coefficient and as the bond-coefficient for the AB bond type.
- `T_*` are LJ-reduced temperatures.
- `timestep` is in LJ time units; 0.006 is the project standard.

## Failure modes

| Symptom | Diagnosis | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'rw'` | The C++ bypass didn't run | Use `_load_script_class()`, not `from bcp_md.model import Script` |
| `KeyError: 'bond_types'` | Components dict missing a sub-field | Use `pure_bcp_components()` helper or check `Script.set_components()` for required keys |
| `in.equil.txt` written but `read_data` says `data_init.txt` and that file doesn't exist | Default placeholder used | Set `data_filename` to the actual data file name in the run directory |
| Diff against reference shows extra `pair_coeff` lines | Components dict has more types than expected | Verify `block_types` integers don't overlap across components |
| Step counts in generated script are 100 (smoke test) instead of 10⁷ | Default not overridden | Pass `steps=10_000_000` explicitly for production |

## What this skill does NOT do

- Generate `data_*.txt` initial configurations (needs the C++ random walk).
- Generate quench scripts (`Script` class doesn't emit these).
- Generate `launch.py` driver or `job.sh` SLURM script.
- Modify any file in `downloads/` (the corpus stays read-only).
- Resolve parameter values from path conventions in `paths.txt` (caller supplies them).

## Related skills

- `visualize-bcp-simulation` — render dump frames after a run completes.

## Reference files in the corpus

- `bcp_md/src/python/bcp_md/model/lmp.py` — `Script` class (the generator).
- `bcp_md/build/lib.../bcp_md/model/genLammpsScript.py` — older draft of the same generator with hardcoded `main()` example. Useful for reference only.
- `bcp_md/examples/launch/in.equil.txt` — the canonical reference output (parameters: α=1.0, Γ=0.4, fA=0.5, smoke-test step count). Use as a structural-diff target.
- `bcp_md/examples/launch/launch.py` — example driver showing how command-line `-v` overrides feed into the same `in.equil.txt` for each equil stage.
