#!/usr/bin/env python3
"""Export additive-game attributions using the original trace latency formula.
No interaction game is implemented. See TRACERCA.md for methodological changes.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from evaluate_gambitrca import truth


def validate_input(df, diagnostic_dir=None):
    required = {'trace_id','timestamp','latency','source','target','anomaly','anomaly_injected','injected_microservice'}
    if required-set(df):
        raise ValueError(f'Missing columns: {sorted(required-set(df))}')
    raw = df.copy()
    df = df.copy()
    issues = {}
    numeric = pd.to_numeric(df.timestamp, errors='coerce')
    df['timestamp'] = pd.to_datetime(numeric, unit='ms', utc=True, errors='coerce')
    issues['timestamp_invalid_or_missing'] = df.timestamp.isna()
    df['latency'] = pd.to_numeric(df.latency, errors='coerce')
    issues['latency_missing_or_nonfinite'] = ~np.isfinite(df.latency)
    issues['latency_negative'] = df.latency.lt(0)
    for col in ['trace_id','source','target','injected_microservice']:
        df[col] = df[col].astype('string').str.strip()
        if col in ['trace_id','target']:
            issues[col+'_missing'] = df[col].isna() | df[col].eq('').fillna(False)
    accepted = {'0':False,'0.0':False,'false':False,'normal':False,'no':False,
                '1':True,'1.0':True,'true':True,'anomaly':True,'anomalous':True,'yes':True}
    for col in ['anomaly','anomaly_injected']:
        values = df[col].astype('string').str.strip().str.lower().map(accepted)
        issues[col+'_invalid_or_missing'] = values.isna()
        df[col] = values
    issues['injected_root_missing'] = df.anomaly_injected.eq(True) & (df.injected_microservice.isna() | df.injected_microservice.eq('').fillna(False))
    flags = pd.DataFrame(issues).fillna(False).astype(bool)
    bad = flags.any(axis=1)
    counts = {name:int(mask.sum()) for name,mask in flags.items() if mask.any()}
    summary = {'rows':len(df),'invalid_rows':int(bad.sum()),'issues':counts,
               'allowed_source_missing':int((df.source.isna() | df.source.eq('').fillna(False)).sum())}
    if diagnostic_dir is not None:
        folder = Path(diagnostic_dir)
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'validation_summary.json').write_text(json.dumps(summary,indent=2))
        sample = raw.loc[bad].head(100).copy()
        sample.insert(0,'csv_record_number',np.flatnonzero(bad)[:100]+2)
        sample['validation_errors'] = pd.Series(
            [';'.join(row.index[row.to_numpy(dtype=bool)])
             for _, row in flags.loc[bad].head(100).iterrows()],
            index=sample.index, dtype='string')
        sample.to_csv(folder/'invalid_rows_sample.csv',index=False)
        for name,mask in flags.items():
            if mask.any():
                issue_sample=raw.loc[mask].head(100).copy()
                issue_sample.insert(0,'csv_record_number',np.flatnonzero(mask)[:100]+2)
                issue_sample.to_csv(folder/(name+'_sample.csv'),index=False)
    if bad.any():
        raise ValueError('Input validation failed: '+json.dumps(summary)+
                         (f'. See {diagnostic_dir}/invalid_rows_sample.csv' if diagnostic_dir else ''))
    if df.empty:
        raise ValueError('Input CSV has no data rows.')
    df['anomaly'] = df.anomaly.astype(bool)
    df['anomaly_injected'] = df.anomaly_injected.astype(bool)
    return df


def prepare(df, frequency, method, selection):
    required = {'trace_id','timestamp','latency','source','target','anomaly','anomaly_injected','injected_microservice'}
    if required-set(df):
        raise ValueError(f'Missing columns: {required-set(df)}')
    df = validate_input(df)
    df['window'] = df.timestamp.dt.floor(frequency)
    players = sorted(set(df.source.dropna().loc[lambda x:x.ne('')].astype(str)) | set(df.target.dropna().astype(str)))
    # Ground truth metadata only: consecutive occupied windows with the same root.
    metadata = {}
    last_time = None
    last_root = None
    incident_number = 0
    delta = pd.Timedelta(frequency)
    for time,g in df[df.anomaly_injected].groupby('window',sort=True):
        roots = sorted(g.injected_microservice.dropna().astype(str).unique().tolist())
        root = roots[0] if len(roots)==1 else json.dumps(roots)
        if last_time is None or time-last_time!=delta or root!=last_root:
            incident_number += 1
        metadata[time] = (f'inferred-{incident_number:04d}',root)
        last_time,last_root = time,root
    rows = []
    for time,g in df.groupby('window',sort=True):
        # Original avg_latency is the mean over all raw calls in the trace/window.
        trace = g.groupby('trace_id',sort=False).agg(avg_latency=('latency','mean'),detected=('anomaly','max'))
        selected = trace if selection=='all' else trace[trace.detected]
        phi = dict.fromkeys(players,0.)
        for service, edges in g.groupby('target',sort=False):
            values = selected.loc[selected.index.isin(edges.trace_id.unique()),'avg_latency']
            if len(values):
                if method=='sum': val=values.sum()
                elif method=='mean': val=values.mean()
                elif method=='max': val=values.max()
                elif method=='product': val=values.max()*len(values)
                else:
                    values=values[values>50.]
                    val=values.max()*len(values) if len(values) else 0.
                phi[str(service)] = float(val)
        incident,root=metadata.get(time,('',''))
        for service in players:
            rows.append(dict(series='TraceRCA',window=time,service=service,phi=phi[service],detected=int(trace.detected.any()),incident=incident,root_cause=root))
    out=pd.DataFrame(rows)
    times=sorted(out.window.unique())
    series_map={}
    gaps=[]
    segment=1
    for index,time in enumerate(times):
        if index and time-times[index-1]!=delta:
            previous=times[index-1]
            gaps.append(dict(previous_window=str(previous),next_window=str(time),
                             missing_windows=int((time-previous)/delta)-1))
            segment+=1
        series_map[time]=f'TraceRCA-segment-{segment:04d}'
    out['series']=out.window.map(series_map)
    out.attrs['temporal_gaps']=gaps
    print(f'Prepared {len(times)} observed windows in {segment} contiguous segments; {len(gaps)} gaps.')
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True)
    p.add_argument('--negative-latency',choices=['error','drop'],default='error',help='error: report invalid negative latencies; drop: explicitly exclude them and export an audit CSV')
    p.add_argument('--diagnose-only',action='store_true',help='Validate CSV and save diagnostics without computing attributions')
    p.add_argument('--diagnostics',default='tracerca_diagnostics')
    p.add_argument('--output',default='shapley_windows.csv')
    p.add_argument('--frequency',default='1min')
    p.add_argument('--latency-method',choices=['sum','mean','max','product','product_filtered'],default='sum')
    p.add_argument('--trace-selection',choices=['all','detected'],default='all')
    args=p.parse_args()
    print('WARNING: incident IDs inferred from consecutive windows. Verify against injection schedule; adjacent same-root incidents may merge.')
    df=pd.read_csv(args.input, dtype={c:'string' for c in ['trace_id','timestamp','latency','source','target','anomaly','anomaly_injected','injected_microservice']}, low_memory=False)
    if args.negative_latency=='drop':
        negative=pd.to_numeric(df.latency,errors='coerce').lt(0)
        folder=Path(args.diagnostics)
        folder.mkdir(parents=True,exist_ok=True)
        audit=df.loc[negative].copy()
        audit.insert(0,'csv_record_number',np.flatnonzero(negative)+2)
        audit.to_csv(folder/'excluded_negative_latency.csv',index=False)
        print(f'Explicitly excluded {int(negative.sum())} negative-latency rows; audit saved.')
        df=df.loc[~negative].copy()
    try:
        validate_input(df,args.diagnostics)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    if args.diagnose_only:
        print('Validation passed. See '+args.diagnostics+'/validation_summary.json')
        return
    out=prepare(df,args.frequency,args.latency_method,args.trace_selection)
    path=Path(args.output)
    path.parent.mkdir(parents=True,exist_ok=True)
    out.to_csv(path,index=False)
    gaps=out.attrs.get('temporal_gaps',[])
    pd.DataFrame(gaps,columns=['previous_window','next_window','missing_windows']).to_csv(str(path)+'.gaps.csv',index=False)
    Path(str(path)+'.json').write_text(json.dumps(vars(args)|{'game':'additive; phi equals latency contribution','incident_ids':'inferred; verify with schedule','gap_policy':'split series and reset temporal history; no imputation','segments':int(out.series.nunique()),'gaps':out.attrs.get('temporal_gaps',[])},indent=2))
    print(f'Saved {len(out)} service/window rows to {path}')

if __name__=='__main__':
    main()
