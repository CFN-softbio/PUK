# Bae-Noack-Yager 2023 BCP thin-film MD protocol

Plain-text reference for what each script does and why each value is what
it is. See `.claude/skills/bcp-thinfilm-md/SKILL.md` for the operator's
manual.

## 1. Force field (Methods sec. 4.1, Table 1)

Bead-spring model (Kremer-Grest):

    U_FENE(r)  = -0.5 k R0^2 ln[1 - (r/R0)^2] + 4 eps_ij [(sigma/r)^12 - (sigma/r)^6 + C1]
    U_LJ(r)    =  4 eps_ij [(sigma/r)^12 - (sigma/r)^6 + C2]

with k = 30 eps/sigma^2, R0 = 1.5 sigma, sigma = 1.0 for all pairs,
C1 = 0.25 (LJ-WCA shift), C2 = (2/5)^6 (1 - (2/5)^6) (LJ shift to U=0 at
r = 2.5 sigma). Mass m = 1; tau = sigma sqrt(m/eps) = 1.

LAMMPS recipe: `bond_style fene` + `pair_style lj/cut 2.5` + `pair_modify shift yes`.
The `bond fene` style automatically applies the WCA repulsion (cut at
2^(1/6)sigma) to bonded pairs as well.

### Atom types

  1 = A bead (minority block, when fA<0.5)
  2 = B bead (majority block)
  3 = S bead (substrate; immobile)

### Pair coefficients

    eps_AA = (1+alpha) eps                     # eq. 3
    eps_BB = (1-alpha) eps                     # eq. 4
    eps_AB = 0.5 eps                           # constant (Table 1)
    eps_SA = (1-Gamma) eps_AB + Gamma eps_AA   # eq. 5
    eps_SB =     Gamma eps_AB + (1-Gamma) eps_BB # eq. 6
    eps_SS = irrelevant (substrate is rigid)

`Gamma_star = 0.5 (1 - alpha / (eps - eps_AB))` -- the value of Gamma at
which `eps_SA == eps_SB` (eq. 7). At alpha=0, Gamma*=0.5; at alpha=0.05,
Gamma*=0.45.

### Bond types (informational only)

  1 = A-A,  2 = B-B,  3 = A-B junction (one per chain)

LAMMPS bond styles use atom types for energy, so bond types are tracked
purely for clarity / downstream analysis.

## 2. Geometry (sec. 4.1)

  * 1800 chains, N=20 beads per chain.
  * Box: Lx = Ly = 57 sigma (periodic), Lz = 90 sigma (`p p f`).
  * Substrate: hex monolayer of S beads at z = 0.5 sigma.
  * Initial polymer config: random-walk starting at z = zmin+1 with bond
    length ~ 0.97 sigma, filling a ~20 sigma slab.

In-plane area ~ 3249 sigma^2; with 36000 polymer beads and a final
melt density rho ~ 0.85, the equilibrium film thickness is
h = N_beads / (rho A) ~ 13 sigma, so h < L0 (typical Kremer-Grest L0 in
this model is ~ 16 sigma for symmetric lamellae).

## 3. Equilibration (sec. 4.3)

  * Pre-stage warmup (this implementation): soft-pair pushoff + FIRE
    minimization + Langevin nudge for 5000 LJ steps with `fix nve/limit`.
    Total ~ 5000 tau wall-time, no measurement value.
  * Stage 1: NVT (Nose-Hoover) at T=1.2 eps/kB for >= 240,000 tau.
    Tdamp = 1.0 tau. dt = 0.005 tau -> 48,000,000 steps.
  * Stage 2: NVT at T=0.8 eps/kB for 60,000 tau (cool from 1.2 to 0.8
    over the first 5000 tau, then hold). dt = 0.005, 12,000,000 steps.

Substrate is frozen with `fix setforce 0 0 0` throughout.

## 4. Vertical fraction (sec. 4.4, eq. 8)

    f_V = ( sum_xy [A(x,y) AND NOT B(x,y)] / (Lx Ly) ) / fA

where A(x,y), B(x,y) are projections of A/B bead density along z onto a
2D grid (default grid = 128).

  * f_V = 1.0 = perfectly vertical (A and B in disjoint x,y columns)
  * f_V = 0.0 = perfectly horizontal (every A column also has B in it)

The paper uses f_V approx 0.8 as the threshold for "vertical".

## 5. Practical settings used in this implementation

  * dt = 0.005 tau (paper does not state explicitly; this is the
    canonical Kremer-Grest value used by virtually all papers using
    this exact potential set).
  * `processors * * 1` - 2D in-plane domain decomposition, since the
    polymer occupies only the lower z-slab.
  * `comm_modify cutoff 5.0` - large ghost-atom cutoff to handle the
    significant displacements during soft-pair warmup.
  * `neighbor 1.0 bin` + `neigh_modify every 1 delay 0 check yes` -
    standard polymer-melt neighbor settings.

## 6. Trade-offs we did NOT make

  * Box size, chain count, chain length, run lengths, temperatures,
    LJ cutoff, FENE parameters all match the paper exactly.
  * The substrate density (3762 beads on a 57x57 hex) is dictated by
    sigma=1 hex packing; not a free parameter.

## 7. Trade-offs we DID make

  * Initial random-walk overlaps: the paper says "self-avoiding random
    walk algorithm". We use a non-self-avoiding random walk + a soft-
    pushoff stage; the latter eliminates overlaps before any
    measurements happen, so the equilibrated state is independent of
    this choice.
  * dt = 0.005 (paper: not stated). Standard for FENE+LJ.
  * Cool ramp at start of stage 2 (paper: not described). 5000 tau
    linear ramp from 1.2 to 0.8 then hold; this stabilizes the
    integrator across the temperature change.
