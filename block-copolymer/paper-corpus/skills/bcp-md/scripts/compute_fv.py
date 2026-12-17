#!/usr/bin/env python3
"""
Compute paper's vertical fraction fv for one simulation leaf.

Faithful to autonomous/Autonomous/digit.py:TRJ2FFT.TRJ2fractionalarea, with the
leaf's `fA` inferred from its parent path (`fA_25/alpha_*/Gamma_*/s_*`) when not
passed explicitly. Writes `<leaf>/results/fractional_area.txt`.

Usage:
    compute_fv.py /data6/phasemap/fA_25/alpha_-0.5/Gamma_0.325/s_1/equil_3_quench_0
    compute_fv.py <leaf> --fA 0.5 --dumps "dump.9960000 dump.9970000 ... dump.10000000"
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import lmfit
from scipy import stats


def infer_fA(leaf: Path) -> float:
    for part in leaf.parts:
        m = re.fullmatch(r"fA_(\d+)", part)
        if m:
            return int(m.group(1)) / 100.0
    raise ValueError(f"could not infer fA from path {leaf} — pass --fA")


def load_trj(infile: Path):
    with infile.open() as f:
        for _ in range(5):
            f.readline()
        box = []
        for _ in range(3):
            line = f.readline().split()
            box.append([float(line[0]), float(line[1])])
    trj = np.loadtxt(infile, skiprows=9)
    trj = trj[np.argsort(trj[:, 0])]
    trj[:, 5] -= box[2][0]
    return trj, box


def count_2D(trj, box, delta):
    binx = np.linspace(box[0][0], box[0][1], int((box[0][1] - box[0][0]) / delta[0]) + 1)
    biny = np.linspace(box[1][0], box[1][1], int((box[1][1] - box[1][0]) / delta[1]) + 1)
    return stats.binned_statistic_dd(trj[:, [4, 3]], None, statistic="count", bins=[biny, binx]).statistic


def compute_fv(dump_files, fA, lx=57.0, ly=90.0, distance_in_pixels=4):
    scale = distance_in_pixels / 1.0
    delta = np.ones(3) / scale

    # Stack final-frame trajectories (the corpus uses 5 final dumps)
    bins = np.linspace(0, 15, 36)

    # Use only the last dump for film-thickness fit (digit.py uses self.trjs[0] but
    # that's actually the *first* loaded; we follow its pattern).
    trj0, box = load_trj(dump_files[0])
    poly = trj0[trj0[:, 2] <= 2]  # types 1,2 = polymer
    hist, edges = np.histogram(poly[:, 5], bins=bins)
    centers = edges[1:] - (edges[1] - edges[0]) / 2
    density = hist / (lx * ly * (edges[1] - edges[0]))

    def sigmoid(v, x):
        return v["c"] / (1.0 + np.exp(-v["a"] * (x - v["b"])))

    def resid(pars, x, y):
        v = pars.valuesdict()
        return sigmoid(v, x) - y

    pars = lmfit.Parameters()
    pars.add_many(("a", -0.5), ("b", float(np.mean(centers))), ("c", 0.8))
    fit = lmfit.minimize(resid, pars, args=(centers[3:], density[3:]))
    h = fit.params["b"].value

    # The "core" slice is z in (h/2 - 1, h/2 + 2); "shell" is the complement
    z = trj0[:, 5]
    core = trj0[(z > h / 2 - 1) & (z < h / 2 + 2)]
    shell = trj0[(z < h / 2 - 1) | (z > h / 2 + 2)]

    phase = [1]  # type-1 = minority A
    core = count_2D(core[(core[:, 2] == phase[0])], box, delta)
    shell = count_2D(shell[(shell[:, 2] == phase[0])], box, delta)
    core[core <= 1] = 0
    core[core > 1] = 1
    shell[shell <= 1] = 0
    shell[shell > 1] = 1
    binary = np.logical_and(core, shell)
    return float(np.sum(binary) / (lx * ly) / fA)


def find_dumps(leaf: Path, n_final=5):
    """Pick the n_final highest-timestep dumps (excludes dump.<chunk>.<step>)."""
    candidates = []
    for p in leaf.iterdir():
        m = re.fullmatch(r"dump\.(\d+)", p.name)
        if m:
            candidates.append((int(m.group(1)), p))
    candidates.sort(reverse=True)
    if not candidates:
        sys.exit(f"no dump.<step> files in {leaf}")
    return [p for _, p in candidates[:n_final]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("leaf", type=Path)
    ap.add_argument("--fA", type=float)
    ap.add_argument("--dumps", nargs="+", help="explicit dump filenames (relative to leaf)")
    ap.add_argument("--n-final", type=int, default=5)
    args = ap.parse_args()

    leaf = args.leaf.resolve()
    fA = args.fA if args.fA is not None else infer_fA(leaf)

    if args.dumps:
        dump_files = [leaf / d for d in args.dumps]
    else:
        dump_files = find_dumps(leaf, args.n_final)

    print(f"leaf: {leaf}\nfA: {fA}\ndumps: {[p.name for p in dump_files]}")

    fv = compute_fv(dump_files, fA)
    out_dir = leaf / "results"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "fractional_area.txt").write_text(f"{fv}\n")
    print(f"\nfv = {fv}\nwrote {out_dir / 'fractional_area.txt'}")


if __name__ == "__main__":
    main()
