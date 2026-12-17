#!/usr/bin/env python3
"""Build a single progress panel image showing the morphology at each
saved stage of a cascade.

For a stage 1 + stage 2 trajectory, picks N evenly-spaced frames from
each, renders a side-by-side row of (top, side-xz, side-yz) views per
frame, and stitches them into a large PNG. Also overlays the timestep,
the simulation tau (= step * 0.005), and the running f_V.

Usage:
  progress_panel.py --run-dir <dir> --fA 0.5 --out panel.png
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


def pick_frames(frames, n):
    if len(frames) <= n:
        return frames
    idx = np.linspace(0, len(frames) - 1, n).round().astype(int)
    return [frames[i] for i in idx]


def axes_grid(n_rows, n_cols, scale=4.0, w_ratios=(1.0, 1.0, 1.0)):
    fig = plt.figure(figsize=(scale * sum(w_ratios), scale * n_rows))
    gs = fig.add_gridspec(n_rows, n_cols, width_ratios=w_ratios,
                          hspace=0.35, wspace=0.10)
    return fig, gs


def render_row(fig, gs, row, frame, fA, label_prefix, dt=0.005):
    idx, ts, box, cols, data = frame
    Lx = box[0, 1] - box[0, 0]
    Ly = box[1, 1] - box[1, 0]

    ix_type = cols.index("type")
    ix_x = cols.index("xu") if "xu" in cols else cols.index("x")
    ix_y = cols.index("yu") if "yu" in cols else cols.index("y")
    ix_z = cols.index("zu") if "zu" in cols else cols.index("z")

    t = data[:, ix_type].astype(int)
    x = np.mod(data[:, ix_x], Lx)
    y = np.mod(data[:, ix_y], Ly)
    z = data[:, ix_z]

    A = (t == 1)
    B = (t == 2)

    fV = vertical_fraction(np.column_stack((x, y, z)), t, Lx, Ly, fA)
    tau = ts * dt

    color_A = "#e8d83b"
    color_B = "#5a2a82"
    ms = 1.0

    # Top view
    ax = fig.add_subplot(gs[row, 0])
    ax.scatter(x[B], y[B], s=ms, c=color_B, alpha=0.3, marker=".")
    ax.scatter(x[A], y[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, Ly); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{label_prefix}  step {ts}  t = {tau:.0f}τ  f_V = {fV:.2f}",
                 fontsize=10, loc="left")
    if row == 0:
        ax.set_ylabel("top view (xy)", fontsize=9)

    z_max = max(20.0, z[t > 0].max() * 1.05)

    # Side xz
    ax = fig.add_subplot(gs[row, 1])
    ax.scatter(x[B], z[B], s=ms, c=color_B, alpha=0.3, marker=".")
    ax.scatter(x[A], z[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, z_max); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    if row == 0:
        ax.set_ylabel("side xz", fontsize=9)

    # Side yz
    ax = fig.add_subplot(gs[row, 2])
    ax.scatter(y[B], z[B], s=ms, c=color_B, alpha=0.3, marker=".")
    ax.scatter(y[A], z[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Ly); ax.set_ylim(0, z_max); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    if row == 0:
        ax.set_ylabel("side yz", fontsize=9)

    return fV, tau


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--fA", type=float, required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--n-stage1", type=int, default=6,
                    help="number of stage-1 frames to show")
    ap.add_argument("--n-stage2", type=int, default=4,
                    help="number of stage-2 frames to show")
    ap.add_argument("--dt", type=float, default=0.005)
    args = ap.parse_args()

    s1 = os.path.join(args.run_dir, "stage1.lammpstrj")
    s2 = os.path.join(args.run_dir, "stage2.lammpstrj")

    rows = []
    summary = []

    if os.path.exists(s1) and os.path.getsize(s1) > 0:
        f1 = read_frames(s1)
        chosen1 = pick_frames(f1, args.n_stage1)
        for f in chosen1:
            rows.append(("stage 1 (T=1.2)", f))

    if os.path.exists(s2) and os.path.getsize(s2) > 0:
        f2 = read_frames(s2)
        chosen2 = pick_frames(f2, args.n_stage2)
        for f in chosen2:
            rows.append(("stage 2 (T=0.8)", f))

    if not rows:
        print("No frames yet -- nothing to render.", file=sys.stderr)
        return

    n_rows = len(rows)
    fig, gs = axes_grid(n_rows, 3, scale=4.0)
    for i, (label, frame) in enumerate(rows):
        fV, tau = render_row(fig, gs, i, frame, args.fA, label, dt=args.dt)
        summary.append((label, frame[1], tau, fV))

    fig.suptitle(
        f"BCP thin-film morphology cascade  (fA={args.fA}, alpha=0, Gamma=0.5)\n"
        f"Bae-Noack-Yager 2023 protocol",
        fontsize=11, y=0.995,
    )
    out = args.out or os.path.join(args.run_dir, "progress_panel.png")
    plt.savefig(out, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {out}")
    print()
    print(f"  {'stage':<22}  {'step':>10}  {'tau':>10}  {'fV':>6}")
    for label, ts, tau, fV in summary:
        print(f"  {label:<22}  {ts:>10d}  {tau:>10.1f}  {fV:>6.3f}")


if __name__ == "__main__":
    main()
