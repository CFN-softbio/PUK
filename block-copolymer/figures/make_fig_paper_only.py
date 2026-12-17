#!/usr/bin/env python3
"""Rebuild the paper-only regime morphology figure with legible labels."""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parent.parent
BUILD = REPO / "paper-only"
RUN = BUILD / "runs" / "fA0.50_a0.00_G0.50"
OUT = Path(__file__).resolve().parent / "bcp_regime_paper_only.png"

sys.path.insert(0, str(BUILD / "scripts"))
from analyze_morphology import vertical_fraction          # noqa: E402
from render_snapshot import read_frames                    # noqa: E402
from render_data_file import parse_data                    # noqa: E402

COLOR_A = "#e8d83b"
COLOR_B = "#5a2a82"
COLOR_S = "#cccccc"
DT = 0.005
FA = 0.5

TITLE_FS = 17
ROWLAB_FS = 17
SUPTITLE_FS = 21

# (file, frame index within that file) chosen to give tau = 5k, 50k, 240k, 300k
TARGETS = [
    ("stage1.lammpstrj", 4),    # ts  1,000,000 -> tau   5,000
    ("stage1.lammpstrj", 49),   # ts 10,000,000 -> tau  50,000
    ("stage1.lammpstrj", 239),  # ts 48,000,000 -> tau 240,000
    ("stage2.lammpstrj", 59),   # ts 60,000,000 -> tau 300,000
]


def draw(ax, h, v, types, hmax, vmax):
    for sel, color, size, alpha in ((types == 3, COLOR_S, 0.3, 0.5),
                                    (types == 2, COLOR_B, 0.6, 0.4),
                                    (types == 1, COLOR_A, 0.6, 0.85)):
        if sel.any():
            ax.scatter(h[sel], v[sel], s=size, c=color, alpha=alpha, marker=".")
    ax.set_xlim(0, hmax)
    ax.set_ylim(0, vmax)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def main():
    columns = []

    Lx, Ly, Lz, atoms = parse_data(str(RUN / "initial.data"))
    columns.append(("initial config\n" + r"$\tau = 0$ (pre-warmup)",
                    atoms[:, 3], atoms[:, 4], atoms[:, 5],
                    atoms[:, 2].astype(int), Lx, Ly, None))

    for fname, idx in TARGETS:
        frames = read_frames(str(RUN / fname), frame_indices={idx})
        if not frames:
            sys.exit(f"frame {idx} not found in {fname}")
        _, ts, box, cols, data = frames[0]
        lx = box[0, 1] - box[0, 0]
        ly = box[1, 1] - box[1, 0]
        it = cols.index("type")
        ix = cols.index("xu") if "xu" in cols else cols.index("x")
        iy = cols.index("yu") if "yu" in cols else cols.index("y")
        iz = cols.index("zu") if "zu" in cols else cols.index("z")
        types = data[:, it].astype(int)
        x = np.mod(data[:, ix], lx)
        y = np.mod(data[:, iy], ly)
        z = data[:, iz]
        fV = vertical_fraction(np.column_stack((x, y, z)), types, lx, ly, FA)
        tau = ts * DT
        columns.append((rf"$\tau$ = {tau:,.0f}", x, y, z, types, lx, ly, fV))
        print(f"  {fname} idx={idx} ts={ts:,} tau={tau:,.0f} fV={fV:.3f}")

    z_max = max(c[3][c[4] != 3].max() for c in columns)
    z_max = max(25.0, z_max * 1.05)

    n = len(columns)
    Ly0 = columns[0][6]
    fig, axes = plt.subplots(2, n, figsize=(3.6 * n, 6.0), facecolor="white",
                             gridspec_kw=dict(height_ratios=[Ly0, z_max],
                                              hspace=0.16, wspace=0.05))

    for i, (label, x, y, z, types, lx, ly, fV) in enumerate(columns):
        draw(axes[0, i], x, y, types, lx, ly)
        draw(axes[1, i], x, z, types, lx, z_max)
        title = label if fV is None else label + "\n" + rf"$f_V$ = {fV:.2f}"
        axes[0, i].set_title(title, fontsize=TITLE_FS, pad=9, linespacing=1.4)
        if i == 0:
            axes[0, i].set_ylabel("top view\n(xy)", fontsize=ROWLAB_FS)
            axes[1, i].set_ylabel("side view\n(xz)", fontsize=ROWLAB_FS)

    fig.suptitle(r"Paper only: morphology progression  "
                 r"($f_A = 0.50$,  $\alpha = 0$,  $\Gamma = 0.50$)",
                 fontsize=SUPTITLE_FS, y=1.02)
    fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
