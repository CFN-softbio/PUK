#!/usr/bin/env python3
"""Render a quick PNG of polymer beads from a LAMMPS dump frame.

Plots three views:
  - top view (x,y), A in yellow, B in purple (same colour scheme as the
    paper).
  - side view (x,z), to see the layering.
  - side view (y,z).

Picks frames by index or by all frames in a dump.
"""

import argparse
import os
import sys

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_frames(path, frame_indices=None):
    frames = []
    with open(path) as f:
        line = f.readline()
        idx = 0
        while line:
            if line.startswith("ITEM: TIMESTEP"):
                ts = int(f.readline().strip())
                f.readline()  # NUMBER
                n = int(f.readline().strip())
                f.readline()  # BOX BOUNDS
                box = np.array([list(map(float, f.readline().split())) for _ in range(3)])
                header = f.readline().strip()
                cols = header.split()[2:]
                data = np.empty((n, len(cols)))
                for i in range(n):
                    data[i] = list(map(float, f.readline().split()))
                if frame_indices is None or idx in frame_indices:
                    frames.append((idx, ts, box, cols, data))
                idx += 1
                line = f.readline()
            else:
                line = f.readline()
    return frames


def render(frame, out_path, types_A=1, types_B=2):
    idx, ts, box, cols, data = frame
    Lx = box[0, 1] - box[0, 0]
    Ly = box[1, 1] - box[1, 0]
    Lz = box[2, 1] - box[2, 0]

    ix_type = cols.index("type")
    if "xu" in cols:
        ix_x, ix_y, ix_z = cols.index("xu"), cols.index("yu"), cols.index("zu")
    else:
        ix_x, ix_y, ix_z = cols.index("x"), cols.index("y"), cols.index("z")
    t = data[:, ix_type].astype(int)
    x = np.mod(data[:, ix_x], Lx)
    y = np.mod(data[:, ix_y], Ly)
    z = data[:, ix_z]
    A = t == types_A
    B = t == types_B

    fig, axes = plt.subplots(1, 3, figsize=(15, 5),
                              gridspec_kw=dict(width_ratios=[1, 1, 1]))
    ms = 1.5

    ax = axes[0]
    ax.scatter(x[B], y[B], s=ms, c="#5a2a82", alpha=0.35, marker=".")
    ax.scatter(x[A], y[A], s=ms, c="#e8d83b", alpha=0.9, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, Ly); ax.set_aspect("equal")
    ax.set_title(f"top view  (timestep {ts})")
    ax.set_xlabel("x [sigma]"); ax.set_ylabel("y [sigma]")

    ax = axes[1]
    ax.scatter(x[B], z[B], s=ms, c="#5a2a82", alpha=0.35, marker=".")
    ax.scatter(x[A], z[A], s=ms, c="#e8d83b", alpha=0.9, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, max(20, z[t > 0].max() * 1.05)); ax.set_aspect("equal")
    ax.set_title(f"side view xz")
    ax.set_xlabel("x"); ax.set_ylabel("z")

    ax = axes[2]
    ax.scatter(y[B], z[B], s=ms, c="#5a2a82", alpha=0.35, marker=".")
    ax.scatter(y[A], z[A], s=ms, c="#e8d83b", alpha=0.9, marker=".")
    ax.set_xlim(0, Ly); ax.set_ylim(0, max(20, z[t > 0].max() * 1.05)); ax.set_aspect("equal")
    ax.set_title(f"side view yz")
    ax.set_xlabel("y"); ax.set_ylabel("z")

    plt.tight_layout()
    plt.savefig(out_path, dpi=120)
    plt.close(fig)
    print(f"  wrote {out_path}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--every-nth", type=int, default=1,
                    help="render every Nth frame (default 1 = all).")
    ap.add_argument("--prefix", default="frame")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    frames = read_frames(args.dump)
    rendered = 0
    for f in frames:
        idx = f[0]
        if idx % args.every_nth != 0:
            continue
        out_path = os.path.join(args.out_dir, f"{args.prefix}_{idx:04d}_ts{f[1]:010d}.png")
        render(f, out_path)
        rendered += 1
    print(f"Rendered {rendered} frames", file=sys.stderr)


if __name__ == "__main__":
    main()
