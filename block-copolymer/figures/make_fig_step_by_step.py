#!/usr/bin/env python3
"""Rebuild the step-by-step regime morphology figure with legible labels."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

RUN = Path(__file__).resolve().parent.parent / "step-by-step" / "run_fA0.50_alpha0_Gamma0.50"
OUT = Path(__file__).resolve().parent / "bcp_regime_step_by_step.png"

STAGES = [
    ("snapshot_first.png",        "initial\n$t = 0$"),
    ("snapshot_equil0_final.png", "equil_0\n$T = 1.2$"),
    ("snapshot_equil1_final.png", "equil_1\n$T = 1.2$"),
    ("snapshot_equil2_final.png", "equil_2\n$T = 1.2$"),
    ("snapshot_equil3_final.png", "equil_3\n$T = 1.2$"),
    ("snapshot_quench_final.png", "quench\n$T = 0.8$"),
]

TITLE_FS = 17
SUPTITLE_FS = 21


def autocrop(img, bg=255, tol=8):
    a = np.asarray(img.convert("RGB")).astype(int)
    mask = (np.abs(a - bg).max(axis=2) > tol)
    if not mask.any():
        return img
    rows, cols = np.where(mask)
    pad = 6
    top, bot = max(rows.min() - pad, 0), min(rows.max() + pad, a.shape[0] - 1)
    left, right = max(cols.min() - pad, 0), min(cols.max() + pad, a.shape[1] - 1)
    return img.crop((left, top, right + 1, bot + 1))


def main():
    imgs = [autocrop(Image.open(RUN / f)) for f, _ in STAGES]

    fig, axes = plt.subplots(1, len(STAGES), figsize=(4.0 * len(STAGES), 4.4),
                             facecolor="white")
    for ax, img, (_, label) in zip(axes, imgs, STAGES):
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(label, fontsize=TITLE_FS, pad=10)

    fig.suptitle(
        r"Step-by-step: morphology progression  "
        r"($f_A = 0.50$,  $\alpha = 0$,  $\Gamma = 0.50$),  "
        r"$10^7$ steps per stage",
        fontsize=SUPTITLE_FS, y=1.04,
    )
    fig.subplots_adjust(wspace=0.02)
    fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
