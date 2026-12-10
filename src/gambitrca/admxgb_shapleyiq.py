#!/usr/bin/env python3
"""ADMXGB (XGBoost with data balancing and hyperparameter tuning) on ShapleyIQ,
split by scenario and without label leakage.

Unit: trace. In ShapleyIQ all 12,771 traces stored in the scenario files go through the
injected service (the dataset only stores affected traces). Training label: scenario trace = 1.
The 3,584 traces present only in traces/ (26-03 to 14-04-2022, almost all before the injection
campaign) are treated as normal = 0. This is an ASSUMPTION (the ShapleyIQ README says traces/
contains normal and abnormal traces) and it is recorded in the results.

Features per trace (no absolute time, no scenario name, no users/spawn_rate, no delay):
  n_spans, n_services, trace duration, max./mean span duration, number of errors and, for each
  service, number of spans and maximum and total duration of its spans.

Split: scenarios divided 50/50 into calibration/evaluation, stratified by the injected service(s);
normal traces divided 50/50 by one-hour blocks (fixed seed). Only the calibration half is used to train, tune and choose the
decision threshold. Tuning: RandomizedSearchCV with GroupKFold by scenario (no scenario is split).
Balancing: scale_pos_weight = negatives/positives in the training part of each fold.
Predictions: calibration = out-of-fold (GroupKFold); evaluation and no-scenario traces = final model.
"""
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.metrics import (average_precision_score, roc_auc_score, precision_recall_fscore_support,
                             precision_recall_curve)
from xgboost import XGBClassifier

def features(spans):
    s = spans.copy(); s['dur_ms'] = s.duration_us / 1000.0
    g = s.groupby('trace_id')
    base = pd.DataFrame({'n_spans': g.size(), 'n_services': g.service.nunique(),
                         'trace_ms': (g.apply(lambda x: (x.start_us + x.duration_us).max() - x.start_us.min()) / 1000.0),
                         'span_max_ms': g.dur_ms.max(), 'span_mean_ms': g.dur_ms.mean(), 'n_errors': g.error.sum()})
    per = s.groupby(['trace_id', 'service']).dur_ms.agg(['size', 'max', 'sum']).unstack(fill_value=0)
    per.columns = [f'{svc}__{k}' for k, svc in per.columns]
    return base.join(per).fillna(0.0)

def split_scenarios(sc, seed):
    rng = np.random.default_rng(seed); split = {}
    sc = sc[sc.n_traces > 0]
    for roots, g in sc.groupby('roots'):
        ids = g.scenario.to_numpy().copy(); rng.shuffle(ids)
        k = len(ids) // 2 + (rng.random() < 0.5 if len(ids) % 2 else 0)
        for i, s in enumerate(ids): split[s] = 'calibration' if i < k else 'evaluation'
    return split

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw', required=True); p.add_argument('--output', required=True)
    p.add_argument('--seed', type=int, default=20261208); p.add_argument('--n-iter', type=int, default=30)
    a = p.parse_args(); t0 = time.perf_counter(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    raw = Path(a.raw)
    sc = pd.read_csv(raw / 'scenarios.csv'); tr = pd.read_csv(raw / 'traces.csv.gz', dtype={'scenario': str}).fillna({'scenario': ''})
    sp = pd.read_csv(raw / 'spans.csv.gz', dtype={'parent_id': str})
    X = features(sp).reindex(tr.trace_id).fillna(0.0)
    roots = dict(zip(sc.scenario, sc.roots.astype(str)))
    svc_in = sp.groupby('trace_id').service.agg(set).reindex(tr.trace_id)
    touches = np.array([bool(s) and bool(set(roots.get(s, '').split('|')) & (svc or set()))
                        for s, svc in zip(tr.scenario, svc_in)])
    y = tr.scenario.ne('').astype(int).to_numpy()
    split = split_scenarios(sc, a.seed)
    hour = 'normal_h' + (tr.start_us // 3_600_000_000).astype(str)
    blocks = sorted(hour[tr.scenario.eq('')].unique()); rng = np.random.default_rng(a.seed + 1); rng.shuffle(blocks)
    split.update({b: ('calibration' if i % 2 == 0 else 'evaluation') for i, b in enumerate(blocks)})
    tr['group'] = np.where(tr.scenario.ne(''), tr.scenario, hour)
    tr['split'] = tr.group.map(split); tr['label'] = y
    pd.Series(split).rename_axis('scenario').rename('split').to_csv(out / 'scenario_split.csv')
    cal = tr.split.eq('calibration').to_numpy(); ev = tr.split.eq('evaluation').to_numpy()
    Xc, yc, gc = X[cal], y[cal], tr.group[cal].to_numpy()
    spw = (yc == 0).sum() / max(1, (yc == 1).sum())
    model = XGBClassifier(n_estimators=300, tree_method='hist', eval_metric='logloss', random_state=a.seed,
                          n_jobs=8, scale_pos_weight=spw)
    grid = {'max_depth': [2, 3, 4, 6, 8], 'learning_rate': [0.02, 0.05, 0.1, 0.2], 'n_estimators': [100, 200, 400],
            'subsample': [0.6, 0.8, 1.0], 'colsample_bytree': [0.5, 0.8, 1.0], 'min_child_weight': [1, 3, 5, 10],
            'reg_lambda': [0.1, 1, 10]}
    cv = GroupKFold(n_splits=5)
    search = RandomizedSearchCV(model, grid, n_iter=a.n_iter, scoring='average_precision', cv=cv, random_state=a.seed,
                                n_jobs=1, refit=True)
    search.fit(Xc, yc, groups=gc)
    best = search.best_estimator_
    # out-of-fold predictions on calibration, to choose the threshold without touching the evaluation half
    oof = np.zeros(len(yc))
    for trn, tst in cv.split(Xc, yc, gc):
        m = XGBClassifier(**best.get_params()); m.set_params(scale_pos_weight=(yc[trn] == 0).sum() / max(1, (yc[trn] == 1).sum()))
        m.fit(Xc.iloc[trn], yc[trn]); oof[tst] = m.predict_proba(Xc.iloc[tst])[:, 1]
    pr, rc, th = precision_recall_curve(yc, oof); f1 = 2 * pr * rc / np.maximum(pr + rc, 1e-12)
    thr = float(th[np.argmax(f1[:-1])])
    score = best.predict_proba(X)[:, 1]; score[cal] = oof
    tr['score'] = score; tr['pred'] = (score >= thr).astype(int)
    tr[['trace_id', 'scenario', 'group', 'split', 'label', 'score', 'pred']].to_csv(out / 'trace_predictions.csv.gz', index=False)
    def mets(mask):
        yy, ss, pp = y[mask], score[mask], tr.pred.to_numpy()[mask]
        P, R, F, _ = precision_recall_fscore_support(yy, pp, average='binary', zero_division=0)
        return dict(traces=int(mask.sum()), positives=int(yy.sum()), precision=P, recall=R, f1=F,
                    average_precision=average_precision_score(yy, ss), roc_auc=roc_auc_score(yy, ss),
                    predicted_positive=int(pp.sum()))
    res = dict(seed=a.seed, threshold=thr, best_params=search.best_params_, cv_best_average_precision=search.best_score_,
               scale_pos_weight_calibration=spw, n_features=X.shape[1],
               scenarios=dict(calibration=sum(v == 'calibration' for v in split.values()),
                              evaluation=sum(v == 'evaluation' for v in split.values())),
               calibration_out_of_fold=mets(cal), evaluation=mets(ev),
               scenario_traces_touching_injected_service=int(touches.sum()), scenario_traces=int(y.sum()),
               normal_assumption='traces only in traces/ treated as normal (assumption)',
               elapsed_seconds=time.perf_counter() - t0)
    imp = pd.Series(best.feature_importances_, index=X.columns).sort_values(ascending=False)
    imp.head(30).to_csv(out / 'feature_importance_top30.csv')
    (out / 'detector_metrics.json').write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps(res, indent=2, default=float))

if __name__ == '__main__':
    main()
