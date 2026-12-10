#!/usr/bin/env python3
"""ShapleyIQ -> pipeline format. tick = Unix second.

  observed ticks: every second between the first and the last span of each non-empty scenario,
                  plus the seconds with spans of traces without a scenario
  detected (per tick): some trace predicted anomalous by ADMXGB starts in that second
  target_ticks: parent->child calls between different services and entry requests (span without a parent);
                latency = duration of the child span (ms), per second of the child span start;
                selections 'all' and 'admxgb_trace' (calls of traces predicted anomalous)
  cases: one case per non-empty scenario; cause = injected service(s); [start, end] of the scenario;
         split column (calibration/evaluation) from the ADMXGB split
"""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument('--raw', required=True); p.add_argument('--detector', required=True); p.add_argument('--output', required=True)
p.add_argument('--taus', type=float, nargs='+', default=[0, 20, 50, 100, 200])
p.add_argument('--no-entry-calls', action='store_true',
               help='exclude spans without a parent in the trace (entry requests). By default they enter as <entry> -> service')
a = p.parse_args(); raw = Path(a.raw); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
sc = pd.read_csv(raw / 'scenarios.csv'); sc = sc[sc.n_traces > 0]
pred = pd.read_csv(Path(a.detector) / 'trace_predictions.csv.gz', dtype={'scenario': str}).fillna({'scenario': ''})
tr = pd.read_csv(raw / 'traces.csv.gz', dtype={'scenario': str}).fillna({'scenario': ''})
# calls = spans whose parent belongs to another service (parent -> child) and, by default, spans without a parent
# in the trace (entry request, '<entry>' -> service). Latency = duration of the target span (ms).
sp = pd.read_csv(raw / 'spans.csv.gz', dtype={'parent_id': str, 'span_id': str})
par = sp[['trace_id', 'span_id', 'service']].rename(columns={'span_id': 'parent_id', 'service': 'source'})
calls = sp.merge(par, on=['trace_id', 'parent_id'], how='left')
calls['source'] = calls.source.fillna('<entry>')
calls = calls[calls.source != calls.service]
if a.no_entry_calls: calls = calls[calls.source != '<entry>']
calls = calls.rename(columns={'service': 'target'}); calls['latency_ms'] = calls.duration_us / 1000.0
calls['tick'] = calls.start_us // 1_000_000
flag = set(pred.trace_id[pred.pred == 1])
parts = []
for tau in a.taus:
    v = calls[(calls.latency_ms > tau) if tau > 0 else (calls.latency_ms >= 0)]
    for sel, q in [('all', v), ('admxgb_trace', v[v.trace_id.isin(flag)])]:
        g = q.groupby(['tick', 'target']).latency_ms.agg(calls='size', lat_max='max', lat_sum='sum').reset_index()
        g['selection'] = sel; g['tau'] = tau; parts.append(g)
tt = pd.concat(parts).rename(columns={'target': 'service'}); tt.insert(0, 'series', 'shapleyiq')
tt.to_csv(out / 'target_ticks.csv', index=False)
obs = set()
for r in sc.itertuples(index=False):
    obs.update(range(int(r.start_us // 1_000_000), int(r.end_us // 1_000_000) + 1))
nos = tr[tr.scenario == '']
obs.update((nos.start_us // 1_000_000).astype(int).tolist())
tr = tr.merge(pred[['trace_id', 'pred']], on='trace_id'); tr['tick'] = tr.start_us // 1_000_000
det = tr.groupby('tick').pred.max()
ticks = pd.DataFrame({'tick': sorted(obs)}); ticks['detected'] = ticks.tick.map(det).fillna(0).astype(bool)
ticks.insert(0, 'series', 'shapleyiq'); ticks.to_csv(out / 'ticks.csv', index=False)
split = pd.read_csv(Path(a.detector) / 'scenario_split.csv')
cases = pd.DataFrame(dict(case_id=sc.scenario, series='shapleyiq', root=sc.roots,
                          start_tick=(sc.start_us // 1_000_000).astype(int), end_tick=(sc.end_us // 1_000_000).astype(int) + 1,
                          multi_root=sc.roots.str.contains(r'\|')))
cases = cases.merge(split, left_on='case_id', right_on='scenario', how='left').drop(columns='scenario')
cases['evaluation'] = cases.split.eq('evaluation'); cases['calibration'] = cases.split.eq('calibration')
cases.to_csv(out / 'cases.csv', index=False)
players = sorted(tt[(tt.selection == 'all') & (tt.tau == 0)].service.unique())
(out / 'players.json').write_text(json.dumps({'shapleyiq': players}, indent=1))
print(len(cases), 'cases', cases.split.value_counts().to_dict(), len(players), 'candidates;', len(ticks), 'observed seconds;',
      int(ticks.detected.sum()), 'detected')
