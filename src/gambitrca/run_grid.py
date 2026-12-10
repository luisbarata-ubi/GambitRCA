#!/usr/bin/env python3
"""Runs the fixed pipeline over a grid of configurations and records, with each result,
the git commit, the command, the seed and the configuration.

Example (Table 2, TraceRCA):
  python src/gambitrca/run_grid.py --prep results/prep/tracerca --output results/A_tracerca_table2 \
     --windows 1 2 3 5 7 9 11 13 15 30 60 600 6000 10000 --href 120 --min-ref 60
"""
import argparse, json, subprocess, sys, time, resource
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import evaluate, case_table, summarize, load_prep, METHODS

def git_state():
    root = Path(__file__).resolve().parents[2]
    c = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(root), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip()
    return c, bool(dirty)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--prep', required=True); p.add_argument('--output', required=True)
    p.add_argument('--windows', type=int, nargs='+', required=True, help='window sizes in ticks')
    p.add_argument('--offsets', type=int, nargs='+', default=[0], help='start offsets, in ticks (or fractions with --offset-fractions)')
    p.add_argument('--offset-fractions', type=float, nargs='*', help='offsets as a fraction of the window, e.g. 0 0.2 0.4 0.6 0.8')
    p.add_argument('--selections', nargs='+', default=['admxgb']); p.add_argument('--taus', type=float, nargs='+', default=[50])
    p.add_argument('--constructions', nargs='+', default=['product']); p.add_argument('--alphas', type=float, nargs='+', default=[0.5])
    p.add_argument('--href', type=int, required=True); p.add_argument('--min-ref', type=int, required=True)
    p.add_argument('--coverage', default='complete', choices=['complete', 'any'])
    p.add_argument('--eps', type=float, default=1e-6); p.add_argument('--methods', nargs='+', default=METHODS)
    p.add_argument('--case-filter', help='boolean column of cases.csv to use as a subset, e.g. frozen_24')
    p.add_argument('--case-ids', help='file with case_id values (one per line), e.g. evaluation scenarios')
    p.add_argument('--seed', type=int, default=20261208); p.add_argument('--n-boot', type=int, default=1000)
    p.add_argument('--keep-windows', action='store_true', help='writes per-window metrics (large files)')
    a = p.parse_args()
    commit, dirty = git_state()
    if dirty: sys.exit('There are uncommitted changes in src/: git commit before running.')
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    meta = dict(command=' '.join(sys.argv), commit=commit, seed=a.seed, n_boot=a.n_boot, config=vars(a),
                started=time.strftime('%Y-%m-%dT%H:%M:%S'))
    t0 = time.perf_counter(); prep = load_prep(a.prep)
    if a.case_filter: prep['cases'] = prep['cases'][prep['cases'][a.case_filter].astype(bool)]
    if a.case_ids:
        ids = set(Path(a.case_ids).read_text().split()); prep['cases'] = prep['cases'][prep['cases'].case_id.isin(ids)]
    meta['load_seconds'] = time.perf_counter() - t0
    summaries, cases_all, timing = [], [], []
    for w in a.windows:
        offs = sorted({int(round(f * w)) for f in a.offset_fractions}) if a.offset_fractions else a.offsets
        for off in offs:
            for sel in a.selections:
                for tau in a.taus:
                    for con in a.constructions:
                        for al in a.alphas:
                            t1 = time.perf_counter(); c1 = time.process_time()
                            d = evaluate(prep, w, offset=off, selection=sel, tau=tau, construction=con, href=a.href,
                                         min_ref=a.min_ref, eps=a.eps, alpha=al, methods=a.methods, coverage=a.coverage)
                            key = dict(window=w, offset=off, selection=sel, tau=tau, construction=con, alpha=al)
                            ct = case_table(d).assign(**key); cases_all.append(ct)
                            for phase in ['all', 'onset', 'sustained']:
                                dd = d if phase == 'all' else d[d.phase == phase]
                                if len(dd) == 0: continue
                                s = summarize(case_table(dd), a.n_boot, a.seed).assign(phase=phase, **key)
                                summaries.append(s)
                            st = d.groupby(['method', 'status']).size().unstack(fill_value=0)
                            st.assign(**key).to_csv(out / f'status_w{w}_o{off}_{sel}_t{tau:g}_{con}_a{al:g}.csv')
                            if a.keep_windows:
                                d.to_csv(out / f'windows_w{w}_o{off}_{sel}_t{tau:g}_{con}_a{al:g}.csv.gz', index=False)
                            timing.append(dict(**key, wall_seconds=time.perf_counter() - t1, cpu_seconds=time.process_time() - c1))
                            print(f'w={w} off={off} {sel} tau={tau:g} {con} alpha={al:g}: {time.perf_counter() - t1:.1f}s', flush=True)
    S = pd.concat(summaries, ignore_index=True)
    lead = ['window', 'offset', 'selection', 'tau', 'construction', 'alpha', 'phase', 'method']
    S = S[lead + [c for c in S.columns if c not in lead]]
    S.to_csv(out / 'summary.csv', index=False); pd.concat(cases_all).to_csv(out / 'case_metrics.csv', index=False)
    pd.DataFrame(timing).to_csv(out / 'timing.csv', index=False)
    meta.update(finished=time.strftime('%Y-%m-%dT%H:%M:%S'), total_seconds=time.perf_counter() - t0,
                peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20,
                n_cases=int(prep['cases'].case_id.nunique()),
                metric_definition=('case = injection; per case, mean over all windows intersecting the injection; '
                                   'abstention, no ADMXGB detection or incomplete window = failure (A@k=0, rank=n+1); '
                                   'mean across cases; percentile bootstrap 95% CI over cases; '
                                   '*_cond = mean over evaluated windows only (paper style); ties = uniform expectation'))
    (out / 'run_meta.json').write_text(json.dumps(meta, indent=2, default=str))
    show = S[(S.phase == 'all')][['window', 'offset', 'method', 'cases', 'cases_with_evaluation', 'coverage', 'A@1', 'A@1_lo', 'A@1_hi',
                                  'A@2', 'A@3', 'AvgR', 'A@1_cond', 'AvgR_cond']]
    pd.set_option('display.width', 250, 'display.max_rows', 500); print(show.round(3).to_string(index=False))

if __name__ == '__main__':
    main()
