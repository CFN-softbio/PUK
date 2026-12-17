#!/usr/bin/env python3
"""Rebuild the paper+corpus regime morphology figure with legible labels."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from PIL import Image

ROOT = (Path(__file__).resolve().parent.parent
        / "paper-corpus" / "runs" / "fA_50_alpha_0_Gamma_0.5_s_1")
OUT = Path(__file__).resolve().parent / "bcp_regime_paper_corpus.png"

fv = json.loads((ROOT / "fv_per_stage.json").read_text())

stage_meta = [
    (0, "T = 1.2", "anneal"),
    (1, "T = 1.2", "anneal"),
    (2, "T = 1.2", "anneal"),
    (3, r"T: 1.2 $\rightarrow$ 0.8", "quench"),
    (4, "T = 0.8", "final"),
    (5, "T = 0.8", "final"),
]

TITLE_FS = 15
ROWLAB_FS = 15
ANNOT_FS = 13
TICK_FS = 12
AXLAB_FS = 16
LEGEND_FS = 13
SUPTITLE_FS = 20

fig = plt.figure(figsize=(21, 11.5), facecolor="white")
gs = GridSpec(4, 6, figure=fig, hspace=0.08, wspace=0.04,
              height_ratios=[3.0, 1.5, 1.5, 1.8])

for col, (n, Tstr, label) in enumerate(stage_meta):
    cum = (n + 1) * 200000

    ax = fig.add_subplot(gs[0, col])
    ax.imshow(Image.open(ROOT / "povray" / f"stage{n}_pov.png"))
    ax.axis("off")
    ax.set_title(f"stage {n} ({label})\n{Tstr}\n{cum:,} steps\n"
                 rf"$f_V$ = {fv[n]['fv']:.3f}",
                 fontsize=TITLE_FS, pad=8, linespacing=1.45)

    ax = fig.add_subplot(gs[1, col])
    ax.imshow(Image.open(ROOT / "renders" / f"stage_{n}_persp.png"))
    ax.axis("off")
    if col == 0:
        ax.text(-0.06, 0.5, "VMD\nperspective", transform=ax.transAxes,
                fontsize=ROWLAB_FS, ha="right", va="center")

    ax = fig.add_subplot(gs[2, col])
    ax.imshow(Image.open(ROOT / "renders" / f"stage_{n}_top.png"))
    ax.axis("off")
    if col == 0:
        ax.text(-0.06, 0.5, "VMD\ntop view", transform=ax.transAxes,
                fontsize=ROWLAB_FS, ha="right", va="center")

ax = fig.add_subplot(gs[3, :])
xs = [r["stage"] for r in fv]
ys = [r["fv"] for r in fv]
ax.plot(xs, ys, "o-", lw=2.4, ms=11, color="#333")
for x, y in zip(xs, ys):
    ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points", xytext=(0, 11),
                ha="center", fontsize=ANNOT_FS)
ax.axvspan(2.5, 3.5, alpha=0.12, color="steelblue",
           label=r"quench (T: 1.2 $\rightarrow$ 0.8)")
ax.axvspan(3.5, 5.5, alpha=0.12, color="goldenrod", label="final (T = 0.8)")
ax.axhline(0.8, ls="--", color="red", alpha=0.55,
           label=r"paper threshold $f_V \approx 0.8$")
ax.set_xticks(xs)
ax.set_xticklabels([f"equil_{n}\n({(n + 1) * 200000:,})" for n in xs],
                   fontsize=TICK_FS)
ax.tick_params(axis="y", labelsize=TICK_FS)
ax.set_xlabel("cascade stage (cumulative steps)", fontsize=AXLAB_FS)
ax.set_ylabel(r"vertical fraction $f_V$", fontsize=AXLAB_FS)
ax.set_ylim(0, 1.0)
ax.legend(loc="lower right", fontsize=LEGEND_FS, framealpha=0.9)
ax.grid(alpha=0.3)

fig.suptitle(r"Paper + corpus: morphology progression  "
             r"($f_A = 0.50$,  $\alpha = 0$,  $\Gamma = 0.50$)",
             fontsize=SUPTITLE_FS, y=0.995)
fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor="white")
print(f"wrote {OUT}")
