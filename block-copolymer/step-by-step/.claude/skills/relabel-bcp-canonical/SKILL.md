---
name: relabel-bcp-canonical
description: Produce an initial-config data file at a new fA composition by re-labeling beads in an existing tuned canonical, via bcp_md.model.Data.tailor(). Use whenever a user wants a starting state at an fA value that isn't in fetch-bcp-canonical's table (e.g. 0.30, 0.35, 0.55) but a nearby canonical is already on disk. Does not run any MD; the new file shares atomic positions and bonds with the input file, only the type column and bond-type column are updated to reflect the new A/B block boundary per chain. Atomic — single responsibility is composition relabeling. Use after fetch-bcp-canonical has retrieved a master file, before generate-lammps-input-script.
---

# relabel-bcp-canonical

Take a tuned canonical at one fA and produce a structurally equivalent file at a different fA by re-labeling which beads in each chain are type A vs type B. This is the trick Suwan used to derive fA=0.40, 0.45 (and likely 0.30, 0.35) canonicals from the fA=0.50 master without re-running the random walk or the tuning cascade.

## When to use

- User asks for an initial config at an fA value not covered by `fetch-bcp-canonical`'s table.
- User wants to derive a sweep of compositions from a single master canonical.
- Mid-task pipeline composition where the requested fA falls between known canonicals.

Do NOT use for:
- fA values where a verified canonical already exists. Use `fetch-bcp-canonical` directly — that's the byte-correct ground truth.
- Large fA jumps (e.g. master at fA=0.50, target fA=0.10). The relabeling shortcut works because chains don't substantially change shape during high-T tuning; if the type assignment moves too far from the master's, the resulting starting state may equilibrate poorly.
- Generating fresh data files via the random walker (out of scope; that requires the C++ extension and a fresh tuning cascade).

## How it works

The corpus has a method `bcp_md.model.Data.tailor(component_key, f_A=…)` (in `lmp.py` line 234) that:
1. Computes the new per-chain type pattern: `[A]*int(N*f_A) + [B]*int(N*(1-f_A))`.
2. Walks every chain and overwrites column 3 (atom_type) of each atom row.
3. Walks the bond list; for each bond, looks up the types of its two atoms and updates column 2 (bond_type): A-A → 1, B-B → 2, A-B → 3.

Same XYZ. Same connectivity (which atom IDs are bonded). Different chemistry labels.

A known caveat in `tailor()`: if the caller doesn't pass an explicit `bond_types` dict, line 280 has a typo that defaults `type_BB` to the AA value. **Always pass `bond_types` explicitly** to avoid this bug.

## Inputs the caller must supply

Required:
- `master_path` — absolute path to a tuned canonical (e.g. the fA=0.50 master). Typically the output of `fetch-bcp-canonical`.
- `target_fA` — the new A-block fraction (e.g. 0.30, 0.35, 0.55).
- `output_path` — absolute path where the relabeled file should be written.

Optional:
- `header` — string for the file's first comment line. Default: `tuned data; relabeled to f_A=<target_fA> from <master basename>`.
- `block_types` — dict, e.g. `{'A': 1, 'B': 2}`. Default: same as the master's polymer types (1, 2).
- `bond_types` — dict, e.g. `{'AA': 1, 'BB': 2, 'AB': 3}`. **Always pass this explicitly** to avoid the `tailor()` bug.

## Prerequisites (verify at start)

```bash
test -f downloads/home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py
conda env list | grep -q '^bcp_md'   # the env where the C++ extension is built
```

The skill needs the `bcp_md` package importable. If the `bcp_md` conda env doesn't exist, set it up via:
```bash
conda create -n bcp_md -c conda-forge python=3.12 pybind11 numpy matplotlib pandas -y
cd downloads/home/suwonbae/Documents/bcp_md
python setup.py build_ext --inplace
```

(The C++ extension is **not strictly necessary** for `tailor()` itself — `tailor()` is pure Python — but `Data.read_data()` and `Data.write()` are imported from `lmp.py`, which has `from . import rw` at module top. Easiest path: build the extension or use the import bypass we use in `generate-lammps-input-script` — read `lmp.py` source, strip the `rw` imports, exec.)

## Recipe

```python
import os, sys
sys.path.insert(0, "downloads/home/suwonbae/Documents/bcp_md/src/python")
from bcp_md.model import Data

master_path  = "<absolute path to master canonical>"
target_fA    = 0.30   # new composition
output_path  = "<absolute path for output>"
block_types  = {'A': 1, 'B': 2}
bond_types   = {'AA': 1, 'AB': 3, 'BB': 2}

data = Data(fname=master_path)
data.read_data()         # parse atoms + bonds into self.atoms, self.bonds
data.probe()             # populate self.components from atom types

# Walk the relabel
data.tailor(0,
            f_A=target_fA,
            block_types=block_types,
            bond_types=bond_types)

# Optional sanity check before writing
import numpy as np
n_A = (data.atoms[:, 2] == block_types['A']).sum()
n_B = (data.atoms[:, 2] == block_types['B']).sum()
print(f"After relabel: type-A = {n_A}, type-B = {n_B}, fA_observed = {n_A/(n_A+n_B):.3f}")

data.write(output_path,
           header=f"tuned data; relabeled to f_A={target_fA} from {os.path.basename(master_path)}")
```

## Inline driver (one-shot CLI)

If the caller wants a one-liner, use `python -c`:

```bash
conda activate bcp_md
PYTHONPATH=downloads/home/suwonbae/Documents/bcp_md/src/python python -c "
from bcp_md.model import Data
d = Data(fname='downloads/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt')
d.read_data(); d.probe()
d.tailor(0, f_A=0.30,
         block_types={'A':1,'B':2},
         bond_types={'AA':1,'AB':3,'BB':2})
d.write('relabeled_fA_30.txt',
        header='tuned data; relabeled to f_A=0.30 from data_pure_2.txt')
"
```

## Validating the result

For known-good targets (fA=0.40 or 0.45), compare against the corpus canonical:

```bash
# Hash the XYZ-only columns; should match the master
diff <(awk '/^Atoms/{f=1;next} /^Bonds/{f=0} f && NF>=6 {print $4,$5,$6}' relabeled.txt) \
     <(awk '/^Atoms/{f=1;next} /^Bonds/{f=0} f && NF>=6 {print $4,$5,$6}' master.txt)
# (no output → identical XYZ, as expected)

# Atom-type counts should match the new fA exactly:
awk '/^Atoms/{f=1;next} /^Bonds/{f=0} f && NF>=6 {print $3}' relabeled.txt | sort | uniq -c
# Polymer beads: type 1 count should be int(20 * target_fA * 1800)
#                type 2 count should be int(20 * (1-target_fA) * 1800)
```

For unknown targets (fA=0.30, 0.35, 0.55), the test is internal consistency:
- Total atoms unchanged.
- Polymer total = chain length × number of chains = 36000 (for the standard system).
- AB bond count should equal the number of chains (1800), since every chain has one A→B junction.

## Failure modes

| Symptom | Diagnosis | Fix |
|---|---|---|
| Output has wrong type counts (off by ~1800 atoms) | `bond_types` not explicitly passed; the typo on line 280 of `lmp.py` made type_BB equal type_AA | Always pass `bond_types={'AA':1,'AB':3,'BB':2}` |
| `KeyError: 'bond_types'` from `Data.probe()` | Master was loaded but `probe()` couldn't infer bond types | Inspect the master's header; if it doesn't have a Bonds section in the expected format, set components manually before `tailor()` |
| `IndexError` in `tailor()`'s bond loop | Master file uses a non-sequential atom_id ordering (rare) | Stop. The shortcut assumes sequential atom ordering within chains. |
| Output AB bond count != chain count | Bug in `tailor()` triggered | Check by hand: for a 1800-chain N=20 system, expect exactly 1800 AB bonds. |
| `target_fA` produces non-integer A-block size | E.g. fA=0.13 with N=20 → 2.6 A beads per chain | `tailor()` uses `int(N*f_A)` (truncates). For N=20, valid fA values are multiples of 0.05 (0.05, 0.10, …, 0.95). |

## What this skill does NOT do

- Run any MD. The relabeled file is functionally a starting state, equivalent to a tuned canonical.
- Verify the resulting file produces sensible morphology in production. (At equilibration time, big fA jumps from the master may produce a poorly-conditioned starting state.)
- Substitute for `fetch-bcp-canonical` when a verified ground-truth canonical exists. For fA=0.40 and 0.45 specifically, prefer `fetch-bcp-canonical` since it gives byte-exact ground truth (which will agree with the relabel up to the `bond_types` typo).
- Generate fresh master canonicals (that's a tuning cascade, separate workflow).

## Related skills

- `fetch-bcp-canonical` — produces the master file this skill consumes; should be tried first to see if the requested fA is already mapped.
- `generate-lammps-input-script` — consumes the relabeled file's basename via its `data_filename` parameter.
- `run-lammps-cascade` — runs the cascade using the relabeled file.

Workflow: `fetch-bcp-canonical` → `relabel-bcp-canonical` (only if needed) → `generate-lammps-input-script` → `run-lammps-cascade` → `visualize-bcp-simulation`.

## Reference files

- `bcp_md/src/python/bcp_md/model/lmp.py` — `Data.tailor()` at line 234. The actual relabeling logic.
- `bcp_md/src/python/bcp_md/model/lmp.py:line 280` — the known typo where `type_BB` falls back to `type_AA` if `bond_types` isn't passed. Workaround: always pass `bond_types`.
- `data6/phasemap/fA_40/data.txt` — example output of relabeling fA=0.50 → fA=0.40.
- `data6/phasemap/fA_45/data.txt` — example for fA=0.45.
