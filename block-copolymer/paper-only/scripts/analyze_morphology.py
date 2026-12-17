#!/usr/bin/env python3
"""Compute the vertical fraction f_V from a LAMMPS dump (Bae 2023, eq. 8).

f_V = sum_xy [ A(x,y) AND NOT B(x,y) ] / (Lx * Ly) / fA

A(x,y) is a 2D map (projected along z) of where any minority-A bead exists.
B(x,y) is the same for the majority. The intersection of A with the
complement of B counts areas exclusively populated by A through the entire
film thickness -- i.e. vertical structures. Normalising by fA gives f_V on
[0, 1] with f_V = 1 for a perfectly vertical morphology.

Reads any LAMMPS 'custom' dump with columns id mol type xu yu zu (or x y z).
"""

import argparse
import json
import os
import sys

import numpy as np


def read_dump_frames(path):
    """Yield (timestep, box, atoms_array) for each frame.

    atoms_array has columns matching the ITEM: ATOMS line.
    """
    with open(path) as f:
        line = f.readline()
        while line:
            if line.startswith("ITEM: TIMESTEP"):
                ts = int(f.readline().strip())
                f.readline()  # ITEM: NUMBER OF ATOMS
                n = int(f.readline().strip())
                f.readline()  # ITEM: BOX BOUNDS ...
                box = np.array([list(map(float, f.readline().split())) for _ in range(3)])
                header = f.readline().strip()  # ITEM: ATOMS ...
                cols = header.split()[2:]
                data = np.empty((n, len(cols)))
                for i in range(n):
                    data[i] = list(map(float, f.readline().split()))
                yield ts, box, cols, data
                line = f.readline()
            else:
                line = f.readline()


def vertical_fraction(positions, types, Lx, Ly, fA, grid=128, type_A=1, type_B=2):
    """Compute f_V from per-bead positions and types.

    grid  -- resolution of the (x,y) projection
    """
    # Wrap into [0, L) for projection
    x = np.mod(positions[:, 0], Lx)
    y = np.mod(positions[:, 1], Ly)

    A_map = np.zeros((grid, grid), dtype=bool)
    B_map = np.zeros((grid, grid), dtype=bool)

    ix = np.clip((x / Lx * grid).astype(int), 0, grid - 1)
    iy = np.clip((y / Ly * grid).astype(int), 0, grid - 1)

    is_A = types == type_A
    is_B = types == type_B
    np.add.at(A_map, (ix[is_A], iy[is_A]), True)
    np.add.at(B_map, (ix[is_B], iy[is_B]), True)

    vertical = A_map & ~B_map
    area_v = vertical.sum() / (grid * grid)  # fraction of (x,y) plane that is "vertical"
    if fA <= 0:
        return 0.0
    return area_v / fA


def analyze_dump(path, fA, grid=128, type_A=1, type_B=2):
    """Return list of dicts: {timestep, fV, n_polymer, Lx, Ly, Lz}."""
    out = []
    for ts, box, cols, data in read_dump_frames(path):
        Lx = box[0, 1] - box[0, 0]
        Ly = box[1, 1] - box[1, 0]
        Lz = box[2, 1] - box[2, 0]
        ix_type = cols.index("type")
        # accept either xu/yu/zu or x/y/z
        if "xu" in cols:
            ix_x, ix_y, ix_z = cols.index("xu"), cols.index("yu"), cols.index("zu")
        else:
            ix_x, ix_y, ix_z = cols.index("x"), cols.index("y"), cols.index("z")
        types = data[:, ix_type].astype(int)
        pos = data[:, [ix_x, ix_y, ix_z]]
        # restrict to polymer types
        mask = (types == type_A) | (types == type_B)
        fV = vertical_fraction(pos[mask], types[mask], Lx, Ly, fA, grid=grid,
                               type_A=type_A, type_B=type_B)
        out.append(dict(timestep=ts, fV=fV, Lx=Lx, Ly=Ly, Lz=Lz, n_atoms=int(mask.sum())))
        print(f"  ts={ts:>10d}  fV={fV:.4f}", file=sys.stderr)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", required=True, action="append",
                    help="One or more LAMMPS trajectory files; pass --dump multiple times.")
    ap.add_argument("--fA", type=float, required=True)
    ap.add_argument("--out", default=None,
                    help="Output JSON path; defaults to <first dump>.fV.json")
    ap.add_argument("--grid", type=int, default=128)
    args = ap.parse_args()

    rows = []
    for d in args.dump:
        rows.extend(analyze_dump(d, args.fA, grid=args.grid))

    out = args.out or (args.dump[0] + ".fV.json")
    with open(out, "w") as f:
        json.dump(dict(fA=args.fA, grid=args.grid, rows=rows), f, indent=2)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
