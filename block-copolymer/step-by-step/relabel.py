"""Relabel a tuned BCP canonical to a new fA via Data.tailor()."""

import argparse
import os
import sys


LMP_SRC = "downloads/home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py"


def _load_lmp_namespace():
    with open(LMP_SRC) as f:
        src = f.read()
    src = src.replace("from . import rw\n", "").replace("from .rw import *\n", "")
    ns = {"__name__": "lmp_inline"}
    exec(src, ns)
    return ns


def relabel(master_path, target_fA, output_path,
            block_types=None, bond_types=None, header=None):
    block_types = block_types or {"A": 1, "B": 2}
    bond_types = bond_types or {"AA": 1, "AB": 3, "BB": 2}

    ns = _load_lmp_namespace()
    Data = ns["Data"]

    d = Data(fname=master_path)
    d.read_data()
    d.probe()

    d.tailor(0,
             f_A=target_fA,
             block_types=block_types,
             bond_types=bond_types)

    import numpy as np
    n_A = int((d.atoms[:, 2] == block_types["A"]).sum())
    n_B = int((d.atoms[:, 2] == block_types["B"]).sum())
    print(f"After relabel: type-A = {n_A}, type-B = {n_B}, fA_observed = {n_A/(n_A+n_B):.4f}")

    n_AA = int((d.bonds[:, 1] == bond_types["AA"]).sum())
    n_AB = int((d.bonds[:, 1] == bond_types["AB"]).sum())
    n_BB = int((d.bonds[:, 1] == bond_types["BB"]).sum())
    print(f"Bonds: AA = {n_AA}, AB = {n_AB}, BB = {n_BB}")

    if header is None:
        header = f"tuned data; relabeled to f_A={target_fA} from {os.path.basename(master_path)}"

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    cwd = os.getcwd()
    out_dir = os.path.dirname(os.path.abspath(output_path))
    out_name = os.path.basename(output_path)
    os.chdir(out_dir)
    try:
        d.write(output=out_name, header=header)
    finally:
        os.chdir(cwd)

    print(f"Wrote {output_path}")


def _parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--master", required=True)
    p.add_argument("--target-fA", type=float, required=True)
    p.add_argument("--output", required=True)
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    relabel(args.master, args.target_fA, args.output)
