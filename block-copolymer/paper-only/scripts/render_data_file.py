#!/usr/bin/env python3
"""Render a LAMMPS data file as the same 3-view (top, xz, yz) plot used
in progress_panel.py. Useful for inspecting the random-walk initial
configuration before any MD has run.

Substrate beads (atom type 3) are drawn in light gray. A and B beads use
the same yellow / purple colour scheme as the dump renderer.
"""

import argparse
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def parse_data(path):
    with open(path) as f:
        text = f.read()
    lines = text.split("\n")

    # Header parsing
    Lx = Ly = Lz = None
    n_atoms = None
    for line in lines:
        s = line.strip()
        if s.endswith("xlo xhi"):
            xlo, xhi = map(float, s.split()[:2])
            Lx = xhi - xlo
        elif s.endswith("ylo yhi"):
            ylo, yhi = map(float, s.split()[:2])
            Ly = yhi - ylo
        elif s.endswith("zlo zhi"):
            zlo, zhi = map(float, s.split()[:2])
            Lz = zhi - zlo
        elif s.endswith(" atoms"):
            n_atoms = int(s.split()[0])

    i_atoms = next(i for i, l in enumerate(lines) if l.startswith("Atoms"))
    # find the next blank line after Atoms+1, then atoms start two lines later
    rows = []
    for line in lines[i_atoms + 2:]:
        s = line.strip()
        if not s:
            if rows:
                break
            else:
                continue
        # stop at the next section
        if s[0].isalpha():
            break
        parts = s.split()
        # atom_style molecular: id mol type x y z [ix iy iz]
        aid = int(parts[0])
        mol = int(parts[1])
        atype = int(parts[2])
        x, y, z = float(parts[3]), float(parts[4]), float(parts[5])
        rows.append((aid, mol, atype, x, y, z))

    arr = np.array(rows)
    return Lx, Ly, Lz, arr


def render(path, out_path, dpi=120):
    Lx, Ly, Lz, atoms = parse_data(path)
    aid = atoms[:, 0].astype(int)
    atype = atoms[:, 2].astype(int)
    x = atoms[:, 3]
    y = atoms[:, 4]
    z = atoms[:, 5]

    A = atype == 1
    B = atype == 2
    S = atype == 3

    color_A = "#e8d83b"
    color_B = "#5a2a82"
    color_S = "#cccccc"
    ms = 1.0

    z_max = max(25.0, z[atype != 3].max() * 1.05)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5),
                              gridspec_kw=dict(width_ratios=[1, 1, 1]))

    ax = axes[0]
    ax.scatter(x[S], y[S], s=ms * 0.5, c=color_S, alpha=0.6, marker=".")
    ax.scatter(x[B], y[B], s=ms, c=color_B, alpha=0.5, marker=".")
    ax.scatter(x[A], y[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, Ly); ax.set_aspect("equal")
    ax.set_title("top view (xy)")
    ax.set_xlabel("x [sigma]"); ax.set_ylabel("y [sigma]")

    ax = axes[1]
    ax.scatter(x[S], z[S], s=ms * 0.5, c=color_S, alpha=0.6, marker=".")
    ax.scatter(x[B], z[B], s=ms, c=color_B, alpha=0.5, marker=".")
    ax.scatter(x[A], z[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Lx); ax.set_ylim(0, z_max); ax.set_aspect("equal")
    ax.set_title("side view (xz)")
    ax.set_xlabel("x"); ax.set_ylabel("z")

    ax = axes[2]
    ax.scatter(y[S], z[S], s=ms * 0.5, c=color_S, alpha=0.6, marker=".")
    ax.scatter(y[B], z[B], s=ms, c=color_B, alpha=0.5, marker=".")
    ax.scatter(y[A], z[A], s=ms, c=color_A, alpha=0.85, marker=".")
    ax.set_xlim(0, Ly); ax.set_ylim(0, z_max); ax.set_aspect("equal")
    ax.set_title("side view (yz)")
    ax.set_xlabel("y"); ax.set_ylabel("z")

    n_A = int(A.sum())
    n_B = int(B.sum())
    n_S = int(S.sum())
    fig.suptitle(f"Initial configuration  ({path})\n"
                 f"box {Lx:.1f} x {Ly:.1f} x {Lz:.1f} sigma  |  "
                 f"A: {n_A}  B: {n_B}  S: {n_S}",
                 fontsize=10, y=0.99)

    plt.tight_layout()
    plt.savefig(out_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {out_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="LAMMPS data file")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    render(args.data, args.out)


if __name__ == "__main__":
    main()
