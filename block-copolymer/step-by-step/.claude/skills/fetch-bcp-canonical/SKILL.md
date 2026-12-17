---
name: fetch-bcp-canonical
description: Ensure a tuned canonical initial-config data file (data_pure_*.txt) for a given fA is available on disk, downloading from Dropbox if needed. Use whenever a new BCP simulation needs an initial atomic configuration — when the user asks to "set up a run for fA=X", "use the canonical for fA=X", "fetch the data file for fA=X", or whenever Claude is composing a simulation pipeline mid-task and needs a data_*.txt to feed into in.equil.txt. Resolves fA → corpus path, checks local cache, downloads via dropbox_download.py if missing, optionally stages the file into a target directory with a chosen filename. Does not generate fresh data files via the random walker (out of scope), does not generate input scripts, does not run simulations.
---

# fetch-bcp-canonical

Ensure the tuned canonical for a given fA is present locally; optionally stage a copy into a run directory.

## When to use

- The user asks to set up a simulation at a specific fA.
- Another skill (e.g. `run-lammps-cascade`) needs a `data_*.txt` and the user hasn't provided one.
- Mid-task, Claude needs to feed an initial config into the pipeline.

Do NOT use for:
- Generating a fresh data file from scratch (that requires the C++ random walker + a tuning cascade — out of scope).
- Generating data files for fA values not in the table below (would need bead-relabeling from a nearby canonical or a fresh tuning pass).
- Anything other than ensuring the data file is on disk and (optionally) copied into a run directory.

## fA → canonical mapping

These canonicals are byte-verified against per-run `equil_0/data.txt` files in the corpus.

| fA | Corpus path | md5 | Notes |
|---|---|---|---|
| 0.25 | `/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_3.txt` | `44b79e3c75d4c2fe5c8074975a2ae45a` | independent lineage; thinner z-slab suited to cylinders |
| 0.40 | `/data6/phasemap/fA_40/data.txt` | `ed90e4242a81cf29ebc6f3167741be52` | bead-relabeled from fA=0.50 master (8/12 split per chain) |
| 0.45 | `/data6/phasemap/fA_45/data.txt` | `be6962a2e91575f49d8ef0fde3c8e6e0` | bead-relabeled from fA=0.50 master (9/11 split) |
| 0.50 | `/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_2.txt` | `1bbbdd472c16b310ba3e0c09c4ca3ae0` | the master; tuned via blend pipeline |

For fA=0.30 and fA=0.35: not yet mapped. Likely also bead-relabels of the fA=0.50 master, but we haven't located the canonical files. If a user asks for one of these, say so explicitly and offer to either (a) search `paths.txt` further, or (b) bead-relabel from the fA=0.50 master.

## Inputs the caller must supply

- `fA` — A-block fraction (one of 0.25, 0.40, 0.45, 0.50).

Optional:
- `out_dir` — if set, stage a copy of the canonical into this directory.
- `target_name` — filename for the staged copy. Must match the `read_data` line in any `in.equil.txt` that will consume it. Defaults to the canonical's original basename.

## Prerequisites (verify at start)

```bash
test -f dropbox_download.py
test -f .env && grep -q '^DROPBOX_TOKEN=' .env
test -f paths.txt   # used to recover the Dropbox shared link from line 1
command -v python
```

If any of these is missing, stop and tell the user — those are project-wide assumptions documented in `CLAUDE.md`.

## Recipe

Three things, in order:

### 1. Resolve fA → corpus path + expected md5

Use the table above. If the requested fA isn't present, stop and tell the user.

### 2. Check local cache; download if missing or stale

```bash
LOCAL_PATH="downloads${CORPUS_PATH}"

if [ -f "$LOCAL_PATH" ]; then
    actual=$(md5sum "$LOCAL_PATH" | awk '{print $1}')
    if [ "$actual" = "$EXPECTED_MD5" ]; then
        echo "Already on disk, verified."
    else
        echo "Local hash mismatch; re-downloading."
        rm -f "$LOCAL_PATH"
    fi
fi

if [ ! -f "$LOCAL_PATH" ]; then
    LINK=$(head -1 paths.txt)   # Dropbox shared link is line 1 of paths.txt
    export $(grep DROPBOX_TOKEN .env)
    python dropbox_download.py "$LINK" \
        --token "$DROPBOX_TOKEN" \
        --path "$CORPUS_PATH" \
        --output-dir downloads
fi

# Verify
actual=$(md5sum "$LOCAL_PATH" | awk '{print $1}')
[ "$actual" = "$EXPECTED_MD5" ] || { echo "md5 mismatch after download"; exit 1; }
```

### 3. Optional — stage into target directory

```bash
if [ -n "$OUT_DIR" ]; then
    mkdir -p "$OUT_DIR"
    TARGET=${TARGET_NAME:-$(basename "$LOCAL_PATH")}
    cp "$LOCAL_PATH" "$OUT_DIR/$TARGET"
    echo "Staged → $OUT_DIR/$TARGET"
fi
```

The full sequence in one shell call (assumes the working directory is the project root):

```bash
# Example: get the fA=0.25 canonical and stage it as data_pure_X.txt
CORPUS_PATH=/home/suwonbae/Documents/bcp_md/examples/ingredients/data_pure_3.txt
EXPECTED_MD5=44b79e3c75d4c2fe5c8074975a2ae45a
LOCAL_PATH=downloads${CORPUS_PATH}
OUT_DIR=new_run_fA25
TARGET_NAME=data_pure_X.txt

if [ ! -f "$LOCAL_PATH" ] || [ "$(md5sum "$LOCAL_PATH" | awk '{print $1}')" != "$EXPECTED_MD5" ]; then
    LINK=$(head -1 paths.txt)
    export $(grep DROPBOX_TOKEN .env)
    python dropbox_download.py "$LINK" --token "$DROPBOX_TOKEN" \
        --path "$CORPUS_PATH" --output-dir downloads
fi

mkdir -p "$OUT_DIR"
cp "$LOCAL_PATH" "$OUT_DIR/$TARGET_NAME"
```

## Failure modes

| Symptom | Diagnosis | Fix |
|---|---|---|
| `expired_access_token` from Dropbox | Token in `.env` has expired (~4-hour lifetime) | Ask the user to refresh `DROPBOX_TOKEN` in `.env`. |
| `401 Unauthorized` | Token invalid or expired | Same as above. |
| md5 mismatch after download | Wrong file at the corpus path, or the canonical was rotated | Stop. Tell the user; the table in this skill may be stale. |
| `paths.txt` not found | Project layout violated | Stop. Tell the user we're not at the project root. |
| Skill called with unmapped fA (e.g. 0.30) | No canonical recorded yet | Tell the user; offer to (a) hunt for it in `paths.txt`, or (b) bead-relabel from a nearby canonical. |

## What this skill does NOT do

- Generate fresh data files from scratch.
- Bead-relabel one canonical into another fA composition (separate concern; conceptually small but not yet covered).
- Generate `in.equil.txt`.
- Run simulations.
- Render dumps.

## Related skills

- `generate-lammps-input-script` — produces the `in.equil.txt` that consumes the data file this skill stages.
- `run-lammps-cascade` — invokes LAMMPS using both files.
- `visualize-bcp-simulation` — renders dumps once the cascade has produced them.

Together: `fetch-bcp-canonical` → `generate-lammps-input-script` → `run-lammps-cascade` → `visualize-bcp-simulation`. Each skill owns exactly one step.

## Reference files

- `dropbox_download.py` — project-root downloader. Takes `--token`, `--path` (one or more), `--output-dir`.
- `.env` — holds `DROPBOX_TOKEN`. Refresh when expired.
- `paths.txt` — line 1 is the Dropbox shared-folder link.
- `downloads/` — local mirror of the corpus.
- `bcp_md/examples/ingredients/data_pure_{1,2,3}.txt` — package-level canonicals.
- `data6/phasemap/fA_NN/data.txt` — bucket-level canonicals for non-package fA values.
