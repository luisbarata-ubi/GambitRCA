#!/usr/bin/env python3
"""Stage J figure: A@1 × window (log axis), per dataset; line = mean over offsets; dark band = min–max over
offsets; light band = bootstrap 95% CI at offset 0. Held-out solid, calibration dashed. Marks the window chosen on calibration."""
import sys
from pathlib import Path
import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = Path(sys.argv[1]); S = pd.read_csv(d / 'summary.csv'); Sel = pd.read_csv(d / 'selection.csv')
col = {'base': '#2a78b5', 'frozen': '#d1652a'}; lab = {'base': 'base Δ', 'frozen': 'frozen (Stage I)'}
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
for ax, ds, unit in [(axs[0], 'tracerca', 'min'), (axs[1], 'shapleyiq', 's')]:
    for role in ['base', 'frozen']:
        for sp, ls in [('evaluation', '-'), ('calibration', '--')]:
            q = S[(S.dataset == ds) & (S.role == role) & (S.split == sp)].sort_values('window')
            ax.plot(q.window, q['A@1_offmean'], ls, color=col[role], marker='o', ms=3, label=f"{lab[role]} — {'held-out' if sp == 'evaluation' else 'calibration'}")
            if sp == 'evaluation':
                ax.fill_between(q.window, q['A@1_lo_off0'], q['A@1_hi_off0'], color=col[role], alpha=0.12, lw=0)
                ax.fill_between(q.window, q['A@1_offmin'], q['A@1_offmax'], color=col[role], alpha=0.30, lw=0)
        w = Sel[(Sel.dataset == ds) & (Sel.role == role)].window_chosen_on_calibration.iloc[0]
        ax.axvline(w, color=col[role], lw=0.8, ls=':')
    ax.set_xscale('log'); ws = sorted(S[S.dataset == ds].window.unique()); ax.set_xticks(ws); ax.set_xticklabels([str(x) for x in ws])
    ax.set_xlabel(f'window ({unit})'); ax.set_ylabel('A@1 (mean over incident windows)'); ax.set_ylim(0, 1); ax.grid(alpha=0.3)
    ax.set_title(f"{'TraceRCA (16 calib. / 17 held-out)' if ds == 'tracerca' else 'ShapleyIQ semi-synthetic (143 / 148)'}")
axs[1].legend(fontsize=7, loc='lower left')
fig.text(0.5, -0.02, 'Dark band: min–max over 5 offsets; light band: 95% CI (offset 0), held-out only. Dotted line: window chosen on calibration.', ha='center', fontsize=8)
fig.tight_layout(); fig.savefig(d / 'A1_vs_window.png', bbox_inches='tight'); print('ok')
