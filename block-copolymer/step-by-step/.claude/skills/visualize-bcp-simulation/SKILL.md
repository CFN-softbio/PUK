---
name: visualize-bcp-simulation
description: Render a photorealistic snapshot or animation of a LAMMPS dump from the suwonbae block-copolymer corpus using VMD. Use whenever a molecular configuration would help — when the user explicitly asks to "visualize", "show", "render", "see", or "make a snapshot of" a simulation, AND mid-task whenever Claude needs to verify a morphology, inspect an intermediate frame, sanity-check a parameter sweep, debug an unexpected result, or include a visual in a response. Trigger on any LAMMPS dump file (dump.*, .lammpstrj) the caller has on disk. Does not locate runs, download files, or compose multi-panel figures — caller provides the dump path and (optionally) which Tcl script to use; this skill produces one PNG (or MPG for the movie scripts). Picks an appropriate Tcl from vmdscripts/ based on the intent: perspective.tcl for figure-quality snapshots, single.tcl for top/bottom/side views, movie_evol.tcl for trajectory animation, etc.
---

# visualize-bcp-simulation

Render a single LAMMPS dump (or trajectory) from the suwonbae block-copolymer corpus to PNG/MPG via VMD's TachyonInternal renderer.

## Inputs

- `dump_path` — absolute path to a LAMMPS dump (e.g. `dump.10000000`). Must exist locally.
- `tcl_path` — absolute path to the VMD Tcl script. Optional; if omitted, default to `perspective.tcl` based on the intent table below.
- `output_path` — absolute path for the resulting `.png` (or `.mpg` for movie scripts). Optional; default to `<dump_dir>/<tcl_basename>.png`.
- `blend_flag` — `0` (pure BCP), `1` (blend), `L`, or `I`. Selects the color/representation branch inside the Tcl. Optional; if omitted, infer from atom types in the dump (see "Inferring blend_flag" below).

## Tcl script selection

If `tcl_path` is not provided, pick one from the corpus's `vmdscripts/` based on intent:

| User intent | Script | Output |
|---|---|---|
| Default; "snapshot", "figure", "publication-quality" | `perspective.tcl` | one PNG, QuickSurf perspective view |
| "top/bottom/side views" or "all six views" | `single.tcl` | six PNGs: `top`, `bottom`, `side+`, `side-`, `top_1`, `top_2` |
| "side view of a slice", "specific x/z range" | `single_side.tcl` | one PNG, sliced |
| "evolution", "trajectory animation" | `movie_evol.tcl` (or `movie_evol2.tcl`) | one MPG |
| "rotation", "spin around z-axis" | `movie_zrotate.tcl` | one MPG |
| "cross-section sweep", "cutting plane" | `movie_cut.tcl` or `movie_grow.tcl` | one MPG |

If intent is unclear, ask the user which view they want before rendering.

## Prerequisites (check at start, fail fast if missing)

```bash
command -v vmd            # else: conda create -n vmd -c conda-forge vmd imagemagick -y && conda activate vmd
command -v xvfb-run       # else: sudo apt install xvfb
command -v convert        # bundled with imagemagick
```

If `vmd` is missing, install via conda-forge — it ships VMD 1.9.3 with pbctools and TachyonInternal, which is sufficient for every Tcl in the corpus.

## Step 1 — Patch the Tcl's pbctools path (idempotent)

Many Tcl scripts in `vmdscripts/` contain a placeholder `set dir pbctools-directory`. Replace with the real path before running:

```bash
PBCDIR=$(find "$CONDA_PREFIX/lib/vmd" -type d -name 'pbctools*' | head -1)
# For UIUC install: PBCDIR=$(find /usr/local/lib/vmd -type d -name 'pbctools*' | head -1)

if grep -q 'set dir pbctools-directory' "$tcl_path"; then
  sed -i "s|set dir pbctools-directory|set dir $PBCDIR|" "$tcl_path"
fi
```

Apply only if the placeholder is still there. Patching is the only modification this skill makes to a Tcl script — never edit anything else.

## Step 2 — Run VMD

This exact invocation works. Other combinations silently fail (see "Failure modes").

```bash
cd "$(dirname "$dump_path")"
xvfb-run -a --server-args="-screen 0 1600x1200x24" \
  vmd -dispdev win -args "$blend_flag" "$(basename "$dump_path")" < "$tcl_path"
```

Non-negotiable:
- **`xvfb-run`** — VMD opens a GL context for QuickSurf mesh generation even in "headless" mode.
- **`-dispdev win`** — `text` silently skips the `render` call; `openglpbuffer` errors out under Xvfb.
- **`< "$tcl_path"`** — pipe the script via stdin. `-e "$tcl_path"` loads the script but does not execute the final `render` line in the corpus's Tcls.

Render time is typically 30–120 s per panel for ~50k atom systems on CPU.

## Step 3 — Convert output

VMD's `render TachyonInternal $savepath/<name>` writes a Targa file with **no extension**. Rename, then convert:

```bash
# perspective.tcl writes "perspective"; single.tcl writes "top", "bottom", "side+", "side-", "top_1", "top_2"
mv "$output_name" "$output_name.tga"
convert "$output_name.tga" "$output_path"
```

ImageMagick relies on the file extension to pick a decoder; `.tga` is required.

For `single.tcl`, repeat for all six output names. For `movie_*.tcl`, the output is already an `.mpg` — no conversion step needed.

## Inferring `blend_flag` from a dump

If the caller didn't specify, look at the unique atom types:

```bash
awk '/^ITEM: ATOMS/{h=1; next} h{print $3}' "$dump_path" | sort -u
# 1 2 3 4         → blend_flag=0 (pure BCP: 1/2 polymer, 3/4 substrate)
# 1 2 3 4 5 6     → blend_flag=1 (blend: 1/3 → A, 2/4 → B, 5/6 → substrate)
```

`L` and `I` are special color schemes (lamellar-only / inverted) — only use if the user explicitly requests them.

## Benign warnings (report briefly, don't treat as errors)

- `ERROR) MolAtom … Exceeded maximum number of bonds (12)` — VMD auto-bonder is over-aggressive on dense polymer melts. QuickSurf isosurface unaffected.
- `libGL.so.1: no version information available` — conda/system libGL minor mismatch.
- `WARNING: The convert command is deprecated in IMv7` — `convert` still works.

## Failure modes

| Symptom | Diagnosis | Fix |
|---|---|---|
| VMD says `Exiting normally`, no output file | Used `-dispdev text` or `-e` | Use `-dispdev win < $tcl` |
| `X-Windows GLX/OpenGL Pbuffer creation failure` | Tried `-dispdev openglpbuffer` | Use `-dispdev win` |
| `pkgIndex.tcl not found` | pbctools placeholder unpatched | Step 1 |
| `convert: no decode delegate for this image format` | Output file has no `.tga` extension | `mv` rename first |
| VMD hangs at "connect to display" | Missing `xvfb-run` | Prefix with `xvfb-run -a` |
| `pbctools` errors when sourcing | Wrong VMD plugin path | Re-run the `find` from Step 1 |

## Reference end-to-end invocation

```bash
conda activate vmd

DUMP=/abs/path/to/dump.10000000
TCL=/abs/path/to/vmdscripts/perspective.tcl
OUT=/abs/path/to/snapshot.png
BLEND=0  # or auto-detect

# Patch pbctools (one-time)
PBCDIR=$(find "$CONDA_PREFIX/lib/vmd" -type d -name 'pbctools*' | head -1)
if grep -q 'set dir pbctools-directory' "$TCL"; then
  sed -i "s|set dir pbctools-directory|set dir $PBCDIR|" "$TCL"
fi

# Render
cd "$(dirname "$DUMP")"
xvfb-run -a --server-args="-screen 0 1600x1200x24" \
  vmd -dispdev win -args "$BLEND" "$(basename "$DUMP")" < "$TCL"

# Convert (perspective.tcl writes a file named "perspective")
mv perspective perspective.tga
convert perspective.tga "$OUT"
```

## What this skill does NOT do

- Locate dumps in `paths.txt` or the corpus.
- Download files from Dropbox.
- Compose multi-panel figures or sweeps.
- Pick parameters across runs.
- Edit Tcl scripts beyond the pbctools path patch in Step 1.

The caller handles all of the above before invoking this skill.
