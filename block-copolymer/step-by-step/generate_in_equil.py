"""Thin wrapper: load bcp_md.model.Script via exec (bypassing the C++ rw extension)
and emit in.equil.txt."""

import argparse
import os


LMP_SRC = "downloads/home/suwonbae/Documents/bcp_md/src/python/bcp_md/model/lmp.py"


def _load_script_class():
    with open(LMP_SRC) as f:
        src = f.read()
    src = src.replace("from . import rw\n", "").replace("from .rw import *\n", "")
    ns = {"__name__": "lmp_inline"}
    exec(src, ns)
    return ns["Script"]


def pure_bcp_components(N, fA, n_chains,
                        polymer_types=(1, 2),
                        bond_types=(1, 2, 3),
                        substrate_types=(3, 4),
                        substrate_atoms=5928):
    return {
        0: {
            "N": N, "f_A": fA, "n": n_chains,
            "block_types": {"A": polymer_types[0], "B": polymer_types[1]},
            "bond_types": {"AA": bond_types[0], "BB": bond_types[1], "AB": bond_types[2]},
        },
        "substrate": {
            "N": substrate_atoms, "f_A": 0.5, "n": 1,
            "block_types": {"A": substrate_types[0], "B": substrate_types[1]},
        },
    }


def generate_in_equil(out_dir, components, alpha, Gamma, epsilon_AB,
                      T_start=1.2, T_end=1.2, T_damp=10.0,
                      timestep=0.006, steps=10_000_000,
                      bc=("p", "p", "f"), data_filename="data_init.txt"):
    Script = _load_script_class()
    s = Script()
    s.set_variables("index", sim=0, T_start=T_start, T_end=T_end, steps=steps)
    s.set_variables("equal", T_damp=T_damp, alpha=alpha,
                    epsilon_AB=epsilon_AB, Gamma=Gamma)
    s.set_components(components)
    s.set_bc(*bc)
    s.set_timestep(timestep)
    os.makedirs(out_dir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(out_dir)
    try:
        s.save(lmp_data_name=data_filename, output="equil")
    finally:
        os.chdir(cwd)
    return os.path.join(out_dir, "in.equil.txt")


def _parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--fA", type=float, required=True)
    p.add_argument("--n-chains", type=int, required=True)
    p.add_argument("--N", type=int, default=20)
    p.add_argument("--alpha", type=float, required=True)
    p.add_argument("--Gamma", type=float, required=True)
    p.add_argument("--epsilon-AB", type=float, default=0.5)
    p.add_argument("--steps", type=int, default=10_000_000)
    p.add_argument("--data-filename", default="data_init.txt")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    comp = pure_bcp_components(N=args.N, fA=args.fA, n_chains=args.n_chains)
    path = generate_in_equil(
        out_dir=args.out_dir,
        components=comp,
        alpha=args.alpha,
        Gamma=args.Gamma,
        epsilon_AB=args.epsilon_AB,
        steps=args.steps,
        data_filename=args.data_filename,
    )
    print(f"Wrote {path}")
