#!/usr/bin/env python3
"""
Build the initial configuration for a BCP thin-film MD simulation per
Bae, Noack & Yager, Nanoscale 15, 6901 (2023).

Geometry (Methods, sec. 4.1, 4.2):
  - 1800 A-b-B diblock chains, N = 20 beads each
  - In-plane box Lx = Ly = 57 sigma (periodic), Lz = 90 sigma (free top)
  - Substrate: hex monolayer of immobile S beads at z ~ 0
  - Polymer beads stacked above substrate as a self-avoiding random walk,
    forming an initially disordered film of thickness h < L0
  - bond length ~ sigma between consecutive monomers in a chain

Atom types (LAMMPS data file):
  1 = A bead (minority, when fA<0.5; equal when fA=0.5)
  2 = B bead (majority)
  3 = S bead (substrate, immobile)

Bonds: type 1 = A-A, type 2 = B-B, type 3 = A-B (the single junction bond
per chain). LAMMPS only needs the bond type index; pair coefficients use
atom types so the bond type assignment is informational only -- we keep it
to make analysis easier.
"""

import argparse
import math
import sys

import numpy as np


def hex_substrate(Lx, Ly, a=1.0, z=0.0):
    """Generate a hex-packed monolayer of substrate beads.

    Spacing 'a' in x; rows are offset by a/2 in x, separated by a*sqrt(3)/2 in y.
    We keep periodicity by choosing nx, ny that fit Lx, Ly approximately.
    """
    dy = a * math.sqrt(3.0) / 2.0
    nx = int(round(Lx / a))
    ny = int(round(Ly / dy))
    # Adjust spacing to exactly tile Lx, Ly
    ax = Lx / nx
    ay = Ly / ny
    coords = []
    for j in range(ny):
        for i in range(nx):
            x = (i + 0.5 * (j % 2)) * ax
            y = j * ay
            coords.append((x % Lx, y % Ly, z))
    return np.array(coords, dtype=float)


def grow_chain(N, box, bond_len=0.97):
    """Random walk for a single chain of N beads with strict bond length.

    box: (Lx, Ly, zmin, zmax) in-plane periodic, z reflective via rejection.

    No self-avoidance is enforced; the LAMMPS soft-pushoff + minimization
    sequence at the start of equilibration eliminates any overlaps without
    rupturing bonds. This keeps every bond at exactly `bond_len`.

    Returns (coords_in_box, image_flags) where:
      coords_in_box[k] = wrapped position of bead k in the principal box
      image_flags[k]   = (ix, iy, iz) integer image flags so the unwrapped
                          coordinate is coords + (ix*Lx, iy*Ly, iz*Lz)

    Tracking image flags is essential: a chain that wanders across a
    periodic boundary has consecutive beads that appear far apart when
    wrapped, and LAMMPS would treat them as a stretched bond unless we
    record the wrap explicitly via image flags.
    """
    Lx, Ly, zmin, zmax = box
    pts = np.empty((N, 3))         # wrapped (in-box) positions
    img = np.zeros((N, 3), dtype=int)
    # Track the *unwrapped* position so we can compute consistent image flags
    upos = np.empty((N, 3))
    upos[0, 0] = np.random.uniform(0, Lx)
    upos[0, 1] = np.random.uniform(0, Ly)
    upos[0, 2] = np.random.uniform(zmin + 1.0, zmax - 1.0)
    pts[0] = upos[0]
    # Initial image flags = 0 since pts[0] is in the box

    for k in range(1, N):
        for tr in range(500):
            phi = np.random.uniform(0, 2 * math.pi)
            ct = np.random.uniform(-1.0, 1.0)
            st = math.sqrt(1.0 - ct * ct)
            dx = bond_len * st * math.cos(phi)
            dy = bond_len * st * math.sin(phi)
            dz = bond_len * ct
            x_un = upos[k - 1, 0] + dx
            y_un = upos[k - 1, 1] + dy
            z_un = upos[k - 1, 2] + dz
            if z_un < zmin + 0.5 or z_un > zmax - 0.5:
                continue
            upos[k] = (x_un, y_un, z_un)
            # Compute wrapped position and image flags
            ix = int(math.floor(x_un / Lx))
            iy = int(math.floor(y_un / Ly))
            pts[k, 0] = x_un - ix * Lx
            pts[k, 1] = y_un - iy * Ly
            pts[k, 2] = z_un  # z is non-periodic
            img[k, 0] = ix
            img[k, 1] = iy
            img[k, 2] = 0
            break
        else:
            raise RuntimeError(f"failed bead {k} placement")
    return pts, img


def build(fA, n_chains=1800, N=20, Lx=57.0, Ly=57.0, Lz=90.0, seed=12345,
          out_path="initial.data", film_thickness=None):
    """Build the data file and return its path.

    Convention: A is the minority block (fA < 0.5). Each chain has
    floor(fA * N) A-beads at the head, the rest are B-beads. For fA=0.5
    the two halves are equal.
    """
    rng = np.random.default_rng(seed)
    np.random.seed(seed)

    nA_per_chain = int(round(fA * N))
    nB_per_chain = N - nA_per_chain

    # Substrate
    sub = hex_substrate(Lx, Ly, a=1.0, z=0.5)  # at z=0.5 so first polymer beads sit just above

    # Estimate initial film thickness from bulk density ~ 0.85 (LJ liquid)
    # Number of polymer beads
    n_poly = n_chains * N
    # h ~ N_beads / (rho * Lx * Ly); use a *lower* density for the initial
    # config so the random walk has room to breathe; the film will compact
    # to its equilibrium thickness during equilibration.
    if film_thickness is None:
        h = n_poly / (0.55 * Lx * Ly)
    else:
        h = film_thickness
    # Place polymer between zmin (just above substrate) and zmax = zmin + h
    zmin = 1.5  # ~ 1 sigma above substrate
    zmax = zmin + h
    if zmax > Lz - 2.0:
        raise RuntimeError(f"film thickness {h:.2f} too large for Lz={Lz}")

    coords = np.empty((n_chains, N, 3))
    images = np.zeros((n_chains, N, 3), dtype=int)
    for c in range(n_chains):
        if c % 200 == 0:
            print(f"  growing chain {c}/{n_chains}", file=sys.stderr)
        coords[c], images[c] = grow_chain(N, (Lx, Ly, zmin, zmax))

    # ------------------------------------------------------------------
    # Emit LAMMPS data file
    # ------------------------------------------------------------------
    n_atoms_poly = n_chains * N
    n_atoms_sub = sub.shape[0]
    n_atoms = n_atoms_poly + n_atoms_sub
    n_bonds = n_chains * (N - 1)

    n_atom_types = 3
    n_bond_types = 3

    lines = []
    lines.append("LAMMPS data file: BCP thin film initial config (Bae 2023 protocol)")
    lines.append("")
    lines.append(f"{n_atoms} atoms")
    lines.append(f"{n_bonds} bonds")
    lines.append(f"{n_atom_types} atom types")
    lines.append(f"{n_bond_types} bond types")
    lines.append("")
    lines.append(f"0.0 {Lx:.6f} xlo xhi")
    lines.append(f"0.0 {Ly:.6f} ylo yhi")
    lines.append(f"0.0 {Lz:.6f} zlo zhi")
    lines.append("")
    lines.append("Masses")
    lines.append("")
    lines.append("1 1.0")
    lines.append("2 1.0")
    lines.append("3 1.0")
    lines.append("")
    lines.append("Atoms # molecular")
    lines.append("")

    atom_id = 0
    # Polymer atoms: molecule id = chain index + 1
    # Format: atom-id mol-id type x y z ix iy iz
    for c in range(n_chains):
        for k in range(N):
            atom_id += 1
            atype = 1 if k < nA_per_chain else 2
            x, y, z = coords[c, k]
            ix, iy, iz = images[c, k]
            lines.append(f"{atom_id} {c+1} {atype} {x:.5f} {y:.5f} {z:.5f} {ix} {iy} {iz}")

    # Substrate atoms: molecule id = 0 (no chain), image flags 0
    for s in range(n_atoms_sub):
        atom_id += 1
        x, y, z = sub[s]
        lines.append(f"{atom_id} 0 3 {x:.5f} {y:.5f} {z:.5f} 0 0 0")

    lines.append("")
    lines.append("Bonds")
    lines.append("")
    bond_id = 0
    for c in range(n_chains):
        first_atom = c * N + 1
        for k in range(N - 1):
            bond_id += 1
            a1 = first_atom + k
            a2 = first_atom + k + 1
            # bond type
            if k < nA_per_chain - 1:
                btype = 1  # A-A
            elif k == nA_per_chain - 1:
                btype = 3  # A-B junction
            else:
                btype = 2  # B-B
            lines.append(f"{bond_id} {btype} {a1} {a2}")

    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Wrote {out_path}: {n_atoms} atoms ({n_atoms_poly} polymer + "
          f"{n_atoms_sub} substrate), {n_bonds} bonds, "
          f"film thickness ~ {h:.2f} sigma", file=sys.stderr)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fA", type=float, required=True)
    ap.add_argument("--out", default="initial.data")
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--n-chains", type=int, default=1800)
    ap.add_argument("--N", type=int, default=20)
    ap.add_argument("--Lx", type=float, default=57.0)
    ap.add_argument("--Ly", type=float, default=57.0)
    ap.add_argument("--Lz", type=float, default=90.0)
    ap.add_argument("--film-thickness", type=float, default=None)
    args = ap.parse_args()
    build(fA=args.fA, n_chains=args.n_chains, N=args.N,
          Lx=args.Lx, Ly=args.Ly, Lz=args.Lz, seed=args.seed,
          out_path=args.out, film_thickness=args.film_thickness)


if __name__ == "__main__":
    main()
