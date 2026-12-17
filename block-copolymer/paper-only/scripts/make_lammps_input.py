#!/usr/bin/env python3
"""Generate the LAMMPS input scripts for one (fA, alpha, Gamma) parameter point.

Outputs three files in the run directory:
  - in.equil1   stage 1: NVT at T = 1.2 epsilon/kB, t >= 240000 tau
  - in.equil2   stage 2: NVT at T = 0.8 epsilon/kB, t  = 60000 tau
  - params.txt  human-readable summary of the derived epsilon values

Pair / bond style follows Table 1 of Bae et al., Nanoscale 15, 6901 (2023):
  pair_style lj/cut 2.5     (with shift yes -> the C2 column)
  bond_style fene            (built-in WCA repulsive part with C1 shift)
  k = 30 epsilon/sigma^2, R0 = 1.5 sigma
  sigma_ij = 1.0 for all combinations
  epsilon_AA = (1+alpha)*epsilon
  epsilon_BB = (1-alpha)*epsilon
  epsilon_AB = 0.5*epsilon                 (segregation strength)
  epsilon_SA = (1-Gamma)*epsilon_AB + Gamma*epsilon_AA
  epsilon_SB = Gamma*epsilon_AB + (1-Gamma)*epsilon_BB
  epsilon_SS irrelevant: substrate beads (type 3) are immobile
  set epsilon = 1 in LJ units; tau = sigma * sqrt(m/epsilon) with m = 1.

Time step: dt = 0.005 tau (Kremer-Grest canonical value, used widely with
this potential set; the paper does not state dt explicitly but this gives
the standard stable integration with FENE k=30).

Stages:
  stage 1: Nose-Hoover NVT, T = 1.2,  t = 240000 tau =  48,000,000 steps
  stage 2: Nose-Hoover NVT, T = 0.8,  t =  60000 tau =  12,000,000 steps
Both use Tdamp = 1.0 tau. Substrate atoms (type 3) are frozen via fix/setforce.
"""

import argparse
import os
import textwrap


PAIR_TEMPLATE = """\
# ----------------------------------------------------------------------
# BCP thin-film MD simulation (Bae, Noack, Yager, Nanoscale 2023)
# Parameter point: fA = {fA}, alpha = {alpha}, Gamma = {Gamma}
# Derived energies:
#   eps_AA = {eps_AA:.6f}    eps_BB = {eps_BB:.6f}    eps_AB = {eps_AB:.6f}
#   eps_SA = {eps_SA:.6f}    eps_SB = {eps_SB:.6f}
#   Gamma_star = {Gamma_star:.6f}
# ----------------------------------------------------------------------
units           lj
atom_style      molecular
boundary        p p f

# Force a 2D in-plane domain decomposition; the polymer film occupies only
# the lower part of the z-box so a 3D decomp leaves many ranks empty.
processors      6 4 1

read_data       {data_file}

# Larger ghost-comm cutoff so bonded atoms cannot escape across proc bounds.
# 8 sigma is generous: 2x bond R0 + 2x LJ cutoff + buffer for FENE stretches
# during the soft-pushoff phase and rare excursions in the LJ run.
comm_modify     cutoff 8.0

# Atom groups
group           polymer   type 1 2
group           substrate type 3
group           Aatoms    type 1
group           Batoms    type 2

# FENE bond (Kremer-Grest): k=30, R0=1.5; built-in WCA repulsion baked in
bond_style      fene
special_bonds   fene
bond_coeff      1 30.0 1.5 1.0 1.0   # A-A
bond_coeff      2 30.0 1.5 1.0 1.0   # B-B
bond_coeff      3 30.0 1.5 1.0 1.0   # A-B junction (segregation lives in pair, not bond)

# Wall at top of box (free surface implemented by absence of upper-bound contact;
# LAMMPS 'f' boundary already prevents drift through z=Lz)
neighbor        1.0 bin
neigh_modify    every 1 delay 0 check yes

# Freeze substrate (immobile S beads, see Bae 2023 sec 4.1)
fix             freeze substrate setforce 0.0 0.0 0.0
velocity        substrate set 0.0 0.0 0.0
"""


STAGE1_TEMPLATE = """\
# Stage 1: high-T equilibration / disordered melt at T = 1.2 epsilon/kB
# Run length: 240000 tau (default).

# ------------------------------------------------------------------
# Soft-pair warmup
# A soft cosine repulsion gradually pushes overlapping beads apart
# without rupturing FENE bonds. We:
#   1. Run FIRE energy minimization on the soft potential (no overlap energy)
#   2. Thermalize at low T with a Langevin thermostat and capped displacement
# Together this prepares a clean configuration for the LJ production run.
# ------------------------------------------------------------------
pair_style      soft 1.122462           # soft cutoff = 2^(1/6) sigma
pair_coeff      * * 100.0 1.122462

min_style       fire
min_modify      dmax 0.05
minimize        1.0e-4 1.0e-5 5000 50000

velocity        polymer create 0.5 {seed} mom yes rot yes dist gaussian
fix             lan polymer langevin 0.5 1.0 1.0 {seed}
fix             nve_warm polymer nve/limit 0.05
timestep        0.005
thermo          500
thermo_style    custom step temp pe ke press
run             5000
unfix           lan
unfix           nve_warm

# ------------------------------------------------------------------
# Switch to the production LJ pair potentials (Table 1, Bae 2023)
# ------------------------------------------------------------------
pair_style      lj/cut 2.5
pair_modify     shift yes
pair_coeff      1 1 {eps_AA:.6f} 1.0
pair_coeff      2 2 {eps_BB:.6f} 1.0
pair_coeff      1 2 {eps_AB:.6f} 1.0
pair_coeff      1 3 {eps_SA:.6f} 1.0
pair_coeff      2 3 {eps_SB:.6f} 1.0
pair_coeff      3 3 0.0 1.0

# Re-minimize on LJ to eliminate any close contacts the soft-pushoff missed.
min_style       fire
min_modify      dmax 0.05
minimize        1.0e-4 1.0e-5 5000 50000

# Slow ramp from low T into the production T using nve/limit.
velocity        polymer create 0.5 {seed} mom yes rot yes dist gaussian
fix             lan2 polymer langevin 0.5 1.2 1.0 {seed}
fix             nve_warm2 polymer nve/limit 0.1
timestep        0.005
thermo          500
run             10000
unfix           lan2
unfix           nve_warm2

# Now switch to NVT Nose-Hoover at T = 1.2
fix             nvt1 polymer nvt temp 1.2 1.2 1.0
timestep        {dt}

# Dynamic load balancing: rebalance at most every 10000 steps when any rank
# has > 10% more atoms than the average. The polymer slab fluctuates
# laterally, so static decomp can become unbalanced.
fix             bal all balance 10000 1.1 shift xy 20 1.1

# Snapshots: bulk polymer trajectory (skip substrate to keep file small)
dump            d1 polymer custom {dump_every} {dump_path_stage1} id mol type xu yu zu
dump_modify     d1 sort id

# Restart so stage 2 can continue
restart         {restart_every} {restart_path}

thermo          {thermo_every}
thermo_style    custom step temp pe ke etotal press lx ly lz density

run             {steps_stage1}

write_data      {final_data_stage1}
write_restart   {final_restart_stage1}
"""


STAGE2_TEMPLATE = """\
# Stage 2: lower-T equilibration at T = 0.8 epsilon/kB, run for 60000 tau
# Reads final state of stage 1.

processors      6 4 1
read_restart    {final_restart_stage1}

comm_modify     cutoff 8.0

# Re-declare groups (read_restart preserves them, but be explicit)
group           polymer   type 1 2
group           substrate type 3
group           Aatoms    type 1
group           Batoms    type 2

pair_style      lj/cut 2.5
pair_modify     shift yes
pair_coeff      1 1 {eps_AA:.6f} 1.0
pair_coeff      2 2 {eps_BB:.6f} 1.0
pair_coeff      1 2 {eps_AB:.6f} 1.0
pair_coeff      1 3 {eps_SA:.6f} 1.0
pair_coeff      2 3 {eps_SB:.6f} 1.0
pair_coeff      3 3 0.0 1.0

bond_style      fene
special_bonds   fene
bond_coeff      1 30.0 1.5 1.0 1.0
bond_coeff      2 30.0 1.5 1.0 1.0
bond_coeff      3 30.0 1.5 1.0 1.0

neighbor        1.0 bin
neigh_modify    every 1 delay 0 check yes

fix             freeze substrate setforce 0.0 0.0 0.0
velocity        substrate set 0.0 0.0 0.0

# Slowly cool from 1.2 to 0.8 in the first 5000 tau, then hold at 0.8.
fix             nvt2cool polymer nvt temp 1.2 0.8 1.0
timestep        {dt}

fix             bal all balance 10000 1.1 shift xy 20 1.1

dump            d2 polymer custom {dump_every} {dump_path_stage2} id mol type xu yu zu
dump_modify     d2 sort id

thermo          {thermo_every}
thermo_style    custom step temp pe ke etotal press lx ly lz density
run             {steps_cool}

unfix           nvt2cool
fix             nvt2hold polymer nvt temp 0.8 0.8 1.0
run             {steps_hold}

write_data      {final_data_stage2}
write_restart   {final_restart_stage2}
"""


def derive_epsilons(fA, alpha, Gamma, eps=1.0, eps_AB=0.5):
    eps_AA = (1.0 + alpha) * eps
    eps_BB = (1.0 - alpha) * eps
    eps_SA = (1.0 - Gamma) * eps_AB + Gamma * eps_AA
    eps_SB = Gamma * eps_AB + (1.0 - Gamma) * eps_BB
    # Gamma_star: substrate equally interactive with A and B (eq 7)
    # eps_SA = eps_SB  =>  (1-G)eAB + G eAA = G eAB + (1-G) eBB
    # 2 G (eAA - eAB - eBB + eAB) = eBB - eAB ... cleaner: paper gives
    # Gamma* = 0.5 [1 - alpha/(eps - eps_AB)]
    Gamma_star = 0.5 * (1.0 - alpha / (eps - eps_AB))
    return dict(eps_AA=eps_AA, eps_BB=eps_BB, eps_AB=eps_AB,
                eps_SA=eps_SA, eps_SB=eps_SB, Gamma_star=Gamma_star)


def write_inputs(run_dir, data_file, fA, alpha, Gamma,
                 dt=0.005, t_stage1=240000.0, t_stage2=60000.0,
                 t_cool=5000.0, dump_every=200000, restart_every=2000000,
                 thermo_every=10000, seed=4928):
    eps = 1.0
    eps_AB = 0.5
    eps_vals = derive_epsilons(fA, alpha, Gamma, eps=eps, eps_AB=eps_AB)

    steps_stage1 = int(round(t_stage1 / dt))
    steps_total_stage2 = int(round(t_stage2 / dt))
    steps_cool = int(round(t_cool / dt))
    steps_hold = steps_total_stage2 - steps_cool

    base = {
        "fA": fA, "alpha": alpha, "Gamma": Gamma,
        "data_file": data_file,
        **eps_vals,
        "dt": dt,
        "seed": seed,
        "dump_every": dump_every,
        "restart_every": restart_every,
        "thermo_every": thermo_every,
        "steps_stage1": steps_stage1,
        "steps_cool": steps_cool,
        "steps_hold": steps_hold,
        "dump_path_stage1": "stage1.lammpstrj",
        "dump_path_stage2": "stage2.lammpstrj",
        "restart_path": "stage1.restart.*",
        "final_data_stage1": "stage1.final.data",
        "final_restart_stage1": "stage1.final.restart",
        "final_data_stage2": "stage2.final.data",
        "final_restart_stage2": "stage2.final.restart",
    }

    pair_block = PAIR_TEMPLATE.format(**base)
    stage1 = pair_block + "\n" + STAGE1_TEMPLATE.format(**base)
    stage2 = STAGE2_TEMPLATE.format(**base)

    os.makedirs(run_dir, exist_ok=True)
    with open(os.path.join(run_dir, "in.equil1"), "w") as f:
        f.write(stage1)
    with open(os.path.join(run_dir, "in.equil2"), "w") as f:
        f.write(stage2)

    summary = textwrap.dedent(f"""\
        Parameter point
          fA      = {fA}
          alpha   = {alpha}
          Gamma   = {Gamma}

        Derived (eps = 1, eps_AB = 0.5):
          eps_AA  = {eps_vals['eps_AA']:.6f}
          eps_BB  = {eps_vals['eps_BB']:.6f}
          eps_AB  = {eps_vals['eps_AB']:.6f}
          eps_SA  = {eps_vals['eps_SA']:.6f}
          eps_SB  = {eps_vals['eps_SB']:.6f}
          Gamma*  = {eps_vals['Gamma_star']:.6f}

        Integration
          dt          = {dt} tau
          stage 1     = {steps_stage1} steps  ({t_stage1} tau, T = 1.2)
          stage 2     = {steps_total_stage2} steps ({t_stage2} tau,
                          cool 1.2->0.8 over {t_cool} tau then hold T = 0.8)

        Data file:    {data_file}
        Run dir:      {run_dir}
        """)
    with open(os.path.join(run_dir, "params.txt"), "w") as f:
        f.write(summary)
    print(summary)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--data-file", required=True,
                    help="path (relative to run dir or absolute) of initial LAMMPS data file")
    ap.add_argument("--fA", type=float, required=True)
    ap.add_argument("--alpha", type=float, required=True)
    ap.add_argument("--Gamma", type=float, required=True)
    ap.add_argument("--dt", type=float, default=0.005)
    ap.add_argument("--t-stage1", type=float, default=240000.0)
    ap.add_argument("--t-stage2", type=float, default=60000.0)
    ap.add_argument("--dump-every", type=int, default=200000)
    ap.add_argument("--seed", type=int, default=4928)
    args = ap.parse_args()
    write_inputs(args.run_dir, args.data_file, args.fA, args.alpha,
                 args.Gamma, dt=args.dt, t_stage1=args.t_stage1,
                 t_stage2=args.t_stage2, dump_every=args.dump_every,
                 seed=args.seed)


if __name__ == "__main__":
    main()
