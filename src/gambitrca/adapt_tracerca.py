#!/usr/bin/env python3
"""Converts the output of src/repro/prepare_minutes.py (TraceRCA) to the pipeline format.
tick = UTC minute (Unix minutes). Cases = ret_info.csv (33 injections, 5 min, +08:00 -> UTC).
Candidates = the 13 call targets in the dataset (selection 'all', tau 0)."""
import argparse, json
from pathlib import Path
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument('--minutes-prep', required=True); p.add_argument('--faults', required=True)
p.add_argument('--frozen', required=True); p.add_argument('--output', required=True)
a = p.parse_args(); src = Path(a.minutes_prep); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
tm = pd.read_csv(src / 'target_minutes.csv').rename(columns={'minute': 'tick'}); tm.insert(0, 'series', 'tracerca')
tm.to_csv(out / 'target_ticks.csv', index=False)
mi = pd.read_csv(src / 'minutes.csv').rename(columns={'minute': 'tick'}); mi.insert(0, 'series', 'tracerca')
mi[['series', 'tick', 'detected', 'rows', 'anomalous_rows']].to_csv(out / 'ticks.csv', index=False)
f = pd.read_csv(a.faults, dtype={'fault_id': str})
start = pd.to_datetime(f.time_preliminary, utc=True); end = start + pd.to_timedelta(f.duration)
frozen = set(json.loads(Path(a.frozen).read_text())['common_incidents'])
cases = pd.DataFrame(dict(case_id=f.fault_id, series='tracerca', root=f.ground_truth,
                          start_tick=(start.astype('int64') // 60_000_000_000), end_tick=-(-end.astype('int64') // 60_000_000_000),
                          frozen_24=f.fault_id.isin(frozen)))
cases.to_csv(out / 'cases.csv', index=False)
players = sorted(tm[(tm.selection == 'all') & (tm.tau == 0)].service.unique())
(out / 'players.json').write_text(json.dumps({'tracerca': players}, indent=1))
print(len(cases), 'cases;', len(players), 'candidates:', players)
