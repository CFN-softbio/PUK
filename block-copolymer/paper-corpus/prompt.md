# Paper + corpus regime

**Paper:** Section 2.2, Table 8, Figure 5(b); prompt in Appendix C.1
**Run:** Claude Code, June 2026, given the paper and access to the original researcher's corpus

## Prompt

```
You have access to a Dropbox corpus (via paths.txt + dropbox_download.py) and a paper (paper.pdf) that was authored
from a subset of the data in that corpus. The Dropbox is the working filesystem of a materials-science researcher:
hundreds of simulation outputs, input-generation scripts, analysis scripts, databases, rendering pipelines — the full
research environment they used to design, run, analyze, and visualize their experiments. The paper is one outcome of
that work.

Your job is to extract the tacit procedural knowledge embedded in this corpus and build it into something a future
Claude Code session (or you, later) can use to reproduce the researcher's working patterns — set up new simulations,
run them the same way they did, analyze the results the same way, and produce the same kind of figures.

Capture this knowledge in whatever form makes it reusable: skills, scripts, documentation, conventions tables —
whatever fits the workflow you uncover. The goal isn't to summarize the paper or describe the corpus; it's to make the
implicit "how this researcher works" explicit and executable.

Strongly prefer using scripts that already exist in the corpus over writing new ones. The researcher's environment
should contain almost everything needed — input generation, parameter setup, analysis, visualization — so before
writing anything new, search the corpus thoroughly. Only write a new script if you've confirmed nothing in the corpus
covers what you need.

The exception is execution: the researcher worked on a different machine (a SLURM cluster). For actually launching
simulations on this host, you'll likely need to adapt the corpus's launch machinery to local mpirun/lmp invocations.
Even there, reuse as much from the corpus as possible — input scripts, file-staging logic, parameter conventions — and
only diverge where the host environment forces you to.

Keep a running log of your work as you go, and produce a final report at the end.
```

## Outputs

| Path | Contents |
|---|---|
| `skills/bcp-md/SKILL.md` | The skill |
| `skills/bcp-md/scripts/`, `skills/bcp-md/templates/job_local.sh` | Scripts and job template written for the skill |
| `REPRODUCTION.md` | Final report |
| `workspace/WORKLOG.md` | Running log |
| `runs/fA_50_alpha_0_Gamma_0.5_s_1/fv_per_stage.json` | f<sub>V</sub> at the end of each stage |
| `runs/fA_50_alpha_0_Gamma_0.5_s_1/renders/`, `povray/` | VMD and POV-Ray renders of each stage |
| `runs/fA_50_alpha_0_Gamma_0.5_s_1/progression.png` | Morphology progression |
| `runs/fA_50_alpha_0_Gamma_0.5_s_1/*.sh`, `*.py` | Scripts that drove the run, the renders and the f<sub>V</sub> calculation |

Files copied or adapted from the researcher's corpus are not included; see the [folder README](../README.md).
