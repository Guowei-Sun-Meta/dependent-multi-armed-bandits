"""E2b: does the mean regret of certified UCB on independent AR(1) arms scale with the long-run
variance, as the count bound of derivations.md (T1) predicts?

K = 5 independent AR(1) arms, one best arm, common gap 0.5, stationary variance V = 1, sensor
variance r = 0.01, phi in {0, 0.5, 0.8, 0.9, 0.95}, T = 200,000, 200 worlds per cell (vectorized
over worlds). Policies, all with delta = 0.05:
    innov  UCB on the scalar innovation-regression certificate (B1');
    lrv    sample-mean UCB with the long-run variance in the radius;
    iid    sample-mean UCB with the marginal variance in the radius.
Output: suboptimal pulls at T, two-sided anytime violations, and the T1 count bound.

Usage: OMP_NUM_THREADS=1 .venv/bin/python -I OVERNIGHT_2026-11-26/code/e2b_scaling.py
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"
K, GAP, V, R, DELTA, ALPHA = 5, 0.5, 1.0, 0.01, 0.05, 1.0
PHIS = (0.0, 0.5, 0.8, 0.9, 0.95)


def run(phi, policy, S, T, seed=20261126):
    rng = np.random.default_rng([seed, int(phi * 1000)])   # same worlds for every policy
    q = (1 - phi ** 2) * V
    best = np.arange(S) % K
    mu = np.full((S, K), 0.5)
    mu[np.arange(S), best] = 0.5 + GAP
    z = np.sqrt(V) * rng.standard_normal((S, K))
    rows = np.arange(S)
    n = np.zeros((S, K))
    ssum = np.zeros((S, K))
    D, P, g = np.zeros((S, K)), np.full((S, K), V), np.zeros((S, K))
    J, qv = np.full((S, K), ALPHA), np.zeros((S, K))
    viol = np.zeros(S, bool)
    sub = np.zeros(S)
    sub_at = {}
    ell = np.log(2 * K * T / DELTA)
    var = {"iid": V + R, "lrv": V * (1 + phi) / (1 - phi) + R}.get(policy)
    L2 = 2 * np.log(K / DELTA)
    for t in range(T):
        if policy == "innov":
            est = qv / J
            rad = np.sqrt((L2 + np.log(J / ALPHA)) / J) + ALPHA / J
        else:
            nn = np.maximum(n, 1)
            est = ssum / nn
            rad = np.where(n > 0, np.sqrt(2 * var * ell / nn), np.inf)
        viol |= ((est + rad < mu - 1e-12) | (est - rad > mu + 1e-12)).any(1)
        a = np.argmax(est + rad, 1)
        y = mu[rows, a] + z[rows, a] + np.sqrt(R) * rng.standard_normal(S)
        sub += a != best
        n[rows, a] += 1
        ssum[rows, a] += y
        if policy == "innov":
            v = 1 + D[rows, a]
            d = P[rows, a] + R
            res = y - g[rows, a]
            J[rows, a] += v * v / d
            qv[rows, a] += v * res / d
            k = P[rows, a] / d
            g[rows, a] += k * res
            D[rows, a] -= k * v
            P[rows, a] -= k * P[rows, a]
            g *= phi
            D *= phi
            P = phi * phi * P + q
        z = phi * z + np.sqrt(q) * rng.standard_normal((S, K))
        if t + 1 in (20000, T):
            sub_at[t + 1] = sub.copy()
    return sub_at, viol


def main(S=200, T=200000):
    out = []
    t0 = time.time()
    for phi in PHIS:
        q = (1 - phi ** 2) * V
        omega = V * (1 + phi) / (1 - phi)
        lam = 2 * np.log(K / DELTA) + np.log(1 + T / ((q + R) * ALPHA))
        bound = (K - 1) * (1 + 4 * (np.sqrt(lam) + np.sqrt(ALPHA)) ** 2 * (q + R) / ((1 - phi) ** 2 * GAP ** 2))
        for policy in ("innov", "lrv", "iid"):
            sub_at, viol = run(phi, policy, S, T)
            for tt, sub in sub_at.items():
                out.append({"phi": phi, "policy": policy, "T": tt, "worlds": S, "sub_pulls_mean": sub.mean(),
                            "sub_pulls_se": sub.std(ddof=1) / np.sqrt(S), "regret_mean": GAP * sub.mean(),
                            "violations": int(viol.sum()) if tt == T else np.nan, "long_run_var": omega + R,
                            "t1_count_bound": bound if (policy == "innov" and tt == T) else np.nan})
            print(f"phi={phi} {policy}: sub pulls {sub_at[T].mean():.0f} viol {viol.sum()}/{S} ({time.time()-t0:.0f}s)", flush=True)
            pd.DataFrame(out).to_csv(RESULTS / "e2b_scaling.csv", index=False)


if __name__ == "__main__":
    main(*(int(x) for x in sys.argv[1:]))
