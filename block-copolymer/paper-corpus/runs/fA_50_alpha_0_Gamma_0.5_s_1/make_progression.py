"""Assemble the morphology-progression figure: 6 stages × 3 views (POV-Ray, VMD top, VMD side)
   plus an fv-vs-stage plot at the bottom."""
import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from PIL import Image

ROOT = Path('/home2/smathur/matagent-diy/runs/fA_50_alpha_0_Gamma_0.5_s_1')
fv = json.loads((ROOT / 'fv_per_stage.json').read_text())

stage_meta = [
    (0, 'equil_0', 'T=1.2',         'anneal'),
    (1, 'equil_1', 'T=1.2',         'anneal'),
    (2, 'equil_2', 'T=1.2',         'anneal'),
    (3, 'equil_3', 'T: 1.2 → 0.8',  'quench'),
    (4, 'equil_4', 'T=0.8',         'final'),
    (5, 'equil_5', 'T=0.8',         'final'),
]

fig = plt.figure(figsize=(20, 10), facecolor='white')
gs = GridSpec(4, 6, figure=fig, hspace=0.05, wspace=0.05,
              height_ratios=[3.0, 1.5, 1.5, 1.6])

for col, (n, _name, Tstr, label) in enumerate(stage_meta):
    # Row 0: POV-Ray photorealistic perspective
    ax = fig.add_subplot(gs[0, col])
    img = Image.open(ROOT / 'povray' / f'stage{n}_pov.png')
    ax.imshow(img); ax.axis('off')
    cum_steps = (n + 1) * 200000
    ax.set_title(f'stage {n} ({label})\n{Tstr}, cumulative {cum_steps:,} steps\nfv = {fv[n]["fv"]:.3f}',
                 fontsize=11, pad=6)

    # Row 1: VMD perspective
    ax = fig.add_subplot(gs[1, col])
    img = Image.open(ROOT / 'renders' / f'stage_{n}_persp.png')
    ax.imshow(img); ax.axis('off')
    if col == 0: ax.set_ylabel('VMD\nperspective', fontsize=10, rotation=0, ha='right', va='center', labelpad=30)

    # Row 2: VMD top
    ax = fig.add_subplot(gs[2, col])
    img = Image.open(ROOT / 'renders' / f'stage_{n}_top.png')
    ax.imshow(img); ax.axis('off')
    if col == 0: ax.set_ylabel('VMD\ntop', fontsize=10, rotation=0, ha='right', va='center', labelpad=30)

# Row 3: fv vs stage
ax = fig.add_subplot(gs[3, :])
xs = [r['stage'] for r in fv]
ys = [r['fv'] for r in fv]
ax.plot(xs, ys, 'o-', lw=2.0, ms=10, color='#444')
for x, y in zip(xs, ys):
    ax.annotate(f'{y:.3f}', (x, y), textcoords='offset points', xytext=(0, 9),
                ha='center', fontsize=10)
# Shade quench region
ax.axvspan(2.5, 3.5, alpha=0.12, color='steelblue', label='quench (T: 1.2 → 0.8)')
ax.axvspan(3.5, 5.5, alpha=0.12, color='goldenrod', label='final (T=0.8)')
ax.set_xticks(xs)
ax.set_xticklabels([f'equil_{n}\n({(n+1)*200000:,})' for n in xs], fontsize=9)
ax.set_xlabel('cascade stage (cumulative steps)', fontsize=11)
ax.set_ylabel('vertical fraction $f_V$', fontsize=11)
ax.set_ylim(0, 1.0)
ax.axhline(0.8, ls='--', color='red', alpha=0.4, label='paper $f_V$ ≈ 0.8 target')
ax.legend(loc='lower right', fontsize=10, framealpha=0.85)
ax.grid(alpha=0.3)

fig.suptitle('Morphology progression — fA = 0.50, α = 0, Γ = 0.50  (lamellar at neutral substrate)',
             fontsize=14, y=0.995)
fig.savefig(ROOT / 'progression.png', dpi=120, bbox_inches='tight')
print(f"wrote {ROOT/'progression.png'}")
