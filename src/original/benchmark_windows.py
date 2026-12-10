#!/usr/bin/env python3
"""Separate-process temporal-method benchmarks and window preparation timing."""
import argparse,json,subprocess,sys,time,resource,os,random
from pathlib import Path
from types import SimpleNamespace
import pandas as pd

METHODS=['GambitRCA-Delta','Change-positive','Level-only','GambitRCA-P']

def usage():
    r=resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_utime+r.ru_stime, r.ru_maxrss/(1024**2 if sys.platform=='darwin' else 1024)

def worker(a):
    from evaluate_gambitrca import validate,evaluate
    df=validate(pd.read_csv(a.input))
    args=SimpleNamespace(horizon=20,min_normal=10,persistence=5,threshold=3.,scale_floor=1e-6,alpha=.5,frequency=a.frequency,all_incident_windows=False,method=a.method,no_details=True)
    cpu0,_=usage();wall=time.perf_counter()
    summary,_,_=evaluate(df,args)
    elapsed=time.perf_counter()-wall;cpu1,peak=usage()
    summary.to_csv(a.output,index=False)
    Path(str(a.output)+'.resources.json').write_text(json.dumps(dict(method=a.method,frequency=a.frequency,evaluation_wall_seconds=elapsed,evaluation_cpu_seconds=cpu1-cpu0,evaluation_cpu_percent=100*(cpu1-cpu0)/elapsed,process_peak_rss_mib=peak,logical_cpus=os.cpu_count(),note='RSS peak includes Python/imports/input loading; timing excludes input loading and CSV output. Details output disabled. Shared input validation and eligibility policy retained.'),indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--minutes',nargs='+',type=float,default=[1,2,3,5,7,9,11,13,15,30,60,600,1000,1200])
    p.add_argument('--repeats',type=int,default=3);p.add_argument('--reuse-prepared',action='store_true')
    p.add_argument('--prepare-worker',action='store_true');p.add_argument('--worker',action='store_true');p.add_argument('--method',choices=METHODS);p.add_argument('--frequency',default='1min')
    a=p.parse_args()
    if a.prepare_worker:
        import runpy
        cpu0,_=usage();start=time.perf_counter()
        sys.argv=[str(Path(__file__).resolve().parent/'prepare_tracerca.py'),'--input',str(a.input),'--output',str(a.output),'--frequency',a.frequency,'--negative-latency','drop','--diagnostics',str(a.output.parent/'diagnostics')]
        try:
            runpy.run_path(sys.argv[0],run_name='__main__')
        finally:
            cpu1,peak=usage();elapsed=time.perf_counter()-start
            Path(str(a.output)+'.preparation_resources.json').write_text(json.dumps({'wall_seconds':elapsed,'cpu_seconds':cpu1-cpu0,'cpu_percent':100*(cpu1-cpu0)/elapsed,'process_peak_rss_mib':peak,'note':'Shared preparation includes input loading and output writing.'},indent=2))
        return
    if a.worker: worker(a);return
    if a.repeats<1 or any(m<=0 for m in a.minutes):p.error('Positive durations and repeats required')
    a.output.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent;results=[];metrics=[];failures=[]
    for minute in a.minutes:
        seconds=minute*60
        if seconds!=int(seconds):p.error('Durations must be whole seconds')
        freq=f'{int(seconds)}s';folder=a.output/f'{minute:g}min';folder.mkdir(exist_ok=True)
        prepared=folder/'shapley.csv'
        if not(a.reuse_prepared and prepared.exists()):
            start=time.perf_counter()
            command=[sys.executable,str(Path(__file__).resolve()),'--prepare-worker','--input',str(a.input),'--output',str(prepared),'--frequency',freq]
            print(f'Preparing {minute:g} min',flush=True)
            code=subprocess.run(command).returncode
            (folder/'preparation_timing.json').write_text(json.dumps({'wall_seconds':time.perf_counter()-start,'exit_code':code,'frequency':freq,'note':'Preparation shared by all methods; includes loading and writing. Resource costs not attributed to individual temporal methods.'}))
            if code: failures.append({'minutes':minute,'stage':'prepare'});continue
        for repeat in range(a.repeats):
            order=METHODS.copy();random.Random(42+repeat).shuffle(order)
            for method in order:
                output=folder/f'{method}-{repeat+1}.csv'
                command=[sys.executable,str(Path(__file__).resolve()),'--worker','--input',str(prepared),'--output',str(output),'--frequency',freq,'--method',method]
                print(f'{minute:g} min / {method} / repeat {repeat+1}',flush=True)
                code=subprocess.run(command).returncode
                if code:failures.append({'minutes':minute,'method':method,'repeat':repeat+1});continue
                data=json.loads(Path(str(output)+'.resources.json').read_text());data.update(minutes=minute,repeat=repeat+1);results.append(data)
                if repeat==0:
                    table=pd.read_csv(output);table['minutes']=minute;metrics.append(table)
            if results:pd.DataFrame(results).to_csv(a.output/'resources_runs.csv',index=False)
    if results:
        runs=pd.DataFrame(results)
        columns=['evaluation_wall_seconds','evaluation_cpu_seconds','evaluation_cpu_percent','process_peak_rss_mib']
        runs.groupby(['minutes','method'])[columns].agg(['median','min','max']).to_csv(a.output/'resources_summary.csv')
    if metrics:pd.concat(metrics,ignore_index=True).to_csv(a.output/'metrics_all_windows.csv',index=False)
    (a.output/'failures.json').write_text(json.dumps(failures,indent=2))
    print(f'Done: {a.output}; failed configurations: {len(failures)}')

if __name__=='__main__':main()
