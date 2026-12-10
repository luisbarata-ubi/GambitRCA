#!/usr/bin/env python3
"""Figura da Etapa J: A@1 × janela (eixo log), por dataset; linha = média sobre offsets; banda escura = mín–máx dos
offsets; banda clara = IC95 bootstrap no offset 0. Retidos a cheio, calibração a tracejado. Marca a janela escolhida na calibração."""
import sys
from pathlib import Path
import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = Path(sys.argv[1]); S = pd.read_csv(d / 'summary.csv'); Sel = pd.read_csv(d / 'selection.csv')
col = {'base': '#2a78b5', 'frozen': '#d1652a'}; lab = {'base': 'base Δ', 'frozen': 'congelada (Etapa I)'}
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
for ax, ds, unit in [(axs[0], 'tracerca', 'min'), (axs[1], 'shapleyiq', 's')]:
    for role in ['base', 'frozen']:
        for sp, ls in [('evaluation', '-'), ('calibration', '--')]:
            q = S[(S.dataset == ds) & (S.role == role) & (S.split == sp)].sort_values('window')
            ax.plot(q.window, q['A@1_offmean'], ls, color=col[role], marker='o', ms=3, label=f"{lab[role]} — {'retidos' if sp == 'evaluation' else 'calibração'}")
            if sp == 'evaluation':
                ax.fill_between(q.window, q['A@1_lo_off0'], q['A@1_hi_off0'], color=col[role], alpha=0.12, lw=0)
                ax.fill_between(q.window, q['A@1_offmin'], q['A@1_offmax'], color=col[role], alpha=0.30, lw=0)
        w = Sel[(Sel.dataset == ds) & (Sel.role == role)].window_chosen_on_calibration.iloc[0]
        ax.axvline(w, color=col[role], lw=0.8, ls=':')
    ax.set_xscale('log'); ws = sorted(S[S.dataset == ds].window.unique()); ax.set_xticks(ws); ax.set_xticklabels([str(x) for x in ws])
    ax.set_xlabel(f'janela ({unit})'); ax.set_ylabel('A@1 (média nas janelas do incidente)'); ax.set_ylim(0, 1); ax.grid(alpha=0.3)
    ax.set_title(f"{'TraceRCA (16 calib. / 17 retidos)' if ds == 'tracerca' else 'ShapleyIQ semi-sintético (143 / 148)'}")
axs[1].legend(fontsize=7, loc='lower left')
fig.text(0.5, -0.02, 'Banda escura: mín–máx sobre 5 offsets; banda clara: IC95 (offset 0), só nos retidos. Linha pontilhada: janela escolhida na calibração.', ha='center', fontsize=8)
fig.tight_layout(); fig.savefig(d / 'A1_vs_window.png', bbox_inches='tight'); print('ok')
