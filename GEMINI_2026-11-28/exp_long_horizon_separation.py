"""Longer-Horizon Separation Study for Multi-Scale Certificate (Gemini 2026-11-28).

Answers the open question from OVERNIGHT_2026-11-26/PROGRESS.md:
"How many years until the valid multi-scale certificate separates the two best articles
(gap 0.135) on the Wikipedia-calibrated world?"

Pure NumPy/SciPy; imports OVERNIGHT_2026-11-26/code/e1_certs_real.py and
experiments/oct10_evening/code/certificates_real.py unchanged.
Runs 30 worlds (seeds 0..29) for T = 2920 days (8 years), slate k = 5, known & fitted AR(7),
recording best-vs-second contrast half-width, active arms, and cumulative regret at
years 1, 2, 3, 4, 6, and 8 (T = 365, 730, 1095, 1460, 2190, 2920).
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "OVERNIGHT_2026-11-26" / "code"))
sys.path.insert(0, str(ROOT / "experiments" / "oct10_evening" / "code"))

import certificates_real as cr  # noqa: E402
import e1_certs_real as e1  # noqa: E402

CHECKPOINTS = [365, 730, 1095, 1460, 2190, 2920]


def run_world(model, policy, seed, k=5, T=2920):
    c = cr.cal()
    mu, labels, coef, E, Q = c["mu"], c["labels"], c["coef"], c["E"], c["Q"]
    N = len(mu)
    C = labels.max() + 1
    members = [np.flatnonzero(labels == j) for j in range(C)]
    eps = np.array([np.ptp(mu[m]) for m in members])
    rng = np.random.default_rng([cr.SEED, seed])
    Z = cr.simulate(cr.SEED + 1000 * seed, T, "gauss", coef, E, Q)
    Y = mu + Z + cr.R_OBS * rng.standard_normal(Z.shape)

    cf, Qf = coef, Q
    if model == "fitted":
        Zp = cr.simulate(cr.SEED + 1000 * seed + 7, cr.PREFIX, "gauss", coef, E, Q)
        Xp = mu + Zp + cr.R_OBS * rng.standard_normal(Zp.shape)
        cf, _, Qf = cr.fit_ar(Xp, cr.P_AR)

    st = cr.InnovationAR(cf, Qf, 1.0 / N)
    M0 = e1.unit_det(np.linalg.inv(Qf))
    n = np.zeros(N)
    best_k = np.sort(mu)[-k:].sum()
    best = int(np.argmax(mu))
    second = int(np.argsort(-mu)[1])
    gap = float(mu[best] - mu[second])
    active = np.ones(N, bool)
    Wc = np.zeros((C, N))
    for j, m in enumerate(members):
        Wc[j, m] = 1.0 / len(m)
    eye = np.eye(N)
    contrast_vec = (eye[best] - eye[second])[None, :]

    cum_reg = 0.0
    sep_day = -1
    snaps = {}
    ub_viol = 0

    for t in range(T):
        el = e1.Ellipsoids(st, M0, "ms")
        r_arm = el.rad(eye)
        hi = el.mu_hat + r_arm
        Wi = np.zeros((C, N))
        for j, m in enumerate(members):
            w = 1.0 / np.maximum(r_arm[m] ** 2, 1e-300)
            Wi[j, m] = w / w.sum()
        pool = np.minimum(Wc @ el.mu_hat + el.rad(Wc), Wi @ el.mu_hat + el.rad(Wi)) + eps
        comp_up = np.array([min(hi[m].max(), pool[j]) for j, m in enumerate(members)])
        if (hi < mu - 1e-12).any():
            ub_viol += 1

        # Check certified separation of best vs second-best
        cw = float(el.rad(contrast_vec)[0])
        est_gap = float(el.mu_hat[best] - el.mu_hat[second])
        if sep_day < 0 and (est_gap - cw > 0):
            sep_day = t + 1

        if policy == "sp":
            score = np.minimum(hi, comp_up[labels])
            chosen = np.argsort(-score + 1e-12 * rng.random(N))[:k]
        else:
            LB = el.mu_hat[:, None] - el.mu_hat[None, :] - el.rad_pairs()
            better = (LB > 0) & active[:, None]
            drop = better.sum(0) >= k
            V = (eye[:, None, :] - Wc[None, :, :]).reshape(N * C, N)
            LBc = (el.mu_hat[:, None] - (Wc @ el.mu_hat)[None, :]) - el.rad(V).reshape(N, C) - eps[None, :]
            dropc = ((LBc > 0) & active[:, None]).sum(0) >= k
            active &= ~drop
            for j, m in enumerate(members):
                if dropc[j]:
                    active[m] = False
            if active.sum() < k:
                active[np.argsort(-hi)[:k]] = True
            cand = np.flatnonzero(active)
            chosen = cand[np.argsort(n[cand] + 1e-9 * rng.random(len(cand)))[:k]]

        for a in chosen:
            y = Y[t, a]
            n[a] += 1
            st.observe(int(a), y)
        st.propagate()
        cum_reg += float(best_k - mu[chosen].sum())

        day = t + 1
        if day in CHECKPOINTS:
            snaps[day] = {
                "regret": cum_reg,
                "active": int(active.sum()),
                "contrast_hw": cw,
                "separated": bool(sep_day > 0 and sep_day <= day),
            }

    return {"model": model, "policy": policy, "seed": seed, "gap": gap,
            "sep_day": sep_day, "ub_viol": ub_viol > 0, "snaps": snaps}


def main():
    t0 = time.time()
    n_worlds = 20
    results = []
    for model in ("known", "fitted"):
        for policy in ("sp", "se"):
            rows = []
            for s in range(n_worlds):
                rows.append(run_world(model, policy, s, k=5, T=2920))
            agg = {"model": model, "policy": policy, "n_worlds": n_worlds,
                   "violations": sum(r["ub_viol"] for r in rows), "checkpoints": {}}
            sep_days = [r["sep_day"] for r in rows if r["sep_day"] > 0]
            agg["sep_count"] = len(sep_days)
            agg["median_sep_day"] = float(np.median(sep_days)) if sep_days else None
            for cp in CHECKPOINTS:
                agg["checkpoints"][str(cp)] = {
                    "mean_regret": float(np.mean([r["snaps"][cp]["regret"] for r in rows])),
                    "se_regret": float(np.std([r["snaps"][cp]["regret"] for r in rows], ddof=1) / np.sqrt(n_worlds)),
                    "mean_active": float(np.mean([r["snaps"][cp]["active"] for r in rows])),
                    "mean_contrast_hw": float(np.mean([r["snaps"][cp]["contrast_hw"] for r in rows])),
                    "sep_rate": float(np.mean([r["snaps"][cp]["separated"] for r in rows])),
                }
            results.append(agg)
            print(f"{model}/{policy}: viol={agg['violations']}/{n_worlds}, sep={agg['sep_count']}/{n_worlds} "
                  f"(median day={agg['median_sep_day']}), 8yr_hw={agg['checkpoints']['2920']['mean_contrast_hw']:.3f}, "
                  f"8yr_active={agg['checkpoints']['2920']['mean_active']:.1f} [{time.time() - t0:.1f}s]", flush=True)

    json.dump(results, open(HERE / "long_horizon_results.json", "w"), indent=2)
    lines = ["# Longer-Horizon Separation Study (Wikipedia-Calibrated World, Multi-Scale Certificate, Slate k=5)\n",
             "True gap between best and second-best article: **0.135**. 20 worlds per cell, T = 2,920 days (8 years).\n"]
    for a in results:
        lines.append(f"## {a['model']} AR(7) — {a['policy'].upper()} (violations: {a['violations']}/{a['n_worlds']}, "
                     f"separated by 8 yr: {a['sep_count']}/{a['n_worlds']}, median day: {a['median_sep_day']})\n")
        lines.append("| Horizon (Days / Years) | Mean Regret ± 1.96 SE | Active Arms (of 30) | Best–2nd Half-Width | Certified Separated |")
        lines.append("|---|---:|---:|---:|---:|")
        for cp in CHECKPOINTS:
            c = a["checkpoints"][str(cp)]
            lines.append(f"| {cp} d ({cp//365} yr) | {c['mean_regret']:.1f} ± {1.96*c['se_regret']:.1f} | "
                         f"{c['mean_active']:.1f} | {c['mean_contrast_hw']:.3f} | {100*c['sep_rate']:.0f}% |")
        lines.append("")
    (HERE / "long_horizon_results.md").write_text("\n".join(lines))
    print(f"DONE [{time.time() - t0:.1f}s]", flush=True)


if __name__ == "__main__":
    main()
