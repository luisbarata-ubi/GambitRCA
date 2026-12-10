#!/usr/bin/env python3
"""A single chunked read of art3_rca_all_datase.csv -> aggregates per UTC minute.

Outputs (folder --output):
  target_minutes.csv : tau, minute, selection, service, calls, lat_max, lat_sum
                       selection = all    (every call with latency > tau)
                                   admxgb (calls with ADMXGB anomaly == 1 and latency > tau)
                                   admxgb_trace (every call of traces with some ADMXGB == 1 call)
                       for each tau in --taus
  minutes.csv        : minute, rows, anomalous_rows (ADMXGB), detected (anomalous_rows>0)
  trace_consistency.json : number of traces with a mixed anomaly flag (per trace)
  audit.json

Does not use anomaly_injected or injected_microservice: labels come from ret_info.csv
and are used only in the evaluation (evaluate_algorithm1.py).
Exact aggregates (count, sum, maximum): can be re-aggregated for any window of m minutes.
"""
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default=str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'))
    p.add_argument('--output', required=True)
    p.add_argument('--taus', type=float, nargs='+', default=[0, 20, 50, 100, 200])
    p.add_argument('--chunksize', type=int, default=5_000_000)
    a = p.parse_args()
    t0 = time.perf_counter(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    cols = ['trace_id', 'timestamp', 'latency', 'source', 'target', 'anomaly']
    parts, minutes, traces = [], [], []
    # 1st pass: traces with at least one ADMXGB-anomalous call (for the whole-trace selection)
    anom = set()
    for d in pd.read_csv(a.input, usecols=['trace_id', 'anomaly'], chunksize=a.chunksize, dtype={'trace_id': str}):
        anom.update(d.trace_id[pd.to_numeric(d.anomaly, errors='coerce') == 1].unique())
    audit = dict(rows=0, negative_latency=0, invalid=0, missing_target=0)
    for d in pd.read_csv(a.input, usecols=cols, chunksize=a.chunksize,
                         dtype={'trace_id': str, 'source': str, 'target': str}):
        audit['rows'] += len(d)
        d['minute'] = (pd.to_numeric(d.timestamp, errors='coerce') // 60000).astype('Int64')
        lat = pd.to_numeric(d.latency, errors='coerce'); an = pd.to_numeric(d.anomaly, errors='coerce')
        bad = d.minute.isna() | lat.isna() | an.isna()
        audit['invalid'] += int(bad.sum()); audit['negative_latency'] += int((lat < 0).sum())
        audit['missing_target'] += int(d.target.isna().sum())
        d = d[~bad].assign(latency=lat[~bad], anomaly=an[~bad].astype(int))
        minutes.append(d.groupby('minute').agg(rows=('anomaly', 'size'), anomalous_rows=('anomaly', 'sum')))
        traces.append(d.groupby('trace_id').anomaly.agg(['min', 'max']))
        for tau in a.taus:
            v = d[((d.latency > tau) if tau > 0 else (d.latency >= 0)) & d.target.notna()]
            for sel, q in [('all', v), ('admxgb', v[v.anomaly == 1]), ('admxgb_trace', v[v.trace_id.isin(anom)])]:
                g = q.groupby(['minute', 'target']).latency.agg(calls='size', lat_max='max', lat_sum='sum').reset_index()
                g['selection'] = sel; g['tau'] = tau; parts.append(g)
        print(f"{audit['rows']:,} rows", flush=True)
    m = pd.concat(minutes).groupby(level=0).sum()
    m['detected'] = m.anomalous_rows > 0
    m.reset_index().to_csv(out / 'minutes.csv', index=False)
    t = pd.concat(traces).groupby(level=0).agg({'min': 'min', 'max': 'max'})
    mixed = int((t['min'] != t['max']).sum())
    (out / 'trace_consistency.json').write_text(json.dumps(
        dict(traces=len(t), anomalous_traces=int(t['max'].sum()), mixed_flag_traces=mixed), indent=2))
    tm = (pd.concat(parts).groupby(['tau', 'minute', 'selection', 'target'])
          .agg(calls=('calls', 'sum'), lat_max=('lat_max', 'max'), lat_sum=('lat_sum', 'sum')).reset_index()
          .rename(columns={'target': 'service'}))
    tm.to_csv(out / 'target_minutes.csv', index=False)
    audit.update(taus=a.taus, input=a.input, observed_minutes=len(m), detected_minutes=int(m.detected.sum()),
                 elapsed_seconds=time.perf_counter() - t0,
                 note='strict latency > tau; tau=0 means no threshold (latency >= 0); negative latencies always excluded')
    (out / 'audit.json').write_text(json.dumps(audit, indent=2))
    print(json.dumps(audit, indent=2))

if __name__ == '__main__':
    main()
