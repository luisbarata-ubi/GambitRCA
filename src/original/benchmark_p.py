#!/usr/bin/env python3
"""Window sweep for the available GambitRCA-P implementation (Python 3.9+)."""
import argparse,json,subprocess,sys,time,resource,math
from pathlib import Path
import pandas as pd
from evaluate_gambitrca import validate,evaluate

PRESETS={'tracerca':['1min','2min','3min','5min','7min','9min','11min','13min','15min','30min','60min','600min','6000min','10000min'],
'shapleyiq':[f'{i}s' for i in range(1,11)]+['20s','1min','10min','100min','1000min','10000min','15000min']}
PARAMS=['horizon','min_normal','persistence','threshold','scale_floor','alpha']

def worker(a):
    df=validate(pd.read_csv(a.input));total=len(df[['series','window']].drop_duplicates())
    a.method='GambitRCA-P';a.no_details=True
    wall=time.perf_counter();cpu=time.process_time()
    if df.incident.ne('').any():
        summary,windows,_=evaluate(df,a);r=summary.loc[summary.phase=='all'].iloc[0].to_dict()
        windows.to_csv(a.output.with_suffix('.windows.csv'),index=False)
    else:r=dict(total_windows=0,evaluated_windows=0,coverage=0,**{k:None for k in ['A@1','A@2','A@3','AvgR']})
    elapsed=time.perf_counter()-wall;cpu=time.process_time()-cpu
    r.update(number_of_windows=total,status='ok' if r['evaluated_windows'] else 'not_evaluable',wall_seconds=elapsed,cpu_seconds=cpu,cpu_percent_one_core=100*cpu/elapsed,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1024**2 if sys.platform=='darwin' else 1024))
    a.output.write_text(json.dumps(r,indent=2))

def export(rows,runs,out):
    table=pd.DataFrame(rows);table.to_csv(out/'table_gambitrca_p.csv',index=False)
    resources=pd.DataFrame(runs);resources.to_csv(out/'resources_runs.csv',index=False)
    with pd.ExcelWriter(out/'results_gambitrca_p.xlsx',engine='openpyxl') as w:
        table.to_excel(w,sheet_name='GambitRCA-P',index=False);resources.to_excel(w,sheet_name='Resources',index=False)
        cfg=json.loads((out/'benchmark_config.json').read_text());pd.DataFrame([{'parameter':k,'value':str(v)} for k,v in cfg.items()]).to_excel(w,sheet_name='Config',index=False)
        for sheet in w.book.worksheets:
            sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
            for col in sheet.columns:sheet.column_dimensions[col[0].column_letter].width=min(45,max(14,max(len(str(c.value or '')) for c in col)+2))
    lines=[r'\begin{tabular}{lrrrrr}',r'\hline',r'Window size & Number of windows & A@1 & A@2 & A@3 & AvgR \\',r'\hline']
    for r in rows:
        vals=[r['frequency'],str(r.get('number_of_windows','--'))]+[f'{r[k]:.2f}' if pd.notna(r.get(k)) else '--' for k in ['A@1','A@2','A@3','AvgR']]
        lines.append(' & '.join(vals)+r' \\')
    lines.extend([r'\hline',r'\end{tabular}',r'% --: unavailable; see status, coverage and evaluated_windows in CSV.'])
    (out/'table_gambitrca_p.tex').write_text('\n'.join(lines))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',choices=PRESETS,default='tracerca');p.add_argument('--input',type=Path);p.add_argument('--prepared-template',help='Path containing {frequency}, e.g. /data/{frequency}/shapley.csv');p.add_argument('--output',type=Path,required=True);p.add_argument('--frequencies',nargs='+');p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--latency-method',choices=['sum','mean','max','product','product_filtered'],default='sum');p.add_argument('--trace-selection',choices=['all','detected'],default='all')
    p.add_argument('--horizon',type=int,default=20);p.add_argument('--min-normal',type=int,default=10);p.add_argument('--persistence',type=int,default=5);p.add_argument('--threshold',type=float,default=3);p.add_argument('--scale-floor',type=float,default=1e-6);p.add_argument('--alpha',type=float,default=.5);p.add_argument('--all-incident-windows',action='store_true');p.add_argument('--worker',action='store_true');p.add_argument('--frequency',default='1min');a=p.parse_args()
    if not (1<=a.min_normal<=a.horizon and a.persistence>=1 and a.repeats>=1 and 0<=a.alpha<=1 and math.isfinite(a.scale_floor) and a.scale_floor>0 and math.isfinite(a.threshold)):p.error('Invalid parameters')
    if a.worker:worker(a);return
    if bool(a.input)==bool(a.prepared_template):p.error('Specify exactly one of --input or --prepared-template')
    if a.dataset=='shapleyiq' and a.input:p.error('ShapleyIQ requires --prepared-template; raw schema adapter not supplied')
    try:import openpyxl
    except ImportError:p.error('Install openpyxl: python -m pip install openpyxl')
    freqs=a.frequencies or PRESETS[a.dataset]
    for f in freqs:
        if pd.Timedelta(f).total_seconds()<=0 or '/' in f or '\\' in f:p.error('Invalid duration')
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'benchmark_config.json').write_text(json.dumps({k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},indent=2))
    rows=[];runs=[];here=Path(__file__).resolve().parent
    for f in freqs:
        folder=a.output/f;folder.mkdir(exist_ok=True);row=dict(dataset=a.dataset,frequency=f,status='failed',number_of_windows=None,**{k:None for k in ['A@1','A@2','A@3','AvgR']});rows.append(row)
        try:
            prepared=Path(a.prepared_template.format(frequency=f)) if a.prepared_template else folder/'shapley.csv'
            if not a.prepared_template:
                print('Preparing '+f,flush=True);start=time.perf_counter()
                cmd=[sys.executable,str(here/'prepare_tracerca.py'),'--input',str(a.input),'--output',str(prepared),'--frequency',f,'--negative-latency','drop','--diagnostics',str(folder/'diagnostics'),'--latency-method',a.latency_method,'--trace-selection',a.trace_selection]
                with (folder/'prepare.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
                row['preparation_wall_seconds']=time.perf_counter()-start
            if not prepared.is_file():raise FileNotFoundError(str(prepared))
            for repeat in range(1,a.repeats+1):
                print(f'GambitRCA-P / {f} / {repeat}/{a.repeats}',flush=True);result=folder/f'run_{repeat}.json'
                cmd=[sys.executable,str(Path(__file__).resolve()),'--worker','--input',str(prepared),'--output',str(result),'--frequency',f]
                for key in PARAMS:cmd.extend(['--'+key.replace('_','-'),str(getattr(a,key))])
                if a.all_incident_windows:cmd.append('--all-incident-windows')
                with (folder/f'run_{repeat}.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
                data=json.loads(result.read_text());runs.append(dict(dataset=a.dataset,frequency=f,repeat=repeat,**data))
                if repeat==1:row.update({k:v for k,v in data.items() if k not in ['wall_seconds','cpu_seconds','cpu_percent_one_core','peak_rss_mib']})
            for key in ['wall_seconds','cpu_seconds','cpu_percent_one_core','peak_rss_mib']:row[key+'_median']=pd.Series([r[key] for r in runs if r['frequency']==f]).median()
        except Exception as exc:row.update(status='failed',error=str(exc));print(f'FAILED {f}: {exc}; see {folder}',flush=True)
        export(rows,runs,a.output)
    print('Outputs:',a.output)
    if any(r['status']=='failed' for r in rows):sys.exit(1)

if __name__=='__main__':main()
