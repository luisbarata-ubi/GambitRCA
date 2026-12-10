#!/usr/bin/env python3
"""Pair-latency game instantiation of paper; NOT old trace-average preparation.
Game v(S)=sum self-call latency for i in S + sum non-self latency with both endpoints in S.
Shapley: self terms fully local; other edges split 1/2. Missing-source edges excluded.
Temporal equations match recovered evaluate_gambitrca.py: max normalization, raw MAD.
Without detectors, all observed windows update reference; never consult injection labels.
"""
import argparse,json
from collections import deque
from pathlib import Path
import pandas as pd
import numpy as np

def unit(x):
    return x/x.max() if x.max()>0 else np.zeros_like(x)

def make_phi(edges,observed):
    players=sorted((set(edges.source)|set(edges.target))-{'<missing>'})
    times=pd.DatetimeIndex(sorted(observed.window.unique()))
    phi=pd.DataFrame(0.,index=times,columns=players);worth=pd.Series(0.,index=times)
    excluded=0.
    for r in edges.itertuples(index=False):
        if r.source=='<missing>' or r.target=='<missing>':excluded+=r.latency_sum;continue
        worth[r.window]+=r.latency_sum
        if r.source==r.target:phi.loc[r.window,r.source]+=r.latency_sum
        else:
            phi.loc[r.window,r.source]+=r.latency_sum/2
            phi.loc[r.window,r.target]+=r.latency_sum/2
    return phi,worth,excluded

def temporal(phi,detector,H=20,minimum=10,K=5,theta=3.,alpha=.5,floor=1e-6,step_minutes=1):
    hist=[deque(maxlen=H) for _ in phi.columns];levels=[deque(maxlen=K) for _ in phi.columns]
    prev=None;prev_t=None;details=[];scores=[]
    for t,row in phi.iterrows():
        if prev_t is not None and t-prev_t!=pd.Timedelta(minutes=step_minutes):
            hist=[deque(maxlen=H) for _ in phi.columns];levels=[deque(maxlen=K) for _ in phi.columns];prev=None
        x=row.to_numpy();delta=x-prev if prev is not None else np.full(len(x),np.nan)
        ready=prev is not None and all(len(h)>=minimum for h in hist)
        b=np.array([np.median(h) if h else np.nan for h in hist]);mad=np.array([np.median(abs(np.asarray(h)-b[i])) if h else np.nan for i,h in enumerate(hist)])
        L=np.maximum((x-b)/np.maximum(mad,floor),0);C=np.maximum(delta,0)
        for i,q in enumerate(levels):q.append(bool(np.isfinite(L[i]) and L[i]>theta))
        P=np.array([np.mean(q) for q in levels])
        vals={'GambitRCA-Delta':delta,'Change-positive':C,
              'Level-only':unit(L) if ready else np.full(len(x),np.nan),
              'GambitRCA-P':alpha*unit(C)+(1-alpha)*unit(L) if ready else np.full(len(x),np.nan)}
        for i,c in enumerate(phi.columns):
            details.append(dict(window=t,service=c,phi=x[i],delta=delta[i],baseline=b[i],mad=mad[i],level=L[i],persistence=P[i],ready=ready))
            for m,v in vals.items():scores.append(dict(window=t,service=c,method=m,score=v[i],eligible=(prev is not None if m in ['GambitRCA-Delta','Change-positive'] else ready)))
        if not detector[t]:
            for h,z in zip(hist,x):h.append(z)
        prev=x;prev_t=t
    return pd.DataFrame(scores),pd.DataFrame(details)

def metrics(v,root):
    z=v[root];tol=1e-10*max(1.,abs(z));above=int((v>z+tol).sum());ties=int((abs(v-z)<=tol).sum())
    return {**{f'A@{k}':max(0,min(ties,k-above))/ties for k in [1,2,3]},'AvgR':above+(ties+1)/2}

def evaluate(scores,w):
    rows=[];groups={(t,m):g for (t,m),g in scores.groupby(['window','method'])}
    for r in w.itertuples(index=False):
        for m in scores.method.unique():
            g=groups.get((r.window,m));ok=g is not None and g.eligible.all()
            v=g.set_index('service').score if g is not None else pd.Series(dtype=float)
            ok=ok and r.ground_truth in v and np.isfinite(v).all()
            rows.append(dict(window=r.window,fault_id=r.fault_id,phase=r.phase,method=m,evaluated=ok,
                             **(metrics(v,r.ground_truth) if ok else {})))
    d=pd.DataFrame(rows);common=d.groupby('window').evaluated.all();summary=[]
    for scope in ['available','common']:
        for phase in ['all','onset','persistent']:
            for m,g in d.groupby('method'):
                if phase!='all':g=g[g.phase==phase]
                sel=g.evaluated & (g.window.map(common) if scope=='common' else True)
                h=g[sel];summary.append(dict(scope=scope,phase=phase,method=m,total=len(g),evaluated=len(h),coverage=len(h)/len(g),
                       **{k:h[k].mean() for k in ['A@1','A@2','A@3','AvgR']}))
    return d,pd.DataFrame(summary)

def main():
    p=argparse.ArgumentParser();p.add_argument('--edges',required=True);p.add_argument('--observed',required=True)
    p.add_argument('--injections',required=True);p.add_argument('--output',required=True)
    p.add_argument('--detector',help='CSV window,detected: complete observed-window coverage required')
    p.add_argument('--horizon',type=int,default=20);p.add_argument('--min-normal',type=int,default=10)
    p.add_argument('--persistence',type=int,default=5);p.add_argument('--threshold',type=float,default=3.)
    p.add_argument('--alpha',type=float,default=.5);p.add_argument('--scale-floor',type=float,default=1e-6)
    a=p.parse_args()
    if not (1<=a.min_normal<=a.horizon and a.persistence>=1 and a.scale_floor>0 and 0<=a.alpha<=1):p.error('Invalid temporal settings')
    e=pd.read_csv(a.edges);o=pd.read_csv(a.observed);w=pd.read_csv(a.injections,dtype={'fault_id':str})
    for d in [e,o,w]:d.window=pd.to_datetime(d.window,utc=True)
    if o.window.duplicated().any() or e.duplicated(['window','source','target']).any():raise ValueError('Duplicate keys')
    if not e.window.isin(o.window).all():raise ValueError('Edge windows absent from observed inventory')
    if not (w.overlap_seconds==60).all():raise ValueError('Partial injection minutes not supported')
    phi,worth,excluded=make_phi(e,o);det=pd.Series(False,index=phi.index)
    if a.detector:
        q=pd.read_csv(a.detector);q.window=pd.to_datetime(q.window,utc=True)
        if q.window.duplicated().any():raise ValueError('Duplicate detector windows')
        flags=q.detected.astype(str).str.lower().map({'true':True,'false':False,'1':True,'0':False})
        det=pd.Series(flags.to_numpy(),index=q.window).reindex(phi.index)
        if det.isna().any():raise ValueError('Missing/invalid detector flags')
    scores,detail=temporal(phi,det,a.horizon,a.min_normal,a.persistence,a.threshold,a.alpha,a.scale_floor)
    rows,summary=evaluate(scores,w)
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    scores.to_csv(out/'scores.csv',index=False);detail.to_csv(out/'attributions.csv',index=False)
    rows.to_csv(out/'window_metrics.csv',index=False);summary.to_csv(out/'comparison.csv',index=False)
    pd.DataFrame({'window':phi.index,'game_value':worth,'shapley_sum':phi.sum(axis=1),'efficiency_error':abs(phi.sum(axis=1)-worth)}).to_csv(out/'game_audit.csv',index=False)
    config=vars(a)|{'game':'self-call singleton terms + pair unanimity terms from directed call sums',
      'not_equivalent_to':'old trace-average target-only preparation',
      'players':list(phi.columns),'latency_filter':'input must be sums of raw latency > 50; assumed ms',
      'missing_source_latency_excluded':excluded,'baseline_update':'past detector-negative windows' if a.detector else 'all past observed windows; detector absent; anomalies can contaminate baseline',
      'label_use':'injection labels used only for evaluation','normalization':'each C,L divided by maximum across 13 players; raw MAD with floor',
      'gaps':'reset histories and previous attribution; no zero imputation across gaps',
      'evaluation':'oracle injection minutes, exploratory; not ADMXGB pipeline accuracy'}
    (out/'run_config.json').write_text(json.dumps(config,indent=2))
    print(summary[summary.scope=='common'].to_string(index=False))

if __name__=='__main__':main()
