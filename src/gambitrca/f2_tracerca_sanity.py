#!/usr/bin/env python3
"""Etapa F2 (diagnóstico): porque é que o TraceRCA (NetManAIOps/TraceRCA@b9087c7) fica abaixo do valor publicado
(A@1 0,88 no sujeito B da Tabela II do artigo IWQoS'21, que o GambitRCA cita) no dataset TraceRCA.
Corre no venv third_party/.venv-tracerca. Variantes (todas com o código dos autores; só muda a entrada/os limiares):
  F      : protocolo da Etapa F (história [início-60, início-5) min; FISHER=3 do Makefile; deteção própria).
  delta01: F com delta_fs = 0,1 (valor por omissão do artigo, Sec. III-B) em vez de FISHER=3 do Makefile.
  slot   : história como no artigo: último slot de igual duração [início-5, início) min + mesmo slot do dia anterior,
           excluindo as janelas de todos os incidentes conhecidos (o artigo exclui "known previous faulty durations").
  slot01 : slot + delta_fs = 0,1 (o mais próximo do protocolo do artigo).
  oracle_trace : predict = rótulo do trace (máximo da coluna anomaly no trace) em todas as invocações do trace.
  oracle : deteção perfeita ao nível da invocação: predict = coluna anomaly da linha (rótulo dos autores).
  oracle_test80: oracle, só nos 80% de traces de teste (o artigo usa 20% para treino dos supervisionados), seed 0.
Casos: os 33 incidentes (e o subconjunto dos 17 retidos). Métricas como na Etapa F.
O TraceRCA não usa span_id nem a árvore de chamadas (só os pares source->target e os conjuntos de serviços por trace),
por isso a reconstrução da árvore da Etapa F não o afeta."""
import json, sys, time, subprocess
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
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
    sys.exit('commit primeiro')
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()

def localize(df, players):
    df = df.reset_index(drop=True)
    if int(df.groupby('trace_id').predict.max().sum()) == 0: return None, 'no_abnormal_trace'
    try: ret = TraceRCA()(df, min_support_rate=0.1, k=100, predict_column='predict', quiet=True, forbidden_names=FORBID, enable_PRFL=False)
    except Exception as e: return None, f'error:{type(e).__name__}'
    if not ret: return None, 'no_frequent_pattern'
    pos = {s: i for i, s in enumerate(ret)}
    return np.array([len(ret) - pos[p] if p in pos else 0 for p in players], float), 'ok'

def detect(inc, hist, delta):
    inc = inc.set_index(['source', 'target'], drop=False).sort_index(); hist = hist.set_index(['source', 'target'], drop=False).sort_index()
    hg = {k: g for k, g in hist.groupby(level=[0, 1])}; ig = {k: g for k, g in inc.groupby(level=[0, 1])}
    useful, cache = {}, {}
    for k in set(hg) & set(ig):
        for f in FEATS:
            ref = hg[k][f].values.astype(float)
            cache[f"reference-{k[0]}-{k[1]}-{f}-mean-variance"] = {'mean': ref.mean(), 'std': max(ref.std(), 0.1)}
            if stderr_criteria(np.sort(ig[k][f].values.astype(float)), np.sort(ref), delta): useful.setdefault(k, []).append(f)
    return anomaly_detection_3sigma(inc.copy(), 'predict', None, useful, cache)

players = json.loads(Path('results/prep/tracerca/players.json').read_text())['tracerca']
sp = pd.read_csv('results/C_protocol/split_tracerca/split.csv', dtype={'case_id': str}); ev = set(sp.case_id[sp.split == 'evaluation'])
cases = pd.read_csv('results/prep/tracerca/cases.csv', dtype={'case_id': str})
need = set()
for c in cases.itertuples():
    need.update(range(c.start_tick - 60, c.end_tick)); need.update(range(c.start_tick - 1440 - 5, c.start_tick - 1440))
cache_f = out / 'extract_full.pkl'
if cache_f.exists(): X = pd.read_pickle(cache_f)
else:
    parts = []
    for d in pd.read_csv(str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'), usecols=['trace_id', 'timestamp', 'latency', 'succ', 'source', 'target', 'anomaly'],
                         dtype={'trace_id': str, 'source': str, 'target': str}, chunksize=5_000_000):
        parts.append(d[(d.timestamp // 60000).isin(need)])
    X = pd.concat(parts, ignore_index=True); X.to_pickle(cache_f)
X = X[X.latency >= 0].copy(); X['source'] = X.source.fillna('<entry>'); X = X[X.source != X.target]
X['tstart'] = X.trace_id.map(X.groupby('trace_id').timestamp.min())
X['http_status'] = np.where(X.succ.astype(str).str.lower().isin(['true', '1', '1.0']), 2, 5)
X['trace_anom'] = X.trace_id.map(X.groupby('trace_id').anomaly.max())
faulty = [(c.start_tick * 60000, c.end_tick * 60000) for c in cases.itertuples()]
def not_faulty(df):
    m = np.ones(len(df), bool)
    for a, b in faulty: m &= ~((df.tstart >= a) & (df.tstart < b)).values
    return df[m]
cols = ['trace_id', 'source', 'target', 'latency', 'http_status']
rng = np.random.default_rng(0)
V = ['F', 'delta01', 'slot', 'slot01', 'oracle_trace', 'oracle', 'oracle_test80']; rows = {v: [] for v in V}; det = []
for c in cases.itertuples():
    s0, s1 = c.start_tick * 60000, c.end_tick * 60000
    inc = X[(X.tstart >= s0) & (X.tstart < s1)]
    hF = X[(X.tstart >= s0 - 3600000) & (X.tstart < s0 - 300000)]
    hS = not_faulty(X[((X.tstart >= s0 - 300000) & (X.tstart < s0)) | ((X.tstart >= s0 - 86400000 - 300000) & (X.tstart < s0 - 86400000))])
    r = dict(case_id=c.case_id, root=c.root, evaluation=c.case_id in ev, n_traces=inc.trace_id.nunique(),
             label_abnormal_traces=int(inc.groupby('trace_id').trace_anom.max().sum()), hist_slot_traces=hS.trace_id.nunique())
    for v, h, dl in [('F', hF, 3), ('delta01', hF, 0.1), ('slot', hS, 3), ('slot01', hS, 0.1)]:
        df = detect(inc[cols], h[cols], dl); s, st = localize(df, players)
        r[f'{v}_status'] = st; r[f'{v}_det_abnormal'] = int(df.groupby('trace_id').predict.max().sum())
        rows[v].append(case_row(s, c.root, players, ok=s is not None))
    o = inc[cols + ['trace_anom']].rename(columns={'trace_anom': 'predict'})
    s, st = localize(o, players); r['oracle_trace_status'] = st; rows['oracle_trace'].append(case_row(s, c.root, players, ok=s is not None))
    o = inc[cols + ['anomaly']].rename(columns={'anomaly': 'predict'})
    s, st = localize(o, players); r['oracle_status'] = st; rows['oracle'].append(case_row(s, c.root, players, ok=s is not None))
    tids = o.trace_id.unique(); keep = set(rng.choice(tids, size=int(round(0.8 * len(tids))), replace=False))
    s, st = localize(o[o.trace_id.isin(keep)], players); r['oracle_test80_status'] = st
    rows['oracle_test80'].append(case_row(s, c.root, players, ok=s is not None))
    det.append(r); print(r, flush=True)
D = pd.DataFrame(det); D.to_csv(out / 'detail.csv', index=False); res = []
evm = D.evaluation.values
for v in V:
    A = np.array(rows[v])
    res.append(dict(variant=v, subset='all33', **summarize(A)))
    res.append(dict(variant=v, subset='eval17', **summarize(A[evm])))
    pd.DataFrame(A, columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(case_id=D.case_id).to_csv(out / f'cases_{v}.csv', index=False)
R = pd.DataFrame(res); R.to_csv(out / 'summary.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00, doc=__doc__), indent=2, ensure_ascii=False))
print(R[['variant', 'subset', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR']].round(3).to_string())
