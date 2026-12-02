"""Experiment (2026-12-01): Predictable Residual-Steering Contrast Certificates (Proposition C.2).

Tests removing the sqrt(N) all-direction penalty under correlated shocks via predictable
scalar-martingale contrast tracking (Sherman-Morrison O(D*k) updates):
  1. 20-arm correlated-shocks AR(1) toy (seeds 0..19, matching coverage_runs_plugin.csv):
     compares SP-UCB with Predictable Contrast (`pred`) against B1'' (`plugin`) and Multi-Scale (`ms`).
  2. 30-article Wikipedia-calibrated AR(7) world (200 seeds 0..199, slate k=5, T=730 / 1460 / 2920):
     evaluates terminal best-vs-second contrast half-width, SE multiplier (breaking the
     sqrt(chi^2_{30, 0.95}) = 6.62 all-direction ellipsoid floor), and certified top-two separation
     for standalone `pred` and intersected `ms_pred` (delta/2 + delta/2).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import warnings
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
warnings.filterwarnings("ignore", category=RuntimeWarning)

import numpy as np
from scipy.linalg import eigh

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "OVERNIGHT_2026-11-26" / "code"))
sys.path.insert(0, str(ROOT / "experiments" / "oct10_evening" / "code"))
sys.path.insert(0, str(ROOT / "experiments" / "simulations" / "certificates_under_persistence" / "code"))

import coverage as cv  # noqa: E402
import certificates_real as cr  # noqa: E402
from e1_certs_real import unit_det  # noqa: E402

KAPPAS = 10.0 ** np.arange(-0.5, 4.01, 0.75)  # 7 scales
MS_GRID = 10.0 ** np.arange(-1.0, 6.01, 0.5)  # 15 scales


class FastPredictableTracker:
    """Sherman-Morrison O(D*k + D*N) predictable scalar-martingale certificate tracker."""

    def __init__(self, V_targets: np.ndarray, delta: float, lam: float = 1.0,
                 comp_masks: np.ndarray | None = None, comp_eps: np.ndarray | None = None):
        self.V = np.asarray(V_targets, dtype=float)
        self.D, self.N = self.V.shape
        self.vv = np.sum(self.V ** 2, axis=1)
        self.V_unit = self.V / self.vv[:, None]
        self.s = np.zeros((self.D, self.N))
        self.V_quad = np.zeros(self.D)
        self.Y_sum = np.zeros(self.D)
        self.lam = lam
        self.two_log = 2.0 * np.log(len(KAPPAS) * self.D / delta)
        self.comp_masks = comp_masks
        self.comp_eps = comp_eps

    def update_1d(self, u: np.ndarray, R_val: float):
        uv = self.V @ u
        uv_norm = uv / self.vv
        u_norm2 = float(u @ u)
        uperp_norm2 = np.maximum(u_norm2 - uv * uv_norm, 0.0)
        tau = np.sum(self.s * self.V_unit, axis=1)
        ue = (self.s @ u) - tau * uv
        if self.comp_masks is not None:
            is_c = self.comp_eps > 0
            if np.any(is_c):
                u_out = (~self.comp_masks[is_c]) * u[None, :]
                uperp_norm2[is_c] = np.sum(u_out ** 2, axis=1)
                ue[is_c] = np.sum(self.s[is_c] * u_out, axis=1)
                uv_norm[is_c] = np.sum(self.comp_masks[is_c] * u[None, :], axis=1)
        w = (uv_norm - self.lam * ue) / (1.0 + self.lam * uperp_norm2)
        self.s += w[:, None] * u[None, :]
        self.V_quad += w * w
        self.Y_sum += w * R_val

    def update_slate(self, U: np.ndarray, R_vec: np.ndarray):
        k = U.shape[0]
        M = np.linalg.inv(np.eye(k) + self.lam * (U @ U.T))
        q = self.V @ U.T
        Mq = q @ M
        qMq = np.sum(q * Mq, axis=1)
        denom = np.maximum(self.vv - self.lam * qMq, 1e-12)
        tau = np.sum(self.s * self.V_unit, axis=1)
        Ue = (self.s @ U.T) - tau[:, None] * q
        rhs = (q / self.vv[:, None]) - self.lam * Ue
        Mrhs = rhs @ M
        qMrhs = np.sum(q * Mrhs, axis=1)
        w = Mrhs + (self.lam * qMrhs / denom)[:, None] * Mq
        self.s += w @ U
        self.V_quad += np.sum(w * w, axis=1)
        self.Y_sum += w @ R_vec

    def bounds(self):
        lo = np.full(self.D, -np.inf)
        hi = np.full(self.D, np.inf)
        vq = self.V_quad[:, None]
        b = np.sqrt((vq + KAPPAS[None, :]) * (np.log1p(vq / KAPPAS[None, :]) + self.two_log)).min(axis=1)

        is_c = (self.comp_eps > 0) if self.comp_masks is not None else np.zeros(self.D, bool)
        reg_rows = ~is_c
        if np.any(reg_rows):
            tau = np.sum(self.s[reg_rows] * self.V_unit[reg_rows], axis=1)
            pos = tau > 1e-6
            idx = np.flatnonzero(reg_rows)[pos]
            if len(idx) > 0:
                tp = tau[pos]
                rem = self.s[idx] - tp[:, None] * self.V[idx]
                mid_rem = 0.5 * np.sum(rem, axis=1)
                half_rem = 0.5 * np.sum(np.abs(rem), axis=1)
                center = (self.Y_sum[idx] - mid_rem) / tp
                rad = (b[idx] + half_rem) / tp
                lo[idx] = center - rad
                hi[idx] = center + rad

        if np.any(is_c):
            c_idx = np.flatnonzero(is_c)
            masks = self.comp_masks[c_idx]
            s_c = self.s[c_idx]
            tau_c = np.sum(s_c * masks, axis=1)
            pos = tau_c > 1e-6
            idx = c_idx[pos]
            if len(idx) > 0:
                tc = tau_c[pos]
                sc_pos = self.s[idx]
                m_pos = self.comp_masks[idx]
                eps_pos = self.comp_eps[idx]
                in_l1 = np.sum(np.abs(sc_pos * m_pos), axis=1)
                s_out = sc_pos * (~m_pos)
                mid_out = 0.5 * np.sum(s_out, axis=1)
                half_out = 0.5 * np.sum(np.abs(s_out), axis=1)
                theta_hi = (self.Y_sum[idx] - mid_out + b[idx] + half_out + 0.5 * eps_pos * in_l1) / tc
                hi[idx] = theta_hi + 0.5 * eps_pos
        return lo, hi

    def bounds_dual(self, two_log_a: float, two_log_b: float):
        """Simultaneously compute bounds at two confidence levels sharing state & L1 residuals."""
        lo_a = np.full(self.D, -np.inf)
        hi_a = np.full(self.D, np.inf)
        lo_b = np.full(self.D, -np.inf)
        hi_b = np.full(self.D, np.inf)
        vq = self.V_quad[:, None]
        vp = vq + KAPPAS[None, :]
        lg = np.log1p(vq / KAPPAS[None, :])
        ba = np.sqrt(vp * (lg + two_log_a)).min(axis=1)
        bb = np.sqrt(vp * (lg + two_log_b)).min(axis=1)

        tau = np.sum(self.s * self.V_unit, axis=1)
        pos = tau > 1e-6
        if np.any(pos):
            tp = tau[pos]
            rem = self.s[pos] - tp[:, None] * self.V[pos]
            mid_rem = 0.5 * np.sum(rem, axis=1)
            half_rem = 0.5 * np.sum(np.abs(rem), axis=1)
            center = (self.Y_sum[pos] - mid_rem) / tp
            rad_a = (ba[pos] + half_rem) / tp
            rad_b = (bb[pos] + half_rem) / tp
            lo_a[pos] = center - rad_a
            hi_a[pos] = center + rad_a
            lo_b[pos] = center - rad_b
            hi_b[pos] = center + rad_b
        return lo_a, hi_a, lo_b, hi_b


def run_toy_correlated(seeds: int = 20):
    N, COMP, EPS, DELTA = cv.N, cv.COMP, cv.EPS, 0.05
    out = []
    for batch in (1, 25):
        for phi in (0.0, 0.5, 0.9, 0.97):
            regs, ub_v, lb_v = [], 0, 0
            for seed in range(seeds):
                mu, labels, C, q, Y = cv.world(cv.SEED + seed, phi, "correlated", 5000, shuffle=True)
                vstar = mu.max()
                v_c = np.array([mu[labels == c].max() for c in range(COMP)])
                members = [np.flatnonzero(labels == c) for c in range(COMP)]
                Wc = np.zeros((COMP, N))
                c_masks = np.zeros((N + COMP, N), bool)
                c_eps = np.zeros(N + COMP)
                for c, m in enumerate(members):
                    Wc[c, m] = 1.0 / len(m)
                    c_masks[N + c, m] = True
                    c_eps[N + c] = EPS
                V_targets = np.vstack([np.eye(N), Wc])
                st = cv.InnovationRegression(phi, q * C, C, alpha=1.0 / N)
                tr = FastPredictableTracker(V_targets, delta=DELTA, lam=1.0, comp_masks=c_masks, comp_eps=c_eps)
                reg = 0.0
                ub_bad = lb_bad = False
                a = 0
                rng = np.random.default_rng([cv.SEED, seed, 99])
                for t in range(5000):
                    lo_all, hi_all = tr.bounds()
                    lo, hi = lo_all[:N], hi_all[:N]
                    pool = hi_all[N:]
                    comp_up = np.array([min(hi[m].max(), pool[c]) for c, m in enumerate(members)])
                    if (hi < mu - 1e-12).any() or (comp_up < v_c - 1e-12).any():
                        ub_bad = True
                    if (lo > mu + 1e-12).any():
                        lb_bad = True
                    if t % batch == 0:
                        if t < COMP * batch:
                            a = int(members[t // batch][0])
                        else:
                            c = int(np.argmax(comp_up + 1e-12 * rng.random(COMP)))
                            m = members[c]
                            a = int(m[np.argmax(hi[m] + 1e-12 * rng.random(len(m)))])
                    y = Y[t, a]
                    v_obs = np.eye(N)[a] + st.D[a]
                    d_obs = st.P[a, a] + cv.R_OBS ** 2
                    u_obs = v_obs / np.sqrt(d_obs)
                    R_obs = (y - st.g[a]) / np.sqrt(d_obs)
                    st.observe(a, y)
                    tr.update_1d(u_obs, R_obs)
                    reg += vstar - mu[a]
                regs.append(reg)
                ub_v += int(ub_bad)
                lb_v += int(lb_bad)
            arr = np.array(regs)
            row = {"batch": batch, "phi": phi, "seeds": seeds,
                   "regret_mean": round(float(arr.mean()), 1),
                   "regret_ci95": round(float(1.96 * arr.std() / np.sqrt(seeds)), 1),
                   "ub_viol": ub_v, "lb_viol": lb_v}
            out.append(row)
            print(f"[Toy] b={batch:2d} phi={phi:4.2f}: regret={row['regret_mean']:6.1f} +- {row['regret_ci95']:4.1f} | viol={ub_v + lb_v}/{seeds}", flush=True)
    return out


def _build_wiki_ctx():
    c = cr.cal()
    mu, labels, coef, E, Q = c["mu"], c["labels"], c["coef"], c["E"], c["Q"]
    N = len(mu)
    C = labels.max() + 1
    members = [np.flatnonzero(labels == j) for j in range(C)]
    eps = np.array([np.ptp(mu[m]) for m in members])
    v_c = np.array([mu[m].max() for m in members])
    Wc = np.zeros((C, N))
    for j, m in enumerate(members):
        Wc[j, m] = 1.0 / len(m)
    best = int(np.argmax(mu))
    second = int(np.argsort(-mu)[1])
    best_k = float(np.sort(mu)[-5:].sum())
    v_top2 = np.zeros(N)
    v_top2[best] = 1.0
    v_top2[second] = -1.0
    eye = np.eye(N)

    pairs, pair_idx = [], {}
    for j in range(N):
        for i in range(j + 1, N):
            vec = np.zeros(N)
            vec[j] = 1.0
            vec[i] = -1.0
            pair_idx[(j, i)] = len(pairs)
            pairs.append(vec)
    pairs_arr = np.array(pairs)
    top2_pidx = N + C + pair_idx[(min(best, second), max(best, second))]
    V_471 = np.vstack([eye, Wc, pairs_arr])
    pair_truth = pairs_arr @ mu

    return {
        "mu": mu, "labels": labels, "coef": coef, "E": E, "Q": Q,
        "N": N, "C": C, "members": members, "eps": eps, "v_c": v_c,
        "Wc": Wc, "best": best, "second": second, "best_k": best_k,
        "v_top2": v_top2, "eye": eye, "top2_pidx": top2_pidx,
        "V_471": V_471, "pair_truth": pair_truth,
    }


def _run_single_wiki_seed(ctx, model: str, seed: int):
    mu, labels, coef, E, Q = ctx["mu"], ctx["labels"], ctx["coef"], ctx["E"], ctx["Q"]
    N, C, members, eps, v_c = ctx["N"], ctx["C"], ctx["members"], ctx["eps"], ctx["v_c"]
    Wc, best, second, best_k = ctx["Wc"], ctx["best"], ctx["second"], ctx["best_k"]
    v_top2, eye, top2_pidx = ctx["v_top2"], ctx["eye"], ctx["top2_pidx"]
    V_471, pair_truth = ctx["V_471"], ctx["pair_truth"]

    T_max = 2920
    checkpoints = (730, 1460, 2920)
    rng = np.random.default_rng([cr.SEED, seed])
    Z = cr.simulate(cr.SEED + 1000 * seed, T_max, "gauss", coef, E, Q)
    Y = mu + Z + cr.R_OBS * rng.standard_normal(Z.shape)
    cf, Qf = coef, Q
    if model == "fitted":
        Zp = cr.simulate(cr.SEED + 1000 * seed + 7, cr.PREFIX, "gauss", coef, E, Q)
        Xp = mu + Zp + cr.R_OBS * rng.standard_normal(Zp.shape)
        cf, _, Qf = cr.fit_ar(Xp, cr.P_AR)
    st = cr.InnovationAR(cf, Qf, 1.0 / N)
    M0 = unit_det(np.linalg.inv(Qf))

    tr = FastPredictableTracker(V_471, delta=0.05, lam=1.0)
    two_log_half = 2.0 * np.log(len(KAPPAS) * V_471.shape[0] / 0.025)
    two_log_full = 2.0 * np.log(len(KAPPAS) * V_471.shape[0] / 0.05)
    ms_const_half = 2.0 * np.log(len(MS_GRID) / 0.025)
    ms_const_full = 2.0 * np.log(len(MS_GRID) / 0.05)

    reg = 0.0
    bad_pred5 = bad_comb = bad_pred5_pairs = False
    first_sep_pred5 = first_sep_comb = first_sep_ms5 = -1
    cp_out = {}

    for t in range(T_max):
        X = np.linalg.inv(st.J)
        G = st.J - (1.0 / N) * eye
        lam = np.maximum(eigh(G, M0, eigvals_only=True), 0.0)
        logdet_sum = np.log1p(lam[None, :] / MS_GRID[:, None]).sum(1)
        S0 = X - (1.0 / N) * (X @ X)
        S1 = X @ M0 @ X
        mu_hat = X @ st.q

        gam2_half = logdet_sum + ms_const_half
        gam2_full = logdet_sum + ms_const_full
        qx_arm = np.maximum(np.diag(X), 0.0)
        q0_arm = np.maximum(np.diag(S0), 0.0)
        q1_arm = np.maximum(np.diag(S1), 0.0)
        r_ms_half = np.sqrt((gam2_half * (q0_arm[:, None] + MS_GRID * q1_arm[:, None])).min(-1)) + np.sqrt(qx_arm)
        lo_ms, hi_ms = mu_hat - r_ms_half, mu_hat + r_ms_half

        qx_c = np.maximum(np.einsum("ij,jk,ik->i", Wc, X, Wc), 0.0)
        q0_c = np.maximum(np.einsum("ij,jk,ik->i", Wc, S0, Wc), 0.0)
        q1_c = np.maximum(np.einsum("ij,jk,ik->i", Wc, S1, Wc), 0.0)
        rc_ms_half = np.sqrt((gam2_half * (q0_c[:, None] + MS_GRID * q1_c[:, None])).min(-1)) + np.sqrt(qx_c)
        pool_ms = Wc @ mu_hat + rc_ms_half + eps

        lo_ph, hi_ph, lo_pf, hi_pf = tr.bounds_dual(two_log_half, two_log_full)

        lo = np.maximum(lo_ms, lo_ph[:N])
        hi = np.minimum(hi_ms, hi_ph[:N])
        pool = np.minimum(pool_ms, hi_ph[N:N + C] + eps)
        comp_up = np.array([min(hi[m].max(), pool[j]) for j, m in enumerate(members)])

        if (hi < mu - 1e-12).any() or (comp_up < v_c - 1e-12).any() or (lo > mu + 1e-12).any():
            bad_comb = True
        comp_pf = np.array([min(hi_pf[m].max(), hi_pf[N + j] + eps[j]) for j, m in enumerate(members)])
        if (hi_pf[:N] < mu - 1e-12).any() or (comp_pf < v_c - 1e-12).any() or (lo_pf[:N] > mu + 1e-12).any():
            bad_pred5 = True
        if (hi_pf[N + C:] < pair_truth - 1e-12).any() or (lo_pf[N + C:] > pair_truth + 1e-12).any():
            bad_pred5_pairs = True

        q0_top2 = max(float(v_top2 @ S0 @ v_top2), 0.0)
        q1_top2 = max(float(v_top2 @ S1 @ v_top2), 0.0)
        qx_top2 = max(float(v_top2 @ X @ v_top2), 0.0)
        hw_ms_half_t = float(np.sqrt((gam2_half * (q0_top2 + MS_GRID * q1_top2)).min()) + np.sqrt(qx_top2))
        hw_ms_full_t = float(np.sqrt((gam2_full * (q0_top2 + MS_GRID * q1_top2)).min()) + np.sqrt(qx_top2))
        diff_hat = float(mu_hat[best] - mu_hat[second])

        lb_pf = float(lo_pf[top2_pidx] if best < second else -hi_pf[top2_pidx])
        if lb_pf > 0 and first_sep_pred5 < 0:
            first_sep_pred5 = t + 1
        if diff_hat - hw_ms_full_t > 0 and first_sep_ms5 < 0:
            first_sep_ms5 = t + 1
        lb_ms_t = diff_hat - hw_ms_half_t
        lb_ph_t = float(lo_ph[top2_pidx] if best < second else -hi_ph[top2_pidx])
        if max(lb_ms_t, lb_ph_t) > 0 and first_sep_comb < 0:
            first_sep_comb = t + 1
        ub_ms_t = diff_hat + hw_ms_half_t
        ub_ph_t = float(hi_ph[top2_pidx] if best < second else -lo_ph[top2_pidx])
        true_top2 = float(mu[best] - mu[second])
        if max(lb_ms_t, lb_ph_t) > true_top2 + 1e-12 or min(ub_ms_t, ub_ph_t) < true_top2 - 1e-12:
            bad_comb = True

        score = np.minimum(hi, comp_up[labels])
        chosen = np.argsort(-score + 1e-12 * rng.random(N))[:5]
        u_rows, r_rows = [], []
        for a in chosen:
            u_row = (eye[a] + st.D[a]) / np.sqrt(st.P[a, a] + cr.R_OBS ** 2)
            r_val = (Y[t, a] - st.g[a]) / np.sqrt(st.P[a, a] + cr.R_OBS ** 2)
            u_rows.append(u_row)
            r_rows.append(r_val)
            st.observe(int(a), Y[t, a])
        st.propagate()
        tr.update_slate(np.array(u_rows), np.array(r_rows))
        reg += best_k - float(mu[chosen].sum())

        if (t + 1) in checkpoints:
            X = np.linalg.inv(st.J)
            G = st.J - (1.0 / N) * eye
            lam = np.maximum(eigh(G, M0, eigvals_only=True), 0.0)
            logdet_sum = np.log1p(lam[None, :] / MS_GRID[:, None]).sum(1)
            S0 = X - (1.0 / N) * (X @ X)
            S1 = X @ M0 @ X
            mu_hat = X @ st.q
            se_top2 = float(np.sqrt(max(v_top2 @ X @ v_top2, 1e-18)))
            q0_t2 = max(float(v_top2 @ S0 @ v_top2), 0.0)
            q1_t2 = max(float(v_top2 @ S1 @ v_top2), 0.0)
            gam2_full = logdet_sum + ms_const_full
            gam2_h = logdet_sum + ms_const_half
            hw_ms5 = float(np.sqrt((gam2_full * (q0_t2 + MS_GRID * q1_t2)).min()) + se_top2)
            hw_msh = float(np.sqrt((gam2_h * (q0_t2 + MS_GRID * q1_t2)).min()) + se_top2)
            lo_ph2, hi_ph2, lo_pf2, hi_pf2 = tr.bounds_dual(two_log_half, two_log_full)
            hw_p5 = float(0.5 * (hi_pf2[top2_pidx] - lo_pf2[top2_pidx]))
            d_hat = float(mu_hat[best] - mu_hat[second])
            lo_c = max(d_hat - hw_msh, float(lo_ph2[top2_pidx] if best < second else -hi_ph2[top2_pidx]))
            hi_c = min(d_hat + hw_msh, float(hi_ph2[top2_pidx] if best < second else -lo_ph2[top2_pidx]))
            hw_cb = 0.5 * (hi_c - lo_c)
            cp_out[str(t + 1)] = {
                "reg": reg, "hw_ms": hw_ms5, "hw_pred5": hw_p5, "hw_comb": hw_cb,
                "mult_ms": hw_ms5 / se_top2, "mult_pred5": hw_p5 / se_top2,
                "sep_ms": float(d_hat - hw_ms5 > 0),
                "sep_pred5": float((lo_pf2[top2_pidx] if best < second else -hi_pf2[top2_pidx]) > 0),
                "sep_comb": float(lo_c > 0),
                "viol_pred_so_far": int(bad_pred5 or bad_pred5_pairs),
                "viol_comb_so_far": int(bad_comb),
            }

    return {
        "seed": seed,
        "cp": cp_out,
        "sep_day_pred5": first_sep_pred5 if first_sep_pred5 > 0 else T_max + 1,
        "sep_day_comb": first_sep_comb if first_sep_comb > 0 else T_max + 1,
        "sep_day_ms5": first_sep_ms5 if first_sep_ms5 > 0 else T_max + 1,
        "bad_pred5": int(bad_pred5 or bad_pred5_pairs),
        "bad_comb": int(bad_comb),
    }


def run_wiki_shard(model: str, seeds: int, shard_idx: int, num_shards: int, out_file: str):
    ctx = _build_wiki_ctx()
    res = [_run_single_wiki_seed(ctx, model, s) for s in range(shard_idx, seeds, num_shards)]
    Path(out_file).write_text(json.dumps(res))


def run_wiki_horizons(seeds: int = 200, jobs: int = 8):
    checkpoints = (730, 1460, 2920)
    out = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for model in ("known", "fitted"):
            t_m = time.time()
            if jobs <= 1:
                ctx = _build_wiki_ctx()
                results = [_run_single_wiki_seed(ctx, model, s) for s in range(seeds)]
            else:
                procs = []
                shard_files = []
                env = os.environ.copy()
                env["OPENBLAS_NUM_THREADS"] = "1"
                env["OMP_NUM_THREADS"] = "1"
                for sh in range(jobs):
                    sf = os.path.join(tmpdir, f"{model}_shard_{sh}.json")
                    shard_files.append(sf)
                    cmd = [
                        sys.executable, "-I", str(Path(__file__).resolve()),
                        "--worker-model", model,
                        "--wiki-seeds", str(seeds),
                        "--shard-idx", str(sh),
                        "--num-shards", str(jobs),
                        "--shard-out", sf,
                    ]
                    procs.append(subprocess.Popen(cmd, env=env))
                for p in procs:
                    rc = p.wait()
                    if rc != 0:
                        raise RuntimeError(f"Worker exited with code {rc}")
                results = []
                for sf in shard_files:
                    results.extend(json.loads(Path(sf).read_text()))

            results.sort(key=lambda x: x["seed"])
            print(f"  [{model}] {len(results)}/{seeds} worlds completed in {time.time() - t_m:.1f}s", flush=True)

            if seeds >= 20:
                r20 = results[:20]
                reg20 = np.mean([x["cp"]["730"]["reg"] for x in r20])
                print(f"  [{model}] 20-seed check T=730 regret={reg20:.1f}", flush=True)

            sep_days_pred5 = [x["sep_day_pred5"] for x in results]
            sep_days_comb = [x["sep_day_comb"] for x in results]
            sep_days_ms5 = [x["sep_day_ms5"] for x in results]

            for cp in checkpoints:
                cps = str(cp)
                regs = [x["cp"][cps]["reg"] for x in results]
                hw_ms = [x["cp"][cps]["hw_ms"] for x in results]
                hw_pred = [x["cp"][cps]["hw_pred5"] for x in results]
                hw_comb = [x["cp"][cps]["hw_comb"] for x in results]
                mult_ms = [x["cp"][cps]["mult_ms"] for x in results]
                mult_pred = [x["cp"][cps]["mult_pred5"] for x in results]
                sep_ms = [x["cp"][cps]["sep_ms"] for x in results]
                sep_pred = [x["cp"][cps]["sep_pred5"] for x in results]
                sep_comb = [x["cp"][cps]["sep_comb"] for x in results]
                v_pred_cp = int(sum(x["cp"][cps]["viol_pred_so_far"] for x in results))
                v_comb_cp = int(sum(x["cp"][cps]["viol_comb_so_far"] for x in results))
                row = {
                    "model": model, "horizon": cp, "seeds": seeds,
                    "regret_mean": round(float(np.mean(regs)), 1),
                    "regret_se": round(float(np.std(regs, ddof=1) / np.sqrt(seeds)), 2),
                    "regret_ci95": round(float(1.96 * np.std(regs, ddof=1) / np.sqrt(seeds)), 1),
                    "hw_ms": round(float(np.mean(hw_ms)), 3),
                    "hw_pred": round(float(np.mean(hw_pred)), 3),
                    "hw_comb": round(float(np.mean(hw_comb)), 3),
                    "mult_ms": round(float(np.mean(mult_ms)), 2),
                    "mult_pred": round(float(np.mean(mult_pred)), 2),
                    "sep_ms_pct": round(100.0 * float(np.mean(sep_ms)), 1),
                    "sep_pred_pct": round(100.0 * float(np.mean(sep_pred)), 1),
                    "sep_comb_pct": round(100.0 * float(np.mean(sep_comb)), 1),
                    "median_sep_day_ms": int(np.median(sep_days_ms5)),
                    "median_sep_day_pred": int(np.median(sep_days_pred5)),
                    "median_sep_day_comb": int(np.median(sep_days_comb)),
                    "viols_pred": v_pred_cp, "viols_comb": v_comb_cp,
                }
                out.append(row)
                print(f"[Wiki {model:6s} T={cp:4d}] regret={row['regret_mean']:5.1f}+-{row['regret_ci95']:4.1f} (SE {row['regret_se']:.2f}) | "
                      f"hw(MS/Pred/Comb)={row['hw_ms']:.3f}/{row['hw_pred']:.3f}/{row['hw_comb']:.3f} | "
                      f"mult(MS/Pred)={row['mult_ms']:.2f}/{row['mult_pred']:.2f} | "
                      f"sep%(MS/Pred/Comb)={row['sep_ms_pct']:.1f}/{row['sep_pred_pct']:.1f}/{row['sep_comb_pct']:.1f}% | "
                      f"med_sep(MS/Pred/Comb)={row['median_sep_day_ms']}/{row['median_sep_day_pred']}/{row['median_sep_day_comb']}d | "
                      f"viol(pred/comb)={v_pred_cp}/{v_comb_cp} of {seeds}", flush=True)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wiki-seeds", type=int, default=200)
    parser.add_argument("--toy-seeds", type=int, default=0, help="0 reuses saved toy_correlated if present")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--worker-model", type=str, default="")
    parser.add_argument("--shard-idx", type=int, default=0)
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--shard-out", type=str, default="")
    args = parser.parse_args()

    if args.worker_model:
        run_wiki_shard(args.worker_model, args.wiki_seeds, args.shard_idx, args.num_shards, args.shard_out)
        return

    t0 = time.time()
    json_path = OUT_DIR / "predictable_contrast_results.json"
    existing = json.loads(json_path.read_text()) if json_path.exists() else {}
    if args.toy_seeds > 0 or "toy_correlated" not in existing:
        toy = run_toy_correlated(seeds=args.toy_seeds or 20)
    else:
        toy = existing["toy_correlated"]
    wiki = run_wiki_horizons(seeds=args.wiki_seeds, jobs=args.jobs)
    res = {"elapsed_sec": round(time.time() - t0, 1), "toy_correlated": toy, "wiki_horizons": wiki}
    json_path.write_text(json.dumps(res, indent=2))
    print(f"Done in {res['elapsed_sec']}s -> {json_path}", flush=True)


if __name__ == "__main__":
    main()
