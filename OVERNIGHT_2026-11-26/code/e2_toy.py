"""E2: the certificates-under-persistence toy with 100 seeds per cell and the missing baselines.

Usage (from the repo root):
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
        .venv/bin/python -I OVERNIGHT_2026-11-26/code/e2_toy.py --verify
    ... e2_toy.py --config independent --seeds 100 --jobs 2

World and the existing certificates are imported unchanged from
experiments/simulations/certificates_under_persistence/code/coverage.py (20 arms in 4 components,
AR(1), Var(z) = 1, sensor sd 0.1, shuffled arm order, the same seeds, so seeds 0-19 are the
worlds of coverage_runs_plugin.csv).

Policies:
    sp_iid, sp_st1 (B1', independent shocks only), sp_st2 (B1'')   as in coverage.py;
    sp_lrv   SP-UCB with the iid radius inflated to the long-run variance V(1+phi)/(1-phi) + r;
    sp_ms    SP-UCB with the multi-scale mixture certificate (derivations.md, T2);
    sw_ucb   sliding-window UCB (Garivier and Moulines 2011), window 200;
    d_ucb    discounted UCB (same paper), gamma = 0.995;
    kts      posterior sampling of the long-run means from the innovation regression
             (Gaussian prior with precision alpha = 1/N): a Kalman-filter Thompson sampler;
    se_iid, se_st2 as in coverage.py; se_lrv; se_ms (certified-contrast elimination).
Measures: mean regret; current-field loss sum_t (max_i Y_ti - Y_ta) on the noisy field; whether
any upper bound fell below its target (the original violation measure) and whether any lower
bound rose above its arm's mean; for elimination, whether the best arm was dropped.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "experiments" / "simulations" / "certificates_under_persistence" / "code"))
import coverage as cv  # noqa: E402
from e1_certs_real import Ellipsoids, unit_det  # noqa: E402

RESULTS = HERE.parent / "results"
N, COMP, EPS, DELTA = cv.N, cv.COMP, cv.EPS, 0.05
SW_WINDOW, D_GAMMA = 200, 0.995
SP = ("sp_iid", "sp_lrv", "sp_st1", "sp_st2", "sp_ms")
OTHER = ("sw_ucb", "d_ucb", "kts")
SE = ("se_iid", "se_lrv", "se_st2", "se_ms")


def run(task):
    config, phi, seed, policy, T, batch = task
    t0 = time.time()
    mu, labels, C, q, Y = cv.world(cv.SEED + seed, phi, config, T, shuffle=True)
    rng = np.random.default_rng([cv.SEED, seed, 7])
    vstar, best = mu.max(), int(np.argmax(mu))
    v_c = np.array([mu[labels == c].max() for c in range(COMP)])
    members = [np.flatnonzero(labels == c) for c in range(COMP)]
    Wc = np.zeros((COMP, N))
    for c, m in enumerate(members):
        Wc[c, m] = 1.0 / len(m)
    eye = np.eye(N)
    sigma2 = 1.0 + cv.R_OBS ** 2
    lrv = (1 + phi) / (1 - phi) + cv.R_OBS ** 2
    ell = np.log(2 * (N + COMP) * T / DELTA)
    needs_filter = policy in ("sp_st1", "sp_st2", "sp_ms", "kts", "se_st2", "se_ms")
    st = cv.InnovationRegression(phi, q * C, C, alpha=1.0 / N) if needs_filter else None
    M0 = unit_det(np.linalg.inv(C)) if policy.endswith("_ms") else None
    n, s = np.zeros(N), np.zeros(N)
    Nc, Sc = np.zeros(COMP), np.zeros(COMP)
    active = np.ones(N, bool)
    buf_a, buf_y = np.zeros(SW_WINDOW, int), np.zeros(SW_WINDOW)
    nw, sw = np.zeros(N), np.zeros(N)
    nd, sd = np.zeros(N), np.zeros(N)
    reg, cur, fixed = np.zeros(T), 0.0, 0.0
    ub_rounds = lb_rounds = 0
    best_out = -1
    a = 0
    is_se = policy.startswith("se_")
    for t in range(T):
        decide = t % batch == 0
        lo = hi = pool = None
        if policy in ("sp_iid", "sp_lrv", "se_iid", "se_lrv"):
            var = sigma2 if policy.endswith("iid") else lrv
            rad = np.sqrt(2 * var * ell / np.maximum(n, 1))
            est = s / np.maximum(n, 1)
            lo = np.where(n > 0, est - rad, -np.inf)
            hi = np.where(n > 0, est + rad, np.inf)
            pool = np.where(Nc > 0, Sc / np.maximum(Nc, 1) + np.sqrt(2 * var * ell / np.maximum(Nc, 1)) + EPS, np.inf)
        elif policy == "sp_st1":
            lo, hi, pool = cv.scalar_bounds(st, members, DELTA)
        elif policy in ("sp_st2", "se_st2"):
            lo, hi, pool = cv.plugin_bounds(st, members, DELTA)
        elif policy in ("sp_ms", "se_ms"):
            el = Ellipsoids(st, M0, "ms")
            r_arm = el.rad(eye)
            lo, hi = el.mu_hat - r_arm, el.mu_hat + r_arm
            Wi = np.zeros((COMP, N))
            for c, m in enumerate(members):
                w = 1.0 / np.maximum(r_arm[m] ** 2, 1e-300)
                Wi[c, m] = w / w.sum()
            pool = np.minimum(Wc @ el.mu_hat + el.rad(Wc), Wi @ el.mu_hat + el.rad(Wi)) + EPS
        if hi is not None:
            comp_up = np.array([min(hi[m].max(), pool[c]) for c, m in enumerate(members)])
            ub_rounds += int((hi < mu - 1e-12).any() or (comp_up < v_c - 1e-12).any())
            lb_rounds += int((lo > mu + 1e-12).any())
        if decide:
            if policy.startswith("sp_"):
                if policy in ("sp_iid", "sp_lrv") and t < COMP * batch:
                    a = int(members[t // batch][0])       # as coverage.py: one pull per component first
                else:
                    c = int(np.argmax(comp_up))
                    a = int(members[c][np.argmax(hi[members[c]])])
            elif policy == "sw_ucb":
                idx = np.where(nw > 0, sw / np.maximum(nw, 1) + np.sqrt(2 * sigma2 * np.log(min(t + 1, SW_WINDOW)) / np.maximum(nw, 1)), np.inf)
                a = int(np.argmax(idx + 1e-9 * rng.random(N)))
            elif policy == "d_ucb":
                tot = max(nd.sum(), 1.0 + 1e-9)
                idx = np.where(nd > 1e-12, sd / np.maximum(nd, 1e-12) + np.sqrt(2 * sigma2 * np.log(tot) / np.maximum(nd, 1e-12)), np.inf)
                a = int(np.argmax(idx + 1e-9 * rng.random(N)))
            elif policy == "kts":
                Lc = np.linalg.cholesky(st.J)
                mu_hat = np.linalg.solve(Lc.T, np.linalg.solve(Lc, st.q))
                a = int(np.argmax(mu_hat + np.linalg.solve(Lc.T, rng.standard_normal(N))))
            else:  # elimination
                if policy == "se_ms":
                    LB = el.mu_hat[:, None] - el.mu_hat[None, :] - el.rad_pairs()
                    drop = ((LB > 0) & active[:, None]).any(0)
                    V = (eye[:, None, :] - Wc[None, :, :]).reshape(N * COMP, N)
                    LBc = (el.mu_hat[:, None] - (Wc @ el.mu_hat)[None, :]) - el.rad(V).reshape(N, COMP) - EPS
                    dropc = ((LBc > 0) & active[:, None]).any(0)
                    active &= ~drop
                    for c, m in enumerate(members):
                        if dropc[c]:
                            active[m] = False
                else:
                    best_lo = lo[active].max()
                    for c, m in enumerate(members):
                        if min(hi[m].max(), pool[c]) < best_lo:
                            active[m] = False
                    active &= ~(hi < best_lo)
                if not active.any():
                    active[int(np.argmax(hi))] = True
                if not active[best] and best_out < 0:
                    best_out = t
                cand = np.flatnonzero(active)
                a = int(cand[np.argmin(n[cand])])
        y = Y[t, a]
        n[a] += 1
        s[a] += y
        Nc[labels[a]] += 1
        Sc[labels[a]] += y
        if policy == "sw_ucb":
            j = t % SW_WINDOW
            if t >= SW_WINDOW:
                nw[buf_a[j]] -= 1
                sw[buf_a[j]] -= buf_y[j]
            buf_a[j], buf_y[j] = a, y
            nw[a] += 1
            sw[a] += y
        elif policy == "d_ucb":
            nd *= D_GAMMA
            sd *= D_GAMMA
            nd[a] += 1
            sd[a] += y
        if st is not None:
            st.observe(a, y)
        reg[t] = vstar - mu[a]
        cur += Y[t].max() - y
        fixed += Y[t, best] - y
    return {"config": config, "phi": phi, "seed": seed, "policy": policy, "batch": batch, "T": T,
            "regret": float(reg.sum()), "regret_last_1000": float(reg[-1000:].sum()), "current_field_loss": cur,
            "fixed_arm_regret": fixed, "ub_violation": ub_rounds > 0, "lb_violation": lb_rounds > 0,
            "ub_violation_share": ub_rounds / T, "lb_violation_share": lb_rounds / T,
            "best_eliminated": (best_out >= 0) if is_se else np.nan, "active_at_end": int(active.sum()),
            "best_arm_share_last_1000": float((reg[-1000:] == 0).mean()), "seconds": round(time.time() - t0, 1)}


def verify():
    """Reproduce coverage_runs_plugin.csv on two seeds for the unchanged policies."""
    old = pd.read_csv(ROOT / "experiments" / "simulations" / "certificates_under_persistence" / "results" / "coverage_runs_plugin.csv")
    names = {"sp_iid": "sp_ucb_iid", "sp_st2": "sp_ucb_st2", "se_iid": "se_iid", "se_st2": "se_st2"}
    for pol, oldname in names.items():
        for config, phi, batch, seed in (("correlated", 0.9, 25, 0), ("independent", 0.5, 1, 1)):
            r = run((config, phi, seed, pol, 5000, batch))
            o = old[(old.config == config) & (old.phi == phi) & (old.batch == batch) & (old.seed == seed) & (old.policy == oldname)].iloc[0]
            assert abs(r["regret"] - o["regret"]) < 1e-6, (pol, config, r["regret"], o["regret"])
    print("verify: sp_iid, sp_st2, se_iid, se_st2 reproduce coverage_runs_plugin.csv on the checked worlds")


def main(config, seeds, jobs, T, phis):
    RESULTS.mkdir(parents=True, exist_ok=True)
    pols = [p for p in SP + OTHER + SE if not (p == "sp_st1" and config == "correlated")]
    tasks = [(config, phi, sd_, p, T, b) for phi in phis for b in (1, 25) for p in pols for sd_ in range(seeds)]
    print(f"{len(tasks)} runs", flush=True)
    rows, t0 = [], time.time()
    out = RESULTS / f"e2_runs_{config}.csv"
    with ProcessPoolExecutor(jobs) as ex:
        for i, r in enumerate(ex.map(run, tasks, chunksize=4)):
            rows.append(r)
            if (i + 1) % 400 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
                pd.DataFrame(rows).to_csv(out, index=False)
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"done {time.time() - t0:.0f}s -> {out}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--config", default="independent")
    ap.add_argument("--seeds", type=int, default=100)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--horizon", type=int, default=5000)
    ap.add_argument("--phis", type=float, nargs="*", default=[0.0, 0.5, 0.9, 0.97])
    a = ap.parse_args()
    if a.verify:
        verify()
    else:
        main(a.config, a.seeds, a.jobs, a.horizon, a.phis)
