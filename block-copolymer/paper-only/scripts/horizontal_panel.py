#!/usr/bin/env python3
"""Render a single horizontal panel showing morphology at a few key
points in the cascade:

  [initial config] -> [early stage 1] -> [mid stage 1] -> [end stage 1] -> [end stage 2]

Each column is one moment in time, showing top view on top and side
view (xz) below. Columns are arranged horizontally.

Usage:
  horizontal_panel.py --run-dir <dir> --fA 0.5 [--n 5]
"""

import argparse
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_morphology import vertical_fraction
from render_snapshot import read_frames
from render_data_file import parse_data


COLOR_A = "#e8d83b"
COLOR_B = "#5a2a82"
COLOR_S = "#cccccc"


def draw_top(ax, x, y, types, Lx, Ly):
    A = (types == 1)
    B = (types == 2)
    S = (types == 3)
    if S.any():
        ax.scatter(x[S], y[S], s=0.3, c=COLOR_S, alpha=0.5, marker=".")
    ax.scatter(x[B], y[B], s=0.6, c=COLOR_B, alpha=0.4, marker=".")
    ax.scatter(x[A], y[A], s=0.6, c=COLOR_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, Ly); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])


def draw_side(ax, x, z, types, Lx, z_max):
    A = (types == 1)
    B = (types == 2)
    S = (types == 3)
    if S.any():
        ax.scatter(x[S], z[S], s=0.3, c=COLOR_S, alpha=0.5, marker=".")
    ax.scatter(x[B], z[B], s=0.6, c=COLOR_B, alpha=0.4, marker=".")
    ax.scatter(x[A], z[A], s=0.6, c=COLOR_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, z_max); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])


def column_data_initial(data_path):
    """Returns (label, x, y, z, types, Lx, Ly, fV_or_None)."""
    Lx, Ly, Lz, atoms = parse_data(data_path)
    types = atoms[:, 2].astype(int)
    x = atoms[:, 3]; y = atoms[:, 4]; z = atoms[:, 5]
    return ("initial config\n(τ = 0, pre-warmup)", x, y, z, types, Lx, Ly, None)


def column_data_dump(frame, fA, dt=0.005):
    idx, ts, box, cols, data = frame
    Lx = box[0, 1] - box[0, 0]
    Ly = box[1, 1] - box[1, 0]
    ix_type = cols.index("type")
    ix_x = cols.index("xu") if "xu" in cols else cols.index("x")
    ix_y = cols.index("yu") if "yu" in cols else cols.index("y")
    ix_z = cols.index("zu") if "zu" in cols else cols.index("z")
    types = data[:, ix_type].astype(int)
    x = np.mod(data[:, ix_x], Lx)
    y = np.mod(data[:, ix_y], Ly)
    z = data[:, ix_z]
    fV = vertical_fraction(np.column_stack((x, y, z)), types, Lx, Ly, fA)
    tau = ts * dt
    return (f"τ = {tau:,.0f}\n", x, y, z, types, Lx, Ly, fV)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--fA", type=float, required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--n", type=int, default=5,
                    help="Total number of columns including initial + final (5 or 6).")
    args = ap.parse_args()

    s1_path = os.path.join(args.run_dir, "stage1.lammpstrj")
    s2_path = os.path.join(args.run_dir, "stage2.lammpstrj")
    init_path = os.path.join(args.run_dir, "initial.data")

    if not os.path.exists(init_path):
        sys.exit(f"missing {init_path}")
    if not os.path.exists(s1_path):
        sys.exit(f"missing {s1_path}")

    f1 = read_frames(s1_path)
    f2 = read_frames(s2_path) if os.path.exists(s2_path) else []
    if not f1:
        sys.exit("no stage-1 frames")
    if not f2 and args.n > 1:
        print("warning: no stage-2 frames; using only stage 1")

    # Pick frames: initial + a few early/mid stage1 + end stage1 + end stage2
    columns = []
    columns.append(column_data_initial(init_path))

    # Choose intermediate frames so the wall of points has good time spacing
    # in *log* time -- early changes are fast, late ones slow.
    target_taus = []
    if args.n == 5:
        target_taus = [5_000.0, 50_000.0, 240_000.0, 300_000.0]
    elif args.n == 6:
        target_taus = [3_000.0, 20_000.0, 100_000.0, 240_000.0, 300_000.0]
    else:
        # Even spacing in log-tau between 1000 and 300000
        target_taus = list(np.logspace(np.log10(1000.0), np.log10(300_000.0),
                                        args.n - 1))

    def pick_closest(frames, target_tau):
        if not frames:
            return None
        ts_list = np.array([fr[1] for fr in frames])
        taus = ts_list * 0.005
        i = int(np.argmin(np.abs(taus - target_tau)))
        return frames[i]

    for tau in target_taus:
        if tau <= 240_000.0 and f1:
            fr = pick_closest(f1, tau)
        elif f2:
            fr = pick_closest(f2, tau)
        else:
            fr = pick_closest(f1, tau)
        if fr is not None:
            columns.append(column_data_dump(fr, args.fA))

    # Determine common z_max for side views
    z_max = 0.0
    for col in columns:
        _, _, _, z, types, _, _, _ = col
        z_max = max(z_max, z[types != 3].max())
    z_max = max(25.0, z_max * 1.05)

    n_cols = len(columns)
    Lx = columns[0][5]
    Ly = columns[0][6]

    # Make panel: rows = top view + side view; cols = time frames
    fig_w = 2.6 * n_cols
    fig_h = 4.5
    fig, axes = plt.subplots(2, n_cols, figsize=(fig_w, fig_h),
                              gridspec_kw=dict(
                                  height_ratios=[Ly, z_max],
                                  hspace=0.18, wspace=0.05,
                              ))

    for i, (label, x, y, z, types, Lx_i, Ly_i, fV) in enumerate(columns):
        ax_top = axes[0, i]
        ax_side = axes[1, i]
        draw_top(ax_top, x, y, types, Lx_i, Ly_i)
        draw_side(ax_side, x, z, types, Lx_i, z_max)
        title = label
        if fV is not None:
            title += f"f_V = {fV:.2f}"
        ax_top.set_title(title, fontsize=9, loc="center")
        if i == 0:
            ax_top.set_ylabel("top view\n(xy)", fontsize=9)
            ax_side.set_ylabel("side view\n(xz)", fontsize=9)

    fig.suptitle(
        "BCP thin-film cascade: morphology progression  "
        f"(fA={args.fA},  α=0,  Γ=0.50)",
        fontsize=11, y=1.02,
    )

    out = args.out or os.path.join(args.run_dir, "horizontal_panel.png")
    plt.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {out}")
    print(f"  columns ({n_cols}):")
    for i, (label, *_rest, fV) in enumerate(columns):
        clean = label.replace("\n", "  ")
        s = f"    {i+1}. {clean}"
        if fV is not None:
            s += f"  f_V={fV:.3f}"
        print(s)


if __name__ == "__main__":
    main()
