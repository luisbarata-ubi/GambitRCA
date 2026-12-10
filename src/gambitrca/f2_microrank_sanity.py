#!/usr/bin/env python3
"""Etapa F2 (diagnóstico): MicroRank no dataset ShapleyIQ o mais próximo possível do protocolo do repositório do ShapleyIQ
(experiment_jaeger.get_evaluator -> Evaluator -> RunRCA.run_MicroRank, com RCADataJaeger.get_traces).
O protocolo deles (código lido em third_party/ShapleyIQ @ 8d964f6):
  - traces anómalos = traces do Jaeger que passam no serviço injetado com duração >= atraso injetado (minDuration);
  - traces normais  = traces do Jaeger que passam no serviço injetado com duração < atraso (maxDuration), na mesma janela
    (look_back = 15+20+30·n+60 s); ou seja, a separação normal/anómalo usa o serviço injetado (rótulo);
  - estatísticas da raiz (MaxDuration): média/desvio da série de 5 s da operação raiz nessa janela (Prometheus/Trace2Metric);
  - root_id = raiz do primeiro trace anómalo; n_sigma = 1; avaliação: lista de operações ordenada, deduplicada por serviço
    (operation_to_service), acerto top-k se a raiz está nos k primeiros serviços.
O que não existe no dataset publicado: os traces normais da janela (só foram gravados os anómalos, filtrados por
minDuration) e as séries de 5 s. Aproximação:
  normais = traces do pool (sem cenário) que passam no serviço injetado com todos os spans desse serviço < atraso;
  amostra 1:1 com os anómalos (seed 1) ou todos; estatísticas = média/desvio das durações da raiz root_id nos traces
  normais ∪ anómalos (a série deles também inclui o período anómalo).
"""
import os
import json, sys, time, subprocess
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / 'shims'), str(ROOT / 'third_party/ShapleyIQ'), str(HERE)]
from rca4tracing.rca.baselines.MicroRank import MicroRank
def operation_to_service(rca_result):  # cópia literal de rca4tracing/rca/experiment/evaluator.py (que importa matplotlib)
    rca_services = [item.split(':')[0] for item in rca_result]
    dedup_result = []
    for service in rca_services:
        if service not in dedup_result:
            dedup_result.append(service)
    return dedup_result
from rca4tracing.datasources.logstore.log_service_client import LogServiceClient
from baselines_common import case_row, summarize
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip(): sys.exit('commit primeiro')
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
D = Path(os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
players = json.loads(Path('results/prep/shapleyiq/players.json').read_text())['shapleyiq']
cases = pd.read_csv('results/prep/shapleyiq/cases.csv'); cases = cases[cases.evaluation.astype(bool)]
sc = pd.read_csv('results/prep/shapleyiq_raw/scenarios.csv').set_index('scenario')
tr = pd.read_csv('results/prep/shapleyiq_raw/traces.csv.gz', dtype={'scenario': str})
lsc = LogServiceClient()
def root_of(t):
    roots, sd = lsc.build_span_tree(t)
    if not roots: return None, None
    r = sd[roots[0]]; return f"{r['ServiceName']}:{r['OperationName']}", int(r['Duration'])
pool = {}
for tid in tr[tr.scenario.isna()].trace_id:
    f = D / 'traces' / f'{tid}.json'
    if f.exists(): pool[tid] = json.load(open(f))
pool_root = {k: root_of(t) for k, t in pool.items()}
pool_svc_max = {k: {} for k in pool}
for k, t in pool.items():
    for s in t: pool_svc_max[k][s['serviceName']] = max(pool_svc_max[k].get(s['serviceName'], 0), s['elapsed'])
rng = np.random.default_rng(1); V = ['oracle_1to1', 'oracle_all']; rows = {v: [] for v in V}; theirs = {v: [] for v in V}; det = []
for c in cases.itertuples():
    row = sc.loc[c.case_id]; f = D / row.file if (D / row.file).exists() else D / '20220415' / row.file
    ab = [json.loads(x['trace']) for x in json.load(open(f))]
    roots = [str(x) for x in str(c.root).split('|')]; delay_us = min(float(x) for x in str(row.delay_ms).split('|')) * 1000
    R = next((root_of(t)[0] for t in ab if root_of(t)[0]), None)
    normal = [k for k in pool if all(k2 in pool_svc_max[k] and pool_svc_max[k][k2] < delay_us for k2 in roots)]
    r = dict(case_id=c.case_id, root=c.root, n_abnormal=len(ab), normal_available=len(normal), root_id=R)
    for v in V:
        pick = normal if v == 'oracle_all' else list(rng.choice(normal, size=min(len(ab), len(normal)), replace=False)) if normal else []
        td = {f'a{i}': t for i, t in enumerate(ab)}; td.update({f'n_{k}': pool[k] for k in pick})
        durs = [d for t in td.values() for (rr, d) in [root_of(t)] if rr == R]
        res = {}
        if R and len(durs) >= 2 and pick:
            mr = MicroRank(R, None, n_sigma=1); mr.get_data(td, {R: {'MaxDuration': [np.mean(durs), np.std(durs), len(durs)]}}); res = mr.run() or {}
        st = 'ok' if res else ('no_normal' if not pick else 'one_class_empty')
        loc = operation_to_service(res) if res else []
        theirs[v].append([float(set(roots).issubset(set(loc[:k]))) for k in (1, 2, 3)])
        sc_ = np.array([0.0] * len(players))
        if res:
            for i, p in enumerate(players):
                if p in loc: sc_[i] = len(loc) - loc.index(p)
        rows[v].append(case_row(sc_ if res else None, c.root, players, ok=bool(res)))
        r[f'{v}_status'] = st; r[f'{v}_n_normal'] = len(pick)
    det.append(r)
Dd = pd.DataFrame(det); Dd.to_csv(out / 'detail.csv', index=False); res = []
for v in V:
    s = summarize(rows[v]); T = np.array(theirs[v]).mean(0)
    res.append(dict(variant=v, **s, theirs_top1=T[0], theirs_top2=T[1], theirs_top3=T[2], ran=int((Dd[f'{v}_status'] == 'ok').sum())))
Rr = pd.DataFrame(res); Rr.to_csv(out / 'summary.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00, doc=__doc__), indent=2, ensure_ascii=False))
print(Rr[['variant', 'cases', 'ran', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'theirs_top1', 'theirs_top3']].round(3).to_string())
for v in V: print(Dd[f'{v}_status'].value_counts().to_dict())
