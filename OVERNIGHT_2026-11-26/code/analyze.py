"""Tables for tonight's experiments. Writes results/tables_e1.md, tables_e2b.md, tables_e2.md and
the snapshot kdd/submission/data/real_dynamics_certificates_2026_11_26.csv used by the figure.

Usage: .venv/bin/python -I OVERNIGHT_2026-11-26/code/analyze.py [e1|e1long|e2b|e2]
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE.parent / "results"
CERT = {"iid": "iid", "lrv": "iid radius, long-run variance", "plugin": "B1'' scalar nuisance",
        "ell": "ellipsoid, prior = ridge", "ms": "multi-scale ellipsoid"}


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(c - h, 0.0), min(c + h, 1.0)


def share(s):
    s = s.dropna().astype(bool)
    k, n = int(s.sum()), len(s)
    lo, hi = wilson(k, n)
    return f"{k}/{n} [{100 * lo:.1f}, {100 * hi:.1f}]"


def mean_ci(x):
    x = np.asarray(x, float)
    h = 1.96 * x.std(ddof=1) / np.sqrt(len(x))
    return f"{x.mean():.1f} ± {h:.1f}"


def e1(tag=""):
    d = pd.read_csv(RES / f"e1_runs{tag}.csv")
    rows, snap = [], []
    for (policy, k, model, cert), g in d.groupby(["policy", "k", "model", "cert"], sort=False):
        anyv = g.ub_violation | g.lb_violation | g.contrast_violation
        r = {"policy": {"sp": "SP-UCB", "se": "elimination"}[policy], "k": k, "model": model, "certificate": CERT[cert],
             "worlds": len(g), "upper-bound violation": share(g.ub_violation), "any violation": share(anyv),
             f"regret@{int(g['T'].iloc[0])} (mean ± 95%)": mean_ci(g["regret@T"]),
             "arm width, median": f"{g.median_arm_width_end.median():.3f}",
             "best-2nd half-width": f"{g.best_second_halfwidth_end.median():.3f}"}
        if policy == "se":
            r["best dropped"] = share(g.best_eliminated)
            r["active at end"] = f"{g.active_at_end.mean():.1f}"
            fe = g.first_elim_day[g.first_elim_day >= 0]
            r["first drop, median day"] = f"{fe.median():.0f} ({len(fe)}/{len(g)})" if len(fe) else "never"
        rows.append(r)
        lo, hi = wilson(int(g.ub_violation.sum()), len(g))
        lo2, hi2 = wilson(int(anyv.sum()), len(g))
        se = g["regret@T"].std(ddof=1) / np.sqrt(len(g))
        snap.append({"policy": policy, "budget": k, "model": model, "cert": cert, "worlds": len(g),
                     "failure_rate": g.ub_violation.mean(), "ci_low": lo, "ci_high": hi,
                     "any_failure_rate": anyv.mean(), "any_ci_low": lo2, "any_ci_high": hi2,
                     "mean_regret": g["regret@T"].mean(), "regret_se": se,
                     "active_at_end": g.active_at_end.mean(),
                     "best_eliminated": g.best_eliminated.mean() if policy == "se" else np.nan,
                     "median_arm_width": g.median_arm_width_end.median(),
                     "median_best_second_halfwidth": g.best_second_halfwidth_end.median(),
                     "median_multiplier": g.median_multiplier_end.median()})
    t = pd.DataFrame(rows)
    out = [f"# E1{tag}: certificates on Wikipedia-calibrated worlds (Gaussian innovations)", "",
           "Intervals on shares are 95% Wilson; on regret, mean ± 1.96 standard errors over worlds. "
           "`any violation` adds lower bounds above an arm's mean and, for the ellipsoids under elimination, "
           "certified contrasts above the true difference.", ""]
    for pol in ("SP-UCB", "elimination"):
        out += [f"## {pol}", "", t[t.policy == pol].drop(columns="policy").dropna(axis=1, how="all").to_markdown(index=False), ""]
    (RES / f"tables_e1{tag}.md").write_text("\n".join(out))
    pd.DataFrame(snap).to_csv(RES / f"e1_summary{tag}.csv", index=False)
    if tag == "":
        pd.DataFrame(snap).to_csv(ROOT / "kdd" / "submission" / "data" / "real_dynamics_certificates_2026_11_26.csv", index=False)
    print("\n".join(out))


def e2b():
    d = pd.read_csv(RES / "e2b_scaling.csv")
    T = d["T"].max()
    a = d[d["T"] == T].set_index(["phi", "policy"])
    b = d[d["T"] == 20000].set_index(["phi", "policy"])
    rows = []
    for phi in sorted(d.phi.unique()):
        r = {"phi": phi, "long-run variance + r": f"{a.loc[(phi, 'innov'), 'long_run_var']:.2f}"}
        for p in ("innov", "lrv", "iid"):
            x = a.loc[(phi, p)]
            r[f"{p}: suboptimal pulls at {T}"] = f"{x.sub_pulls_mean:.0f} ± {1.96 * x.sub_pulls_se:.0f}"
            r[f"{p}: pulls({T})/pulls(20000)"] = f"{x.sub_pulls_mean / b.loc[(phi, p), 'sub_pulls_mean']:.2f}"
            r[f"{p}: worlds with a violation"] = f"{int(x.violations)}/{int(x.worlds)}"
        x = a.loc[(phi, "innov")]
        r["innov pulls / (long-run variance + r)"] = f"{x.sub_pulls_mean / x.long_run_var:.0f}"
        r["T1 count bound"] = f"{x.t1_count_bound:.0f}"
        rows.append(r)
    out = ["# E2b: scaling of certified UCB on independent AR(1) arms", "",
           "5 arms, gap 0.5, V = 1, r = 0.01, 200 worlds. `innov` is UCB on the scalar innovation certificate (B1'); "
           "`lrv` and `iid` are sample-mean UCB with the long-run and the marginal variance in the radius. "
           "A ratio pulls(200000)/pulls(20000) near 10 means linear regret; near 1 means the arms were resolved.", "",
           pd.DataFrame(rows).to_markdown(index=False), ""]
    (RES / "tables_e2b.md").write_text("\n".join(out))
    print("\n".join(out))


def e2():
    out = ["# E2: certificates-under-persistence toy, 100 seeds per cell", "",
           "20 arms in 4 components, AR(1), T = 5,000. Mean regret is mean ± 1.96 standard errors over seeds; "
           "shares are k/n with 95% Wilson intervals in percent.", ""]
    for config in ("independent", "correlated"):
        f = RES / f"e2_runs_{config}.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        out += [f"## {config} shocks: mean regret", ""]
        piv = d.groupby(["batch", "phi", "policy"], sort=False)["regret"].apply(mean_ci).unstack("policy")
        out += [piv.to_markdown(), "", f"## {config} shocks: current-field loss (noisy field)", ""]
        piv = d.groupby(["batch", "phi", "policy"], sort=False)["current_field_loss"].apply(lambda x: f"{x.mean():.0f}").unstack("policy")
        out += [piv.to_markdown(), "", f"## {config} shocks: runs with an upper-bound violation / with any violation", ""]
        dd = d[d.policy.str.startswith("sp_")]
        v = dd.groupby(["batch", "phi", "policy"], sort=False).apply(
            lambda g: f"{share(g.ub_violation)} / {share(g.ub_violation | g.lb_violation)}").unstack("policy")
        out += [v.to_markdown(), "", f"## {config} shocks: elimination, best arm dropped; arms left", ""]
        dd = d[d.policy.str.startswith("se_")]
        v = dd.groupby(["batch", "phi", "policy"], sort=False).apply(
            lambda g: f"{share(g.best_eliminated)}; {g.active_at_end.mean():.1f}").unstack("policy")
        out += [v.to_markdown(), ""]
    (RES / "tables_e2.md").write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "e1"
    {"e1": e1, "e1long": lambda: e1("_h2920"), "e2b": e2b, "e2": e2}[which]()
