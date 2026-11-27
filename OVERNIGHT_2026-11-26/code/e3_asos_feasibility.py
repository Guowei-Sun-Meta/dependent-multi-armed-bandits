"""E3: feasibility check 1 of kdd/experiment_proposals.md on the ASOS Digital Experiments Dataset
(Liu et al., arXiv 2111.10198; data from osf.io/64jsb, saved in data/asos/, CC BY 4.0 per the datasheet
header on OSF -- check the licence before redistribution).

The file holds, per experiment x variant x metric, cumulative user counts, means and variances
of a user-level metric at 12-hour or daily checkpoints. Sequential tests (mSPRT, confidence
sequences) assume the score process B_k = I_k * (mean_t - mean_c), with information
I_k = 1 / (var_t/n_t + var_c/n_c), has independent increments with variance I_k - I_{k-1}.
We standardize the increments, w_k = (dB_k - theta * dI_k) / sqrt(dI_k) with theta the final
effect estimate, and report per series the lag-one autocorrelation of w and its variance
(both should be about 0 and 1 under the independent-increment model), keeping steps with dI > 0.

Usage: .venv/bin/python -I OVERNIGHT_2026-11-26/code/e3_asos_feasibility.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = Path(__file__).resolve().parents[1] / "results"
d = pd.read_csv(ROOT / "data" / "asos" / "asos_digital_experiments_dataset.csv")
rows = []
for (e, v, m), g in d.groupby(["experiment_id", "variant_id", "metric_id"]):
    g = g.sort_values("time_since_start")
    g = g[(g.count_c > 0) & (g.count_t > 0) & (g.variance_c > 0) & (g.variance_t > 0)]
    if len(g) < 12:
        continue
    for daily in (False, True):
        h = g[np.isclose(g.time_since_start % 1, 0)] if daily else g
        if len(h) < 12:
            continue
        info = 1 / (h.variance_t / h.count_t + h.variance_c / h.count_c).to_numpy()
        delta = (h.mean_t - h.mean_c).to_numpy()
        B = info * delta
        dI, dB = np.diff(info), np.diff(B)
        ok = dI > 0
        if ok.sum() < 10:
            continue
        w = (dB[ok] - delta[-1] * dI[ok]) / np.sqrt(dI[ok])
        both = ok[1:] & ok[:-1]
        w_full = np.where(ok, (dB - delta[-1] * dI) / np.sqrt(np.where(ok, dI, 1)), np.nan)
        a, b = w_full[1:][both], w_full[:-1][both]
        rho = np.corrcoef(a, b)[0, 1] if len(a) > 8 else np.nan
        dd = np.diff(delta)
        rows.append({"experiment": e, "variant": v, "metric": m, "daily_only": daily, "checkpoints": len(h),
                     "steps_used": int(ok.sum()), "share_steps_info_increasing": float(ok.mean()),
                     "lag1_autocorr_std_increments": rho, "var_std_increments": float(np.var(w)),
                     "lag1_autocorr_diff_of_means_increments": float(np.corrcoef(dd[1:], dd[:-1])[0, 1])})
r = pd.DataFrame(rows)
r.to_csv(RES / "e3_asos_series.csv", index=False)
out = ["# E3: ASOS feasibility check", "",
       f"{d.experiment_id.nunique()} experiments, {len(d.groupby(['experiment_id','variant_id','metric_id']))} experiment x variant x metric series in the file.", ""]
tab = []
for daily in (False, True):
    for m in sorted(r.metric.unique()):
        x = r[(r.daily_only == daily) & (r.metric == m)]
        if len(x) == 0:
            continue
        q = x.lag1_autocorr_std_increments.dropna()
        tab.append({"checkpoints": "daily" if daily else "all (12 h or daily)", "metric": m, "series": len(x),
                    "median lag-1 autocorr of standardized increments": f"{q.median():.3f}",
                    "IQR": f"[{q.quantile(.25):.3f}, {q.quantile(.75):.3f}]",
                    "share of series with |autocorr| > 0.2": f"{(q.abs() > 0.2).mean():.2f}",
                    "share with autocorr > 0.2": f"{(q > 0.2).mean():.2f}",
                    "median variance of standardized increments": f"{x.var_std_increments.median():.2f}",
                    "median share of steps with increasing information": f"{x.share_steps_info_increasing.median():.2f}"})
out += [pd.DataFrame(tab).to_markdown(index=False), ""]
(RES / "tables_e3.md").write_text("\n".join(out))
print("\n".join(out))
