#!/usr/bin/env python3
"""Causal temporal evaluation on precomputed per-window Shapley attributions.
See README.md for the input contract and scientific limitations.
"""
import argparse
import hashlib
import json
from collections import deque
from pathlib import Path
import numpy as np
import pandas as pd


def unit(x):
    m = np.max(x)
    return x / m if m > 0 else np.zeros_like(x)


def truth(value):
    s = str(value).strip().lower()
    if s in {'1', 'true', 'yes', 'anomaly', 'anomalous'}:
        return True
    if s in {'0', 'false', 'no', 'normal'}:
        return False
    raise ValueError(f'Invalid detector flag: {value!r}')


def rank_expected(scores, services, target):
    """Expected rank / top-k success under uniform random resolution of ties."""
    if target not in services:
        return {'rank': len(services) + 1., **{f'A@{k}': 0. for k in (1, 2, 3)}}
    value = scores[services.index(target)]
    tied = np.isclose(scores, value, atol=1e-12, rtol=1e-10)
    above = int(np.sum((scores > value) & ~tied))
    count = int(tied.sum())
    return {'rank': above + (count + 1) / 2,
            **{f'A@{k}': float(np.clip((k - above) / count, 0, 1)) for k in (1, 2, 3)}}


def root_set(value):
    """Legacy single service or JSON array of unique service names."""
    value = str(value).strip()
    if not value:
        return []
    roots = json.loads(value) if value.startswith('[') else [value]
    if not isinstance(roots, list) or not roots or any(not isinstance(r,str) or not r.strip() for r in roots):
        raise ValueError('root_cause must be a service name or nonempty JSON array of service names')
    return sorted(set(roots))


def multi_metrics(scores, services, roots):
    # A@k is mean per-root top-k success (recall); identical to legacy for one root.
    per_root = [rank_expected(scores, services, root) for root in roots]
    result = {'rank': float(np.mean([m['rank'] for m in per_root]))}
    for k in (1,2,3):
        hits = sum(m[f'A@{k}'] for m in per_root)
        result[f'A@{k}'] = hits / len(roots)
        result[f'Precision@{k}'] = hits / min(k,len(services))
    return result


def validate(df):
    required = {'series', 'window', 'service', 'phi', 'detected', 'incident', 'root_cause'}
    if required - set(df):
        raise ValueError(f'Missing columns: {sorted(required-set(df))}. Use --inspect first.')
    if df[['series', 'window', 'service', 'phi', 'detected']].isna().any().any():
        raise ValueError('Missing attribution, identity, time or detector values.')
    for col in ['series', 'service', 'incident', 'root_cause']:
        df[col] = df[col].fillna('').astype(str)
    df['phi'] = pd.to_numeric(df.phi, errors='raise')
    if not np.isfinite(df.phi).all():
        raise ValueError('Non-finite Shapley values.')
    # Numeric windows mean integer consecutive indices; otherwise UTC timestamps.
    if pd.api.types.is_numeric_dtype(df.window):
        if not (df.window % 1 == 0).all():
            raise ValueError('Numeric windows must be integer indices.')
    else:
        df['window'] = pd.to_datetime(df.window, utc=True, errors='raise')
    df['detected'] = df.detected.map(truth)
    if df.duplicated(['series', 'window', 'service']).any():
        raise ValueError('Duplicate service/window rows. Aggregate traces before evaluation.')
    for _, g in df.groupby(['series', 'window']):
        for c in ['detected', 'incident', 'root_cause']:
            if g[c].nunique() != 1:
                raise ValueError(f'{c} must be constant within each window.')
        if bool(g.incident.iloc[0]) != bool(root_set(g.root_cause.iloc[0])):
            raise ValueError('Incident and root_cause must both be present or both empty.')
    return df


def evaluate(df, args):
    records, details = [], []
    for series, data in df.groupby('series', sort=True):
        services = sorted(data.service.unique().tolist())
        histories = [deque(maxlen=args.horizon) for _ in services]
        levels = [deque(maxlen=args.persistence) for _ in services]
        previous = previous_time = previous_incident = None
        age = 0
        for time, g in data.groupby('window', sort=True):
            if set(g.service) != set(services):
                raise ValueError(f'{series}/{time}: incomplete player set. Supply explicit zero only for genuine zero contributions; do not impute missing measurements.')
            if previous_time is not None:
                gap = time - previous_time
                expected = 1 if isinstance(time, (int, float, np.integer, np.floating)) else pd.Timedelta(args.frequency)
                if gap != expected:
                    raise ValueError(f'{series}: non-adjacent windows at {time}. Split independent runs into different series; supply all normal windows.')
            phi = g.set_index('service').loc[services, 'phi'].to_numpy(float)
            detected = bool(g.detected.iloc[0])
            incident, root = g.incident.iloc[0], g.root_cause.iloc[0]
            roots = root_set(root)
            age = age + 1 if incident and incident == previous_incident else (1 if incident else 0)
            phase = 'mixed' if len(roots)>1 else 'onset' if age == 1 else 'persistent' if age > 1 else 'normal'
            ready = previous is not None and all(len(h) >= args.min_normal for h in histories)
            delta = phi - previous if previous is not None else np.zeros_like(phi)
            c = np.maximum(delta, 0)
            needs_level = getattr(args,'method',None) in (None,'Level-only','GambitRCA-P')
            b = np.array([np.median(h) if h and needs_level else np.nan for h in histories])
            mad = np.array([np.median(np.abs(np.array(h)-b[i])) if h and needs_level else np.nan for i, h in enumerate(histories)])
            level = np.maximum((phi-b) / np.maximum(mad, args.scale_floor), 0)
            for i, q in enumerate(levels):
                q.append(bool(np.isfinite(level[i]) and level[i] > args.threshold))
            p = np.array([np.mean(q) for q in levels])
            scores = {'GambitRCA-Delta': delta, 'Change-positive': c,
                      'Level-only': unit(level) if ready else np.zeros_like(phi),
                      'GambitRCA-P': args.alpha*unit(c)+(1-args.alpha)*unit(level) if ready else np.zeros_like(phi)}
            if getattr(args,'method',None):
                scores = {args.method:scores[args.method]}
            # Evaluation labels never enter the ranking or reference updates.
            if incident:
                for method, score in scores.items():
                    eligible = ready and (detected or args.all_incident_windows)
                    metrics = multi_metrics(score, services, roots) if eligible else {m: np.nan for m in ['rank','A@1','A@2','A@3','Precision@1','Precision@2','Precision@3']}
                    records.append(dict(series=series, window=str(time), incident=incident,
                        phase=phase, age=age, root_cause=root, root_count=len(roots), method=method,
                        ready=ready, detected=detected, evaluated=eligible, **metrics))
            for i, service in enumerate(services) if not getattr(args,'no_details',False) else []:
                details.append(dict(series=series, window=str(time), service=service,
                    phi=phi[i], delta=delta[i], baseline=b[i], mad=mad[i], level=level[i],
                    persistence=p[i], score=scores.get('GambitRCA-P',np.zeros_like(phi))[i], ready=ready, detected=detected))
            if not detected:
                for h, value in zip(histories, phi):
                    h.append(value)
            previous, previous_time, previous_incident = phi, time, incident
    rows = pd.DataFrame(records)
    if rows.empty:
        raise ValueError('No ground-truth incidents found; cannot compute RCA accuracy.')
    summaries = []
    for method, group in rows.groupby('method'):
        for phase in ['all', 'onset', 'persistent', 'mixed']:
            subset = group if phase == 'all' else group[group.phase == phase]
            used = subset[subset.evaluated]
            summaries.append(dict(method=method, phase=phase, total_windows=len(subset),
                evaluated_windows=len(used), coverage=len(used)/len(subset) if len(subset) else np.nan,
                **{m: used[m].mean() for m in ['A@1', 'A@2', 'A@3','Precision@1','Precision@2','Precision@3']}, AvgR=used['rank'].mean()))
    return pd.DataFrame(summaries), rows, pd.DataFrame(details)


def demo(path):
    rng = np.random.default_rng(42)
    rows = []
    for t in range(65):
        incident = 'controlled-1' if 30 <= t < 50 else ''
        for i, service in enumerate(['svc_a', 'svc_b', 'svc_c', 'svc_d']):
            value = 10 + rng.normal(0, .2) + (20 if incident and i == 0 else 0)
            rows.append(dict(series='synthetic', window=t, service=service, phi=value,
                             detected=int(bool(incident)), incident=incident,
                             root_cause='svc_a' if incident else ''))
    pd.DataFrame(rows).to_csv(path, index=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path, default=Path('results_gambitrca'))
    parser.add_argument('--inspect', action='store_true', help='Print columns and five rows only')
    parser.add_argument('--demo', type=Path, help='Write a clearly synthetic example CSV and exit')
    parser.add_argument('--sep', default=',')
    parser.add_argument('--rename', type=Path, help='JSON mapping original column names to canonical names')
    parser.add_argument('--horizon', type=int, default=20)
    parser.add_argument('--min-normal', type=int, default=10)
    parser.add_argument('--persistence', type=int, default=5)
    parser.add_argument('--threshold', type=float, default=3.)
    parser.add_argument('--scale-floor', type=float, default=1e-6)
    parser.add_argument('--alpha', type=float, default=.5)
    parser.add_argument('--frequency', default='5min', help='Expected spacing for timestamp windows')
    parser.add_argument('--all-incident-windows', action='store_true', help='Evaluate known incident windows even if upstream detector misses them; attribution-only diagnostic')
    args = parser.parse_args()
    if args.demo:
        demo(args.demo)
        return
    if args.input is None:
        parser.error('--input or --demo is required')
    if not 0 <= args.alpha <= 1 or not 1 <= args.min_normal <= args.horizon or args.persistence < 1 or args.scale_floor <= 0:
        parser.error('Invalid temporal parameters')
    df = pd.read_csv(args.input, sep=args.sep, nrows=5 if args.inspect else None)
    if args.inspect:
        print('Columns:', df.columns.tolist())
        print(df.to_string(index=False))
        return
    if args.rename:
        df = df.rename(columns=json.loads(args.rename.read_text()))
    summary, windows, details = evaluate(validate(df), args)
    args.output.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output/'comparison.csv', index=False)
    windows.to_csv(args.output/'window_metrics.csv', index=False)
    details.to_csv(args.output/'temporal_scores.csv', index=False)
    used = windows[windows.evaluated]
    if not used.empty:
        macro = used.groupby(['method', 'series', 'incident'])[['A@1', 'A@2', 'A@3', 'rank']].mean().groupby('method').mean().rename(columns={'rank':'AvgR'})
        macro.to_csv(args.output/'incident_macro.csv')
    latex = ['\\begin{tabular}{' + 'l'*len(summary.columns) + '}', '\\hline']
    escape = lambda x: str(x).replace('_', r'\_').replace('%', r'\%').replace('&', r'\&')
    latex.append(' & '.join(map(escape, summary.columns)) + r' \\')
    for row in summary.itertuples(index=False, name=None):
        latex.append(' & '.join(escape(f'{x:.4f}' if isinstance(x, float) else x) for x in row) + r' \\')
    latex.extend([r'\hline', r'\end{tabular}'])
    (args.output/'comparison.tex').write_text('\n'.join(latex))
    config = {k:str(v) if isinstance(v, Path) else v for k,v in vars(args).items()}
    config['input_sha256'] = hashlib.sha256(args.input.read_bytes()).hexdigest()
    config['tie_policy'] = 'expected rank and expected A@k under uniform tie resolution'
    config['baseline_update'] = 'past detector-negative windows only, after scoring'
    (args.output/'config.json').write_text(json.dumps(config, indent=2))
    print(summary.to_string(index=False))
    print(f'Outputs: {args.output.resolve()}')


if __name__ == '__main__':
    main()
