#!/usr/bin/env python3
"""Uma única leitura em blocos de art3_rca_all_datase.csv -> agregados por minuto UTC.

Saídas (pasta --output):
  target_minutes.csv : tau, minute, selection, service, calls, lat_max, lat_sum
                       selection = all    (todas as chamadas com latency > tau)
                                   admxgb (chamadas com anomaly ADMXGB == 1 e latency > tau)
                                   admxgb_trace (todas as chamadas de traces com alguma chamada ADMXGB == 1)
                       para cada tau em --taus
  minutes.csv        : minute, rows, anomalous_rows (ADMXGB), detected (anomalous_rows>0)
  trace_consistency.json : nº de traces com flag anomaly misto (por trace)
  audit.json

Não usa anomaly_injected nem injected_microservice: os rótulos vêm de ret_info.csv
e só entram na avaliação (evaluate_algorithm1.py).
Agregados exatos (contagem, soma, máximo): reagregáveis para qualquer janela de m minutos.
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
    # 1.ª passagem: traces com pelo menos uma chamada ADMXGB-anómala (para a seleção por trace inteiro)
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
        print(f"{audit['rows']:,} linhas", flush=True)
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
                 note='latency > tau estrito; tau=0 significa sem limiar (latency >= 0); negativas sempre excluídas')
    (out / 'audit.json').write_text(json.dumps(audit, indent=2))
    print(json.dumps(audit, indent=2))

if __name__ == '__main__':
    main()
