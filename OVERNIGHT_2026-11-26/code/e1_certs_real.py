"""E1: certificates on the Wikipedia-calibrated worlds, with more worlds, two missing baselines
and the multi-scale mixture certificate (OVERNIGHT_2026-11-26/derivations.md, T2).

Usage (from the repo root):
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
        .venv/bin/python -I OVERNIGHT_2026-11-26/code/e1_certs_real.py --verify
    ... e1_certs_real.py --seeds 200 --jobs 2 [--horizon 730] [--tag _h2920]

World, calibration and the iid / B1'' learners are imported unchanged from
experiments/oct10_evening/code/certificates_real.py, with the same seeds, so worlds 0-99 are the
worlds behind the paper's coverage figure. Gaussian innovations only (the clean-theory cells).

Certificates ("cert"):
    iid      sample means, iid radius with the marginal variance (as in the original script);
    lrv      the same radius with each arm's long-run variance Q_ii / A(1)^2 + r (the obvious
             practitioner repair; no validity proof under adaptive sampling);
    plugin   B1'' scalar nuisance intervals (original);
    ell      the all-direction ellipsoid of the paper's Theorem "Graph-regularized confidence",
             mixing prior = ridge (alpha = 1/N);
    ms       multi-scale mixture: mixing precisions kappa * M0 over a fixed grid of kappa, with
             M0 = Q^{-1} scaled to unit determinant, union bound over the grid.
Model: "known" (true AR(7), Q) or "fitted" (re-estimated from an independent 365-day prefix).
Policies: slate SP-UCB ("sp") and slate successive elimination ("se"). For ell and ms the
elimination rule uses certified contrasts: arm i is dropped when at least k active arms j have
mu_hat_j - mu_hat_i - rad(e_j - e_i) > 0; a component is dropped when at least k active arms j
have mu_hat_j - w'mu_hat - rad(e_j - w) - eps_c > 0 for the uniform weight w on the component.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import eigh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "oct10_evening" / "code"))
import certificates_real as cr  # noqa: E402

RESULTS = HERE.parent / "results"
GRID = 10.0 ** np.arange(-1.0, 6.01, 0.5)  # 15 mixing scales, fixed in advance
DELTA = 0.05


def unit_det(M):
    return M / np.exp(np.linalg.slogdet(M)[1] / M.shape[0])


class Ellipsoids:
    """All-direction radii from the innovation regression state `st` (J = alpha I + G, q)."""

    def __init__(self, st, M0, kind):
        N = st.J.shape[0]
        self.alpha = alpha = st.H[0, 0]
        self.X = X = np.linalg.inv(st.J)
        self.mu_hat = X @ st.q
        self.bias = np.sqrt(alpha * N)  # sqrt(alpha) * B with B = sqrt(N) (means in [0, 1])
        self.kind = kind
        if kind == "ell":
            logdet = np.linalg.slogdet(st.J)[1] - N * np.log(alpha)
            self.gam = np.sqrt(max(logdet, 0.0) + 2 * np.log(1 / DELTA))
        else:
            G = st.J - alpha * np.eye(N)
            lam = np.maximum(eigh(G, M0, eigvals_only=True), 0.0)
            self.gam2 = np.log1p(lam[None, :] / GRID[:, None]).sum(1) + 2 * np.log(len(GRID) / DELTA)
            self.S0 = X - alpha * X @ X       # J^-1 G J^-1
            self.S1 = X @ M0 @ X              # J^-1 M0 J^-1

    def _combine(self, qx, q0=None, q1=None):
        qx = np.maximum(qx, 0.0)
        if self.kind == "ell":
            return (self.gam + self.bias) * np.sqrt(qx)
        stoch2 = self.gam2 * (np.maximum(q0, 0.0)[..., None] + GRID * np.maximum(q1, 0.0)[..., None])
        return np.sqrt(stoch2.min(-1)) + self.bias * np.sqrt(qx)

    def rad(self, V):
        """Radii for the rows of V."""
        qx = np.einsum("ij,jk,ik->i", V, self.X, V)
        if self.kind == "ell":
            return self._combine(qx)
        return self._combine(qx, np.einsum("ij,jk,ik->i", V, self.S0, V), np.einsum("ij,jk,ik->i", V, self.S1, V))

    def rad_pairs(self):
        """rad(e_j - e_i) for all pairs, as an N x N matrix."""
        pq = lambda S: np.diag(S)[:, None] + np.diag(S)[None, :] - 2 * S  # noqa: E731
        if self.kind == "ell":
            return self._combine(pq(self.X))
        return self._combine(pq(self.X), pq(self.S0), pq(self.S1))


def run(task):
    model, cert, policy, k, seed, T = task
    t0 = time.time()
    c = cr.cal()
    mu, labels, coef, E, Q = c["mu"], c["labels"], c["coef"], c["E"], c["Q"]
    N = len(mu)
    C = labels.max() + 1
    members = [np.flatnonzero(labels == j) for j in range(C)]
    eps = np.array([np.ptp(mu[m]) for m in members])
    v_c = np.array([mu[m].max() for m in members])
    rng = np.random.default_rng([cr.SEED, seed])
    Z = cr.simulate(cr.SEED + 1000 * seed, T, "gauss", coef, E, Q)
    Y = mu + Z + cr.R_OBS * rng.standard_normal(Z.shape)
    st, M0 = None, None
    cf, Qf = coef, Q
    if model == "fitted":
        Zp = cr.simulate(cr.SEED + 1000 * seed + 7, cr.PREFIX, "gauss", coef, E, Q)
        Xp = mu + Zp + cr.R_OBS * rng.standard_normal(Zp.shape)
        cf, _, Qf = cr.fit_ar(Xp, cr.P_AR)
    if cert in ("plugin", "ell", "ms"):
        st = cr.InnovationAR(cf, Qf, 1.0 / N)
        M0 = unit_det(np.linalg.inv(Qf))
    sigma2 = c["var_x"] + cr.R_OBS ** 2
    if cert == "lrv":
        lrv = np.diag(Qf) / (1 - cf.sum()) ** 2 + cr.R_OBS ** 2
        lrv_c = np.array([lrv[m].max() for m in members])
    ell = np.log(2 * (N + C) * T * k / DELTA)
    n, s = np.zeros(N), np.zeros(N)
    Nc, Sc = np.zeros(C), np.zeros(C)
    best_k = np.sort(mu)[-k:].sum()
    best = int(np.argmax(mu))
    second = int(np.argsort(-mu)[1])
    active = np.ones(N, bool)
    reg = np.zeros(T)
    ub_days = lb_days = ct_days = 0
    best_out, first_elim = -1, -1
    Wc = np.zeros((C, N))
    for j, m in enumerate(members):
        Wc[j, m] = 1.0 / len(m)
    eye = np.eye(N)
    true_diff = mu[:, None] - mu[None, :]
    for t in range(T):
        el = None
        if cert == "iid":
            rad = np.sqrt(2 * sigma2 * ell / np.maximum(n, 1))
            lo = np.where(n > 0, s / np.maximum(n, 1) - rad, -np.inf)
            hi = np.where(n > 0, s / np.maximum(n, 1) + rad, np.inf)
            pool = np.where(Nc > 0, Sc / np.maximum(Nc, 1) + np.sqrt(2 * sigma2 * ell / np.maximum(Nc, 1)) + eps, np.inf)
        elif cert == "lrv":
            rad = np.sqrt(2 * lrv * ell / np.maximum(n, 1))
            lo = np.where(n > 0, s / np.maximum(n, 1) - rad, -np.inf)
            hi = np.where(n > 0, s / np.maximum(n, 1) + rad, np.inf)
            pool = np.where(Nc > 0, Sc / np.maximum(Nc, 1) + np.sqrt(2 * lrv_c * ell / np.maximum(Nc, 1)) + eps, np.inf)
        elif cert == "plugin":
            lo, hi, pool = cr.plugin_bounds(st, members, eps, DELTA)
        else:
            el = Ellipsoids(st, M0, cert)
            r_arm = el.rad(eye)
            lo, hi = el.mu_hat - r_arm, el.mu_hat + r_arm
            Wi = np.zeros((C, N))  # information-weighted component weights
            for j, m in enumerate(members):
                w = 1.0 / np.maximum(r_arm[m] ** 2, 1e-300)
                Wi[j, m] = w / w.sum()
            pool = np.minimum(Wc @ el.mu_hat + el.rad(Wc), Wi @ el.mu_hat + el.rad(Wi)) + eps
        comp_up = np.array([min(hi[m].max(), pool[j]) for j, m in enumerate(members)])
        ub_days += int((hi < mu - 1e-12).any() or (comp_up < v_c - 1e-12).any())
        lb_days += int((lo > mu + 1e-12).any())
        if policy == "sp":
            score = np.minimum(hi, comp_up[labels])
            chosen = np.argsort(-score + 1e-12 * rng.random(N))[:k]
        else:
            if el is None:
                best_lo = np.sort(lo[active])[-min(k, active.sum())]
                for j, m in enumerate(members):
                    if comp_up[j] < best_lo:
                        active[m] = False
                active &= ~(hi < best_lo)
            else:
                LB = el.mu_hat[:, None] - el.mu_hat[None, :] - el.rad_pairs()   # LB[j, i] on mu_j - mu_i
                ct = (LB > true_diff + 1e-12).any()
                better = (LB > 0) & active[:, None]
                drop = better.sum(0) >= k
                V = (eye[:, None, :] - Wc[None, :, :]).reshape(N * C, N)        # e_j - w_c
                LBc = (el.mu_hat[:, None] - (Wc @ el.mu_hat)[None, :]) - el.rad(V).reshape(N, C) - eps[None, :]
                ct = ct or (LBc > (mu[:, None] - v_c[None, :]) + 1e-12).any()
                ct_days += int(ct)
                dropc = ((LBc > 0) & active[:, None]).sum(0) >= k
                active &= ~drop
                for j, m in enumerate(members):
                    if dropc[j]:
                        active[m] = False
            if active.sum() < k:
                active[np.argsort(-hi)[:k]] = True
            if first_elim < 0 and active.sum() < N:
                first_elim = t
            if not active[best] and best_out < 0:
                best_out = t
            cand = np.flatnonzero(active)
            chosen = cand[np.argsort(n[cand] + 1e-9 * rng.random(len(cand)))[:k]]
        for a in chosen:
            y = Y[t, a]
            n[a] += 1
            s[a] += y
            Nc[labels[a]] += 1
            Sc[labels[a]] += y
            if st is not None:
                st.observe(int(a), y)
        if st is not None:
            st.propagate()
        reg[t] = best_k - mu[chosen].sum()
    cum = np.cumsum(reg)
    # terminal widths
    if cert in ("ell", "ms"):
        el = Ellipsoids(st, M0, cert)
        r_arm = el.rad(eye)
        width = float(np.median(2 * r_arm))
        cw = float(el.rad((eye[best] - eye[second])[None, :])[0])
        mult = float(np.median(r_arm / np.sqrt(np.diag(el.X))))
    elif cert == "plugin":
        lo, hi, _ = cr.plugin_bounds(st, members, eps, DELTA)
        width, cw, mult = float(np.median(hi - lo)), np.nan, np.nan
    else:
        v = sigma2 if cert == "iid" else lrv
        r = np.sqrt(2 * v * ell / np.maximum(n, 1))
        width, cw, mult = float(np.median(2 * r)), float((r[best] + r[second])), np.nan
    return {"model": model, "cert": cert, "policy": policy, "k": k, "seed": seed, "T": T,
            "ub_violation": ub_days > 0, "lb_violation": lb_days > 0, "contrast_violation": ct_days > 0,
            "ub_violation_share": ub_days / T,
            "best_eliminated": (best_out >= 0) if policy == "se" else np.nan, "first_elim_day": first_elim,
            "active_at_end": int(active.sum()), "regret@365": float(cum[364]), "regret@730": float(cum[729]),
            "regret@T": float(cum[-1]), "median_arm_width_end": width, "best_second_halfwidth_end": cw,
            "median_multiplier_end": mult, "min_pulls": int(n.min()), "seconds": round(time.time() - t0, 1)}


CELLS = [("known", "iid"), ("known", "lrv"), ("known", "plugin"), ("known", "ell"), ("known", "ms"),
         ("fitted", "lrv"), ("fitted", "plugin"), ("fitted", "ell"), ("fitted", "ms")]


def verify():
    """Reproduce the original runs.csv on worlds 0-4 for the two unchanged certificates."""
    old = pd.read_csv(ROOT / "experiments" / "oct10_evening" / "results" / "certificates_real" / "runs.csv")
    old = old[old.noise == "gauss"]
    for learner, cert in (("iid", "iid"), ("known", "plugin")):
        for policy in ("sp", "se"):
            for seed in range(5):
                r = run(("known", cert, policy, 5, seed, 730))
                o = old[(old.learner == learner) & (old.policy == policy) & (old.k == 5) & (old.seed == seed)].iloc[0]
                assert abs(r["regret@730"] - o["regret@730"]) < 1e-6, (cert, policy, seed, r["regret@730"], o["regret@730"])
                assert r["ub_violation"] == bool(o["any_violation"])
    print("verify: iid and B1'' cells reproduce experiments/oct10_evening/results/certificates_real/runs.csv on worlds 0-4")


def main(seeds, jobs, T, tag, certs):
    RESULTS.mkdir(parents=True, exist_ok=True)
    cells = [c for c in CELLS if certs is None or c[1] in certs]
    tasks = [(m, c, p, k, s, T) for (m, c) in cells for p in ("sp", "se") for k in (5, 10) for s in range(seeds)]
    print(f"{len(tasks)} runs", flush=True)
    rows, t0 = [], time.time()
    out = RESULTS / f"e1_runs{tag}.csv"
    with ProcessPoolExecutor(jobs) as ex:
        for i, r in enumerate(ex.map(run, tasks, chunksize=4)):
            rows.append(r)
            if (i + 1) % 200 == 0:
                print(f"{i + 1}/{len(tasks)} {time.time() - t0:.0f}s", flush=True)
                pd.DataFrame(rows).to_csv(out, index=False)
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"done {time.time() - t0:.0f}s -> {out}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--horizon", type=int, default=730)
    ap.add_argument("--tag", default="")
    ap.add_argument("--certs", nargs="*", default=None)
    a = ap.parse_args()
    if a.verify:
        verify()
    else:
        main(a.seeds, a.jobs, a.horizon, a.tag, a.certs)
