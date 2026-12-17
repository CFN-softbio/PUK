# Part II: Constructing PUKs from scratch

Materials for Section 2.2 of the paper. A coding agent (Claude Code) builds PUKs, here agent skill files, for one result
of a coarse-grained molecular-dynamics study of block-copolymer thin films (Bae, Noack and Yager, *Nanoscale* **15**,
6901, 2023), and then uses them to reproduce the simulation point f<sub>A</sub> = 0.5, α = 0, Γ = 0.5. The build is
repeated under three regimes that differ in how closely a human supervises it.

| Regime | Folder | What the agent was given | Paper |
|---|---|---|---|
| Step-by-step | [`step-by-step/`](step-by-step/) | Five hand-decomposed subtasks, each verified before the next; access to the original researcher's corpus | Table 8, Fig. 5(a) |
| Paper + corpus | [`paper-corpus/`](paper-corpus/) | One prompt, the paper, and access to the original researcher's corpus | Table 8, Fig. 5(b), Appendix C.1 |
| Paper only | [`paper-only/`](paper-only/) | One prompt and the paper | Table 8, Fig. 5(c), Appendix C.2 |

## Contents

### `step-by-step/`

| Path | Contents |
|---|---|
| `CLAUDE.md` | The project instructions the build ran with: a description of the corpus index |
| `.claude/skills/*/SKILL.md` | The five skills: `fetch-bcp-canonical`, `relabel-bcp-canonical`, `generate-lammps-input-script`, `run-lammps-cascade`, `visualize-bcp-simulation` |
| `relabel.py`, `generate_in_equil.py`, `run_local.py` | Helper scripts written during the build |
| `dropbox_download.py` | The corpus downloader the skills call |
| `run_fA0.50_alpha0_Gamma0.50/` | The LAMMPS input (`in.equil.txt`), the final snapshot of each stage, and the progression panel (Fig. 5a) |

This regime has no single prompt: each skill was requested and checked separately.

### `paper-corpus/`

| Path | Contents |
|---|---|
| `prompt.md` | The prompt |
| `CLAUDE.md` | The project instructions the build ran with: a description of the corpus index |
| `skills/bcp-md/` | The skill (`SKILL.md`) with its scripts (run driver, input editor, f<sub>V</sub> calculation) and templates (LAMMPS input, job script) |
| `REPRODUCTION.md`, `workspace/WORKLOG.md`, `workspace/FILES.md` | The agent's final report, running log, and file inventory |
| `dropbox_download.py` | The corpus downloader the skill calls |
| `runs/fA_50_alpha_0_Gamma_0.5_s_1/` | The LAMMPS input (`in.equil.txt`), run log (`cascade.log`), f<sub>V</sub> per stage (`fv_per_stage.json`), VMD renders (`renders/`), POV-Ray renders (`povray/`), `progression.png`, and the scripts that drove the run |

### `paper-only/`

| Path | Contents |
|---|---|
| `prompt.md` | The prompt |
| `.claude/skills/bcp-thinfilm-md/SKILL.md` | The skill |
| `docs/protocol.md`, `scripts/` | Protocol notes and the scripts the skill uses |
| `runs/fA0.50_a0.00_G0.50/` | Inputs (`initial.data`, `in.equil1`, `in.equil2`, `params.txt`), LAMMPS logs, f<sub>V</sub> results, and morphology panels |

### `figures/`

The three panels of Fig. 5 and the scripts that assemble them. `make_fig_step_by_step.py` and
`make_fig_paper_corpus.py` rebuild their panels from the images in this folder; `make_fig_paper_only.py` reads the
simulation trajectories, which are not included.

## What is not included

Everything the three builds wrote and used is here as it was. Left out:

- **The original researcher's corpus.** It is not public, so the corpus index, the files the agent downloaded from it
  (initial configurations, source code, analysis and rendering scripts), and the access credentials are not included.
  The step-by-step and paper + corpus skills refer to these files, so they are a record of what was built rather than
  something that runs from this repository alone.
- **The paper PDF** given to the two single-pass builds (Bae, Noack and Yager, *Nanoscale* **15**, 6901, 2023).
- **Trajectories, restart files and data files** (several GB).

The paper-only build does not use the corpus and is complete apart from its trajectories and restart files.
