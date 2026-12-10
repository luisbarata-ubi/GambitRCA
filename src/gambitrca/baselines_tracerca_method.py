#!/usr/bin/env python3
"""Etapa F: método TraceRCA (código oficial github.com/NetManAIOps/TraceRCA @ b9087c7, em third_party/TraceRCA)
nos dois datasets, no protocolo comum. Corre no venv separado third_party/.venv-tracerca.

Pipeline dos autores (Makefile, hiperparâmetros por omissão: FISHER=3, SIGMA=1, SUPPORT=0.1, K=100):
  1. seleção de atributos por invocação (source,target): run_selecting_features.stderr_criteria(emp, ref, 3);
  2. deteção 3-sigma por invocação: run_anomaly_detection_invo.anomaly_detection_3sigma com threshold=1 e
     média/desvio de referência (desvio >= 0,1) calculados na história normal, como em run_anomaly_detection_prepare_model;
  3. localização: run_localization_association_rule_mining_20210516.TraceRCA()(df, min_support_rate=0.1, k=100,
     forbidden_names={'gateway','<entry>'}) -> lista ordenada de serviços.
  Atributos: latency (ms) e http_status (classe: 2xx->2, 5xx->5; 0->9 como no encoder).
  Não aplico inject_noise (com ruído 0 vira 1% das invocações anómalas para normais, é parte da experiência de ruído).
Entradas (sem rótulos):
  TraceRCA: incidente = traces que começam em [início, fim); história normal = [início-60, início-5) min
    (as mesmas janelas do MicroRank). http_status a partir de succ (True->2, False->5). Chamada de entrada: source='<entry>'.
  ShapleyIQ: incidente = traces do ficheiro do cenário; história normal = traces sem cenário (pool da Etapa B).
    source = serviço do span pai (ou '<entry>'), target = serviço do span; http_status de tags http.status_code.
  Chamadas com source == target são descartadas (como em run_invo_encoding).
Score: posição na lista do TraceRCA (n - posição); serviços fora da lista = 0. Sem padrões frequentes -> falha (n+1).
"""
import os
import argparse, json, sys, time, resource, subprocess, contextlib, io
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'third_party/TraceRCA'), str(HERE)]
from loguru import logger; logger.remove()
from run_selecting_features import stderr_criteria
from run_anomaly_detection_invo import anomaly_detection_3sigma
from run_localization_association_rule_mining_20210516 import TraceRCA
from baselines_common import case_row, summarize
FEATS = ['latency', 'http_status']; FORBID = frozenset({'gateway', '<entry>'})

def tracerca_rank(inc, hist, players):
    inc = inc.set_index(['source', 'target'], drop=False).sort_index()
    hist = hist.set_index(['source', 'target'], drop=False).sort_index()
    idx = np.intersect1d(np.unique(inc.index.values), np.unique(hist.index.values))
    useful, cache = {}, {}
    hg = {k: g for k, g in hist.groupby(level=[0, 1])}; ig = {k: g for k, g in inc.groupby(level=[0, 1])}
    for k in idx:
        for f in FEATS:
            ref = hg[k][f].values.astype(float)
            cache[f"reference-{k[0]}-{k[1]}-{f}-mean-variance"] = {'mean': ref.mean(), 'std': max(ref.std(), 0.1)}
            if stderr_criteria(np.sort(ig[k][f].values.astype(float)), np.sort(ref), 3): useful.setdefault(k, []).append(f)
    df = anomaly_detection_3sigma(inc.copy(), 'predict', None, useful, cache)
    df = df.reset_index(drop=True)
    n_ab = int(df.groupby('trace_id').predict.max().sum())
    if n_ab == 0: return None, 'no_abnormal_trace', len(useful), n_ab
    try:
        ret = TraceRCA()(df, min_support_rate=0.1, k=100, predict_column='predict', quiet=True, forbidden_names=FORBID, enable_PRFL=False)
    except Exception as e:
        return None, f'error:{type(e).__name__}', len(useful), n_ab
    if not ret: return None, 'no_frequent_pattern', len(useful), n_ab
    pos = {s: i for i, s in enumerate(ret)}
    return np.array([len(ret) - pos[p] if p in pos else 0 for p in players], float), 'ok', len(useful), n_ab

p = argparse.ArgumentParser(); p.add_argument('--dataset', choices=['tracerca', 'shapleyiq'], required=True)
p.add_argument('--output', required=True)
p.add_argument('--data', default=os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
p.add_argument('--extract', default='results/F_baselines/tracerca/extract.pkl')
p.add_argument('--ref-before', type=int, default=60); p.add_argument('--ref-gap', type=int, default=5)
a = p.parse_args(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
    sys.exit('Há alterações por gravar em src/: faz git commit antes de correr.')
up = subprocess.run(['git', '-C', str(ROOT / 'third_party/TraceRCA'), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
rows, detail, t_alg = [], [], 0.0
if a.dataset == 'tracerca':
    players = json.loads(Path('results/prep/tracerca/players.json').read_text())['tracerca']
    sp = pd.read_csv('results/C_protocol/split_tracerca/split.csv', dtype={'case_id': str}); ev = set(sp.case_id[sp.split == 'evaluation'])
    cases = pd.read_csv('results/prep/tracerca/cases.csv', dtype={'case_id': str}); cases = cases[cases.case_id.isin(ev)]
    X = pd.read_pickle(a.extract)
    X = X[X.latency >= 0].copy(); X['tstart'] = X.trace_id.map(X.groupby('trace_id').timestamp.min())
    X['source'] = X.source.fillna('<entry>'); X = X[X.source != X.target]
    # succ não está no extract: ler só as linhas necessárias
    print('a ler succ...', flush=True)
    need = set(X.trace_id.unique()); parts = []
    for d in pd.read_csv(str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'), usecols=['trace_id', 'timestamp', 'source', 'target', 'succ'],
                         dtype={'trace_id': str, 'source': str, 'target': str}, chunksize=5_000_000):
        parts.append(d[d.trace_id.isin(need)])
    S = pd.concat(parts, ignore_index=True); S['source'] = S.source.fillna('<entry>')
    S = S.drop_duplicates(['trace_id', 'timestamp', 'source', 'target'])
    X = X.merge(S, on=['trace_id', 'timestamp', 'source', 'target'], how='left')
    X['http_status'] = np.where(X.succ.astype(str).str.lower().isin(['true', '1', '1.0']), 2, 5)
    missing_succ = int(X.succ.isna().sum())
    for c in cases.itertuples():
        s0, s1 = c.start_tick * 60000, c.end_tick * 60000
        inc = X[(X.tstart >= s0) & (X.tstart < s1)][['trace_id', 'source', 'target', 'latency', 'http_status']]
        hist = X[(X.tstart >= s0 - a.ref_before * 60000) & (X.tstart < s0 - a.ref_gap * 60000)][['trace_id', 'source', 'target', 'latency', 'http_status']]
        t = time.perf_counter(); s, status, nu, nab = tracerca_rank(inc, hist, players); dt = time.perf_counter() - t; t_alg += dt
        rows.append(case_row(s, c.root, players, ok=s is not None))
        detail.append(dict(case_id=c.case_id, root=c.root, n_traces=inc.trace_id.nunique(), n_hist_traces=hist.trace_id.nunique(),
                           useful_pairs=nu, abnormal_traces=nab, status=status, sec_TraceRCA=dt)); print(detail[-1], flush=True)
    extra = dict(missing_succ_rows=missing_succ)
else:
    players = json.loads(Path('results/prep/shapleyiq/players.json').read_text())['shapleyiq']
    cases = pd.read_csv('results/prep/shapleyiq/cases.csv'); cases = cases[cases.evaluation.astype(bool)]
    sc = pd.read_csv('results/prep/shapleyiq_raw/scenarios.csv').set_index('scenario')
    tr = pd.read_csv('results/prep/shapleyiq_raw/traces.csv.gz', dtype={'scenario': str})
    D = Path(a.data)
    def invo(trace, tid):
        sv = {s['spanId']: s['serviceName'] for s in trace}; r = []
        for s in trace:
            code = next((int(x['value']) for x in s.get('tags', []) if x.get('key') == 'http.status_code'), 200)
            r.append((tid, sv.get(s.get('parentSpanId'), '<entry>'), s['serviceName'], s['elapsed'] / 1000.0, code // 100 if code != 0 else 9))
        return r
    H = []
    for tid in tr[tr.scenario.isna()].trace_id:
        f = D / 'traces' / f'{tid}.json'
        if f.exists(): H += invo(json.load(open(f)), tid)
    hist = pd.DataFrame(H, columns=['trace_id', 'source', 'target', 'latency', 'http_status']); hist = hist[hist.source != hist.target]
    for c in cases.itertuples():
        fname = sc.loc[c.case_id, 'file']; f = D / fname if (D / fname).exists() else D / '20220415' / fname
        I = []
        for i, x in enumerate(json.load(open(f))): I += invo(json.loads(x['trace']), f'a{i}')
        inc = pd.DataFrame(I, columns=hist.columns); inc = inc[inc.source != inc.target]
        t = time.perf_counter(); s, status, nu, nab = tracerca_rank(inc, hist, players); dt = time.perf_counter() - t; t_alg += dt
        rows.append(case_row(s, c.root, players, ok=s is not None))
        detail.append(dict(case_id=c.case_id, root=c.root, n_traces=inc.trace_id.nunique(), useful_pairs=nu, abnormal_traces=nab, status=status, sec_TraceRCA=dt))
    extra = dict(hist_traces=int(hist.trace_id.nunique()))
R = pd.DataFrame([dict(dataset=a.dataset, method='TraceRCA', seconds_total=t_alg, **summarize(rows))])
R.to_csv(out / 'summary.csv', index=False); pd.DataFrame(detail).to_csv(out / 'detail.csv', index=False)
pd.DataFrame(rows, columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(case_id=cases.case_id.values, method='TraceRCA').to_csv(out / 'cases_TraceRCA.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, upstream=f'NetManAIOps/TraceRCA@{up}', **extra,
    seconds=time.perf_counter() - t00, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, doc=__doc__), indent=2, ensure_ascii=False))
print(pd.DataFrame(detail).status.value_counts().to_string()); print(R.round(3).to_string())
