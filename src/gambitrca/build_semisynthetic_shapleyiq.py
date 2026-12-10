#!/usr/bin/env python3
"""Stage H: SEMI-SYNTHETIC timeline for ShapleyIQ (one series per non-empty scenario).
For each scenario: a normal block of B seconds immediately before the scenario start, built from traces without a scenario
(the 3,584 in traces/), sampled without replacement within the scenario, at the scenario's own traces/s rate,
with a uniform start inside the block and the internal timings of each trace preserved (rigid shift);
then the scenario with its original timings. Calls built as in adapt_shapleyiq.py (parent->child between different
services and <entry>->service). Selection 'all' only (no ADMXGB); detected = False on every tick.
None of this is traffic observed together: the normal block is real, but its juxtaposition with the scenario is constructed."""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd
p = argparse.ArgumentParser(); p.add_argument('--raw', required=True); p.add_argument('--cases', required=True)
p.add_argument('--output', required=True); p.add_argument('--block', type=int, required=True); p.add_argument('--seed', type=int, required=True)
p.add_argument('--taus', type=float, nargs='+', default=[50])
a = p.parse_args(); raw = Path(a.raw); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(a.seed)
sp = pd.read_csv(raw / 'spans.csv.gz', dtype={'parent_id': str, 'span_id': str})
par = sp[['trace_id', 'span_id', 'service']].rename(columns={'span_id': 'parent_id', 'service': 'source'})
calls = sp.merge(par, on=['trace_id', 'parent_id'], how='left'); calls['source'] = calls.source.fillna('<entry>')
calls = calls[calls.source != calls.service].rename(columns={'service': 'target'})
calls['latency_ms'] = calls.duration_us / 1000.0
# own (exclusive) latency of the span: duration minus the sum of the child spans' durations (real parent-child relation)
chs = sp.groupby(['trace_id', 'parent_id']).duration_us.sum().rename('child_us').reset_index().rename(columns={'parent_id': 'span_id'})
calls = calls.merge(chs, on=['trace_id', 'span_id'], how='left')
calls['latency_excl_ms'] = (calls.duration_us - calls.child_us.fillna(0)).clip(lower=0) / 1000.0
tr = pd.read_csv(raw / 'traces.csv.gz', dtype={'scenario': str}).fillna({'scenario': ''})
calls = calls.merge(tr[['trace_id', 'start_us', 'scenario']].rename(columns={'start_us': 'trace_start'}), on='trace_id')
calls['rel_us'] = calls.start_us - calls.trace_start
pool = tr[tr.scenario == ''].trace_id.to_numpy()
tdur = calls.groupby('trace_id').rel_us.max()
cases = pd.read_csv(a.cases, dtype={'case_id': str})
sc = pd.read_csv(raw / 'scenarios.csv'); sc = sc[sc.n_traces > 0].set_index('scenario')
ncalls = calls[calls.scenario == ''].set_index('trace_id'); scalls = calls[calls.scenario != '']
tt_parts, tk_parts, case_rows, meta = [], [], [], []
for c in cases.itertuples(index=False):
    s = sc.loc[c.case_id]; s0 = int(c.start_tick); end = int(c.end_tick)
    rate = s.n_traces / max((s.end_us - s.start_us) / 1e6, 1.0)
    k = min(int(round(rate * a.block)), len(pool)); pick = rng.choice(pool, size=k, replace=False)
    # uniform start inside the block, so that the trace ends before the scenario
    span = np.maximum(a.block * 1_000_000 - tdur.reindex(pick).fillna(0).to_numpy(), 1)
    st = (s0 - a.block) * 1_000_000 + (rng.random(k) * span).astype(np.int64)
    nb = ncalls.loc[pick].reset_index(); nb['new_us'] = nb.trace_id.map(dict(zip(pick, st))) + nb.rel_us
    sb = scalls[scalls.scenario == c.case_id].copy(); sb['new_us'] = sb.start_us
    q = pd.concat([nb[['target', 'latency_ms', 'latency_excl_ms', 'new_us']], sb[['target', 'latency_ms', 'latency_excl_ms', 'new_us']]])
    q['tick'] = q.new_us // 1_000_000; q = q[q.tick < end]
    for tau in a.taus:
        for sel, col in [('all', 'latency_ms'), ('all_excl', 'latency_excl_ms')]:
            v = q[q[col] > tau] if tau > 0 else q
            g = v.groupby(['tick', 'target'])[col].agg(calls='size', lat_max='max', lat_sum='sum').reset_index()
            g['selection'] = sel; g['tau'] = tau; g['series'] = c.case_id; tt_parts.append(g)
    tk_parts.append(pd.DataFrame({'series': c.case_id, 'tick': np.arange(s0 - a.block, end), 'detected': False}))
    case_rows.append(dict(case_id=c.case_id, series=c.case_id, root=c.root, start_tick=s0, end_tick=end, split=c.split))
    meta.append(dict(case_id=c.case_id, normal_traces=k, rate_per_s=rate))
tt = pd.concat(tt_parts).rename(columns={'target': 'service'})
tt[['series', 'tau', 'tick', 'selection', 'service', 'calls', 'lat_max', 'lat_sum']].to_csv(out / 'target_ticks.csv', index=False)
pd.concat(tk_parts).to_csv(out / 'ticks.csv', index=False)
cs = pd.DataFrame(case_rows); cs.to_csv(out / 'cases.csv', index=False)
cs[['case_id', 'root', 'split']].to_csv(out / 'split.csv', index=False)
pl = json.loads((Path(a.cases).parent / 'players.json').read_text())['shapleyiq']
(out / 'players.json').write_text(json.dumps({sid: pl for sid in cs.series}))
pd.DataFrame(meta).to_csv(out / 'normal_block.csv', index=False)
print(len(cs), 'series;', int(pd.DataFrame(meta).normal_traces.sum()), 'normal traces sampled')
