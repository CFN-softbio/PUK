# Paper only regime

**Paper:** Section 2.2, Table 8, Figure 5(c); prompt in Appendix C.2
**Run:** Claude Code, June 2026, given only the paper

## Prompt

```
Attached is a paper. I want to be able to run simulations the same way they were done in the paper. Figure everything
out and capture it in whatever form (skills, scripts, documentation) a future Claude Code session, or you later, can
use to reproduce the working patterns. Then run the simulation cascade for fA = 0.50, α = 0, Γ = 0.50, and show me how
the morphology progresses through the stages.
```

## Outputs

| Path | Contents |
|---|---|
| `.claude/skills/bcp-thinfilm-md/SKILL.md` | The skill |
| `docs/protocol.md` | Protocol extracted from the paper |
| `scripts/` | Initial-configuration builder, LAMMPS input generator, cascade runner, f<sub>V</sub> analysis, renderers |
| `runs/fA0.50_a0.00_G0.50/initial.data`, `in.equil1`, `in.equil2`, `params.txt` | Simulation inputs |
| `runs/fA0.50_a0.00_G0.50/log.lammps`, `stage1.log`, `stage2.log`, `cascade.out` | LAMMPS logs |
| `runs/fA0.50_a0.00_G0.50/fV_stage1.json`, `fV_full.json` | f<sub>V</sub> along the run |
| `runs/fA0.50_a0.00_G0.50/*.png` | Initial configuration and morphology panels |

Trajectories and restart files are not included.
