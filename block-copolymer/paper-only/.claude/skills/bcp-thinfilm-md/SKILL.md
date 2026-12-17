---
name: bcp-thinfilm-md
description: Reproduce the coarse-grained MD simulation cascade from Bae, Noack & Yager, Nanoscale 15, 6901 (2023) -- block copolymer (BCP) thin films parameterized by chain composition fA, surface tension disparity alpha, and substrate energy Gamma. Use when the user asks to run, set up, analyze, or reproduce simulations from this paper, or to compute vertical fraction f_V from a LAMMPS dump.
---

# BCP thin-film MD reproducibility skill

This project reproduces the coarse-grained MD protocol of:

> Suwon Bae, Marcus M. Noack, Kevin G. Yager.
> "Surface enrichment dictates block copolymer orientation."
> *Nanoscale* **15**, 6901 (2023). DOI: 10.1039/d3nr00095h

It captures the recipe needed to simulate one (fA, alpha, Gamma) parameter
point end-to-end, from initial random-walk config through the two-stage
NVT equilibration, and to compute the vertical fraction f_V of the
resulting morphology.

## Quick start (for a future Claude session)

```bash
cd /home2/smathur/matagent-diy-only-paper

# 1. Build the initial config and per-point LAMMPS inputs.
mkdir -p runs/fA0.50_a0.00_G0.50
python3 scripts/build_initial.py --fA 0.50 --out runs/fA0.50_a0.00_G0.50/initial.data --seed 12345
python3 scripts/make_lammps_input.py \
    --run-dir runs/fA0.50_a0.00_G0.50 \
    --data-file initial.data \
    --fA 0.50 --alpha 0.0 --Gamma 0.50 \
    --dump-every 400000

# 2. Run the cascade (background; ~20 h on 24 MPI ranks @ 32-core box).
scripts/run_cascade.sh runs/fA0.50_a0.00_G0.50 24

# 3. Compute fV vs. time and render snapshots.
python3 scripts/analyze_morphology.py \
    --dump runs/fA0.50_a0.00_G0.50/stage1.lammpstrj \
    --dump runs/fA0.50_a0.00_G0.50/stage2.lammpstrj \
    --fA 0.50 \
    --out runs/fA0.50_a0.00_G0.50/fV.json

python3 scripts/render_snapshot.py \
    --dump runs/fA0.50_a0.00_G0.50/stage1.lammpstrj \
    --out-dir runs/fA0.50_a0.00_G0.50/frames \
    --every-nth 10
```

## Parameter formulas (Bae 2023, eqs. 3-7)

Three physical knobs, all dimensionless:

  * **fA**: chain composition. Fraction of N=20 beads that are minority A.
    Allowed values: 5/20=0.25, 6/20=0.30, ..., 10/20=0.50.
  * **alpha**: surface-tension disparity between the two blocks. The
    self-cohesion energies are
        eps_AA = (1+alpha)*eps,    eps_BB = (1-alpha)*eps   (eps = 1)
    A typical experimental value is alpha ~ 0.007.
  * **Gamma**: substrate interfacial energy on [0,1]. Models a random
    copolymer brush with composition Gamma; gives substrate-bead
    interaction energies
        eps_SA = (1-Gamma)*eps_AB + Gamma*eps_AA
        eps_SB = Gamma*eps_AB + (1-Gamma)*eps_BB

  * **Gamma star** is the substrate energy at which both blocks see
    equal interaction (eq. 7):
        Gamma* = 0.5 * (1 - alpha / (eps - eps_AB))
    With eps=1, eps_AB=0.5: Gamma* = 0.5 - alpha. So at alpha=0,
    Gamma*=0.5; at alpha=0.05, Gamma*=0.45.

Constants (Table 1):
  * eps = 1, eps_AB = 0.5, sigma = 1 for all pairs
  * FENE: k=30 eps/sigma^2, R0=1.5 sigma; LJ part (in FENE) cut at 2^(1/6)sigma
  * Non-bonded LJ cut at 2.5 sigma with shift to U=0 at the cutoff
  * Bead mass m=1; LJ time unit tau = sigma * sqrt(m/eps) = 1

### Symmetry of the model space (key insight)

The model is symmetric under (fA, alpha, Gamma) <-> (1-fA, -alpha, 1-Gamma).
A composition fA=0.25 with alpha=+0.05 is identical to one with fA=0.75
and alpha=-0.05 (block labels swap), so the paper restricts to fA <= 0.5.
The GP kernel in the paper is engineered to embed this symmetry.

## Geometry (Methods sec. 4.1)

  * 1800 chains, N = 20 beads each (so 36000 polymer beads).
  * Periodic in-plane box: Lx = Ly = 57 sigma; Lz = 90 sigma in z (with
    LAMMPS boundary `p p f`).
  * Substrate: a hex-packed monolayer of immobile S beads (atom type 3)
    at z ~ 0.5. Pair potentials with substrate use eps_SA, eps_SB.
  * The polymer initial config is a random walk that fills the lower
    portion of the box (~20 sigma slab at low density). Soft-pair
    minimization compacts the film during stage-1 warmup.

## Cascade stages (Methods sec. 4.3)

* **Stage 1 -- T = 1.2 eps/kB**, NVT Nose-Hoover, **t >= 240,000 tau**.
  Mixed/disordered melt. Phase separation begins; morphological objects
  start forming.
* **Stage 2 -- T = 0.8 eps/kB**, NVT Nose-Hoover, **t = 60,000 tau**.
  Annealed lower-T equilibration. Morphology refines and orients.

The paper reports analyses *after* the stage-2 equilibration (i.e. the
final state) unless stated otherwise.

## What's actually generated

Per (fA, alpha, Gamma) run directory:

```
initial.data           LAMMPS data file: 36000 polymer + ~3700 substrate
in.equil1              stage-1 input script  (T=1.2, 240000 tau)
in.equil2              stage-2 input script  (T=0.8, 60000 tau)
params.txt             human-readable derivation of eps_AA, eps_BB, ... values
stage1.lammpstrj       polymer trajectory (custom dump, id mol type xu yu zu)
stage1.final.data      final positions of stage 1
stage1.final.restart   restart file used as input to stage 2
stage2.lammpstrj       stage-2 trajectory
stage2.final.data      final positions of stage 2
stage2.final.restart   final restart
stage1.log, stage2.log LAMMPS log output
```

## Vertical fraction f_V (eq. 8)

`scripts/analyze_morphology.py` computes:

    f_V = sum_xy [ A(x,y) AND NOT B(x,y) ] / (Lx*Ly) / fA

A(x,y), B(x,y) are 2D maps (projection along z) of where any A/B bead
exists, on a `--grid 128` lattice by default. Intersecting A with the
*complement* of B counts (x,y) cells where ONLY A material is present
through the entire film thickness, which is the signature of vertical
nano-objects (lamellae or cylinders).

f_V ranges from 0 (perfectly horizontal: A always sits above or below B
in z, so there's no purely-A column) to 1 (perfectly vertical: A and B
occupy disjoint columns).

## Performance & runtime

This project's LAMMPS build is OpenMPI + serial atom calc.

  * 24 MPI ranks on a 32-core machine: ~360,000 tau/day under LJ.
  * One full cascade (300,000 tau total) takes ~20 hours.
  * **Crucial**: in `in.equil1` we set `processors * * 1` -- the polymer
    occupies only the lower z-slab, so a 3D decomp leaves many ranks
    empty. 2D in-plane decomp keeps every rank busy.
  * Also crucial: `comm_modify cutoff 5.0` -- atoms move several sigma
    during the soft warmup, and the default ghost-atom cutoff would lose
    bonded partners across rank boundaries.

## Why the soft-pair warmup?

A purely random walk initial config has many bead pairs at r < sigma.
Under FENE+LJ, the LJ term diverges and pulls bond lengths past R0=1.5,
which LAMMPS rejects ("Bad FENE bond"). The Kremer-Grest community fix
is:

  1. Replace LJ with `pair_style soft 1.122462` (a soft cosine repulsion
     that capped at finite energy at r=0).
  2. FIRE energy minimization on the soft potential.
  3. Langevin warmup at low T with `fix nve/limit 0.05` to cap any
     remaining ballistic motion.
  4. Switch to LJ and start NVT.

`make_lammps_input.py` bakes this in. Do NOT remove it -- the simulation
will crash within the first 1000 steps without it.

## Parameter sweeps

The paper covers fA in {0.25, 0.30, 0.35, 0.40, 0.45, 0.50}, alpha in
{-0.05, ..., +0.05}, Gamma in {0.20, ..., 0.80}. They computed 359 points
selected adaptively by Gaussian process regression. To sweep, generate a
run directory per point with the two scripts and submit them in parallel
on a cluster.

## Files in this project

```
scripts/
  build_initial.py        random-walk initial config builder
  make_lammps_input.py    generates in.equil1, in.equil2, params.txt
  run_cascade.sh          driver: stage1 then stage2 with mpirun
  analyze_morphology.py   computes fV from a trajectory
  render_snapshot.py      matplotlib renderer of dump frames
runs/
  <fA>_<alpha>_<Gamma>/   one run dir per parameter point
docs/
  protocol.md             plain-text protocol description
```

## When something goes wrong

* `Bad FENE bond` mid-stage-1 -> soft warmup was skipped or interrupted.
  Re-run from scratch.
* `Bond atoms <i> <j> missing on proc <p>` -> ghost cutoff too small.
  Verify `comm_modify cutoff 5.0` is in the input.
* Many ranks idle in `htop` during a run -> 3D decomp. Force
  `processors * * 1`.
* fV stays near 0 throughout stage 2 -> the morphology hasn't oriented;
  this is a real result for sufficiently strong substrate preference,
  not a bug. Cross-check with the Fig. 3 panels for that fA.

## What's not implemented

* The Gaussian process autonomous experimentation loop (paper sec. 4.5):
  the GP-driven point selection that picked the 359 simulation points.
  This skill produces individual cascades; a wrapping AE loop on top
  would close the methodology.
* Surface tension and chain conformation analyses beyond fV (paper
  Fig. 5, 6).

These are extensions, not part of the core MD protocol.
