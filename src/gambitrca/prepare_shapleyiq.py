#!/usr/bin/env python3
"""Leitura do dataset ShapleyIQ (TrainTicket, spans Jaeger) -> tabelas planas.

Fonte: data/data/*.json e data/data/20220415/*.json (um ficheiro por cenário de injeção:
<serviço><atraso_ms>[_<serviço2><atraso>]_users<U>_spawn_rate<R>.json) e data/data/traces/*.json.
Os traces são deduplicados por traceID. Um trace pertence a um cenário se aparece no ficheiro
desse cenário; traces só em traces/ ficam com scenario vazio.

Saídas (--output):
  scenarios.csv : scenario, file, roots ('|'), delay_ms, users, spawn_rate, n_traces, start_us, end_us
  spans.csv.gz  : trace_id, span_id, parent_id, service, start_us, duration_us, error
  calls.csv.gz  : trace_id, ts_us, source, target, latency_ms, error   (pai -> filho, serviços diferentes,
                  latência = duração do span filho; como no script de 2025)
  traces.csv.gz : trace_id, scenario, start_us, n_spans
Nenhum rótulo é usado aqui para filtrar ou pontuar.
"""
import argparse, glob, json, os, re
from pathlib import Path
import pandas as pd

NAME = re.compile(r'^(?P<inj>.+?)_users(?P<u>\d+)_spawn_rate(?P<r>\d+)\.json$')
PART = re.compile(r'(ts-[a-z0-9-]+?)(\d+)(?=_ts-|$)')
FIX = {'ts-order-servic': 'ts-order-service'}   # nome truncado em alguns ficheiros do dataset

def parse_name(base):
    m = NAME.match(base)
    if not m: return None
    parts = PART.findall(m.group('inj'))
    roots = [FIX.get(s, s) for s, _ in parts]; delays = [int(d) for _, d in parts]
    return dict(roots='|'.join(roots), delay_ms='|'.join(map(str, delays)), users=int(m.group('u')), spawn_rate=int(m.group('r')))

def spans_of(trace_obj):
    sp = json.loads(trace_obj) if isinstance(trace_obj, str) else trace_obj
    for s in sp:
        err = any(str(t.get('key', '')).lower() == 'error' and str(t.get('value')).lower() in {'true', '1', 'yes'}
                  for t in s.get('tags', []))
        yield dict(trace_id=s.get('traceID') or s.get('TraceID'), span_id=str(s.get('spanID') or s.get('spanId') or ''),
                   parent_id=str(s.get('parentSpanId') or ''), service=s.get('serviceName') or '',
                   start_us=int(s['startTime']), duration_us=int(s.get('duration') or 0), error=int(err))

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', default=os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
    p.add_argument('--output', required=True)
    a = p.parse_args(); D = Path(a.data); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    spans, scen, member = [], [], {}
    files = sorted(glob.glob(str(D / '*.json'))) + sorted(glob.glob(str(D / '20220415' / '*.json')))
    for f in files:
        meta = parse_name(os.path.basename(f))
        if meta is None: print('nome não reconhecido:', f); continue
        sid = os.path.relpath(f, D)[:-5]; data = json.load(open(f)); n = 0; t0 = t1 = None
        for it in data:
            tid = it['traceID']
            if tid in member: continue
            member[tid] = sid; n += 1
            for s in spans_of(it['trace']):
                s['trace_id'] = tid; spans.append(s)
                t0 = s['start_us'] if t0 is None else min(t0, s['start_us']); t1 = s['start_us'] if t1 is None else max(t1, s['start_us'])
        scen.append(dict(scenario=sid, file=os.path.relpath(f, D), **meta, n_traces=n, start_us=t0, end_us=t1))
    extra = 0
    for f in sorted(glob.glob(str(D / 'traces' / '*.json'))):
        tid = os.path.basename(f)[:-5]
        if tid in member: continue
        member[tid] = ''; extra += 1
        for s in spans_of(json.load(open(f))):
            s['trace_id'] = tid; spans.append(s)
    S = pd.DataFrame(spans).drop_duplicates(['trace_id', 'span_id'])
    S.to_csv(out / 'spans.csv.gz', index=False)
    pd.DataFrame(scen).to_csv(out / 'scenarios.csv', index=False)
    T = S.groupby('trace_id').agg(start_us=('start_us', 'min'), n_spans=('span_id', 'size')).reset_index()
    T['scenario'] = T.trace_id.map(member).fillna('')
    T.to_csv(out / 'traces.csv.gz', index=False)
    par = S[['trace_id', 'span_id', 'service']].rename(columns={'span_id': 'parent_id', 'service': 'source'})
    C = S.merge(par, on=['trace_id', 'parent_id'], how='inner')
    C = C[(C.source != '') & (C.service != '') & (C.source != C.service)]
    C = C.rename(columns={'service': 'target', 'start_us': 'ts_us'})
    C['latency_ms'] = C.duration_us / 1000.0
    C[['trace_id', 'ts_us', 'source', 'target', 'latency_ms', 'error']].to_csv(out / 'calls.csv.gz', index=False)
    print(f'{len(scen)} cenários ({sum(s["n_traces"] > 0 for s in scen)} com traces); {len(T)} traces '
          f'({extra} só em traces/); {len(S)} spans; {len(C)} chamadas entre serviços')

if __name__ == '__main__':
    main()
