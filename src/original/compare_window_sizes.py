#!/usr/bin/env python3
"""Sequential, reproducible window-size experiments; no tuning on test labels."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import pandas as pd


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('window_comparison'))
    p.add_argument('--frequencies',nargs='+',default=['30s','1min','2min','5min'])
    p.add_argument('--latency-method',choices=['sum','mean','max','product','product_filtered'],default='sum')
    p.add_argument('--trace-selection',choices=['all','detected'],default='all')
    p.add_argument('--alpha',type=float,default=.5)
    p.add_argument('--horizon-mode',choices=['windows','duration'],default='windows')
    p.add_argument('--all-incident-windows',action='store_true')
    args=p.parse_args()
    if not 0<=args.alpha<=1: p.error('alpha must be within [0,1]')
    durations=[pd.Timedelta(f).total_seconds() for f in args.frequencies]
    if any(d<=0 for d in durations): p.error('frequencies must be positive fixed durations')
    args.output.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    summaries=[];failures=[]
    for frequency,seconds in zip(args.frequencies,durations):
        # Only this grid is allowed to avoid unsafe path names and duplicate aliases.
        tag=f'{seconds:g}s'
        folder=args.output/tag
        folder.mkdir(parents=True,exist_ok=True)
        prepared=folder/'shapley_windows.csv'
        if args.horizon_mode=='windows': h,m,k=20,10,5
        else: h,m,k=[max(1,math.ceil(s/seconds)) for s in (1200,600,300)]
        commands=[
            [sys.executable,str(here/'prepare_tracerca.py'),'--input',str(args.input),'--frequency',frequency,
             '--negative-latency','drop','--latency-method',args.latency_method,'--trace-selection',args.trace_selection,
             '--diagnostics',str(folder/'diagnostics'),'--output',str(prepared)],
            [sys.executable,str(here/'evaluate_gambitrca.py'),'--input',str(prepared),'--frequency',frequency,
             '--output',str(folder/'results'),'--alpha',str(args.alpha),'--horizon',str(h),'--min-normal',str(m),
             '--persistence',str(k)]]
        if args.all_incident_windows: commands[1].append('--all-incident-windows')
        print(f'\nWINDOW {frequency}: H={h}, min_normal={m}, K={k}',flush=True)
        try:
            for command in commands: subprocess.run(command,check=True)
        except subprocess.CalledProcessError as exc:
            failures.append({'frequency':frequency,'exit_code':exc.returncode})
            print(f'Failed {frequency}; continuing other configurations.',flush=True)
            continue
        result=pd.read_csv(folder/'results'/'comparison.csv')
        result.insert(0,'frequency',frequency)
        result['window_seconds']=seconds
        result['horizon_windows']=h;result['min_normal_windows']=m;result['persistence_windows']=k
        result['nominal_baseline_minutes']=h*seconds/60
        summaries.append(result)
    config=vars(args).copy();config['input']=str(args.input);config['output']=str(args.output);config['failures']=failures
    (args.output/'experiment_config.json').write_text(json.dumps(config,indent=2))
    if not summaries: raise SystemExit('No successful configurations. See execution errors.')
    combined=pd.concat(summaries,ignore_index=True)
    combined.to_csv(args.output/'comparison_all_windows.csv',index=False)
    print('\nCOMBINED RESULTS\n'+combined.to_string(index=False))
    print('\nSaved '+str(args.output/'comparison_all_windows.csv'))
    if failures: raise SystemExit('Partial results only: one or more configurations failed; see experiment_config.json.')

if __name__=='__main__': main()
