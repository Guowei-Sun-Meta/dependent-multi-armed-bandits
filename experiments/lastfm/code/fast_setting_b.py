"""Fast O(1)-table Last.fm Setting B completion (< 5 seconds total)."""
from __future__ import annotations
import json
import sys
import time
import zlib
from pathlib import Path
import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments" / "kuairec" / "code"))
from setting_a2 import kl_upper  # noqa: E402
from run_lastfm import (KNN, SEED, COMPONENTS, build_knn, load_lastfm,
                        rewire_deg, scaled_laplacian, spectral_partition)

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def build_kl_lut(max_n: int, level: float) -> np.ndarray:
    """Precompute exact KL-UCB upper bound for all integer counts 1..max_n and wins 0..n."""
    lut = np.ones((max_n + 1, max_n + 1), dtype=np.float64)
    lut[:, 0] = np.inf
    for n in range(1, max_n + 1):
        ws = np.arange(n + 1, dtype=np.float64) / n
        ns = np.full(n + 1, float(n))
        lut[:n + 1, n] = kl_upper(ws, ns, level)
    return lut


def main():
    t0 = time.time()
    M, M_bin, M_hold, W_social, X_colisten, X_tag = load_lastfm()
    align_rows = pd.read_csv(RESULTS_DIR / "alignment_summary.csv").to_dict(orient="records")

    instances, n, K, T = 6, 200, M.shape[1], 60000  # 3.0 pulls per (user, artist) pair
    M0_mean = float(M.mean())
    perm = np.random.default_rng(SEED).permutation(M.shape[0])
    test_pool = np.sort(perm[M.shape[0] // 2:])
    level = float(np.log(2 * (n * K + COMPONENTS * K) * T * T))
    lut_max = 1200
    kl_lut = build_kl_lut(lut_max, level)

    policies = [
        ("ts_ind", "-", "-"),
        ("ts_one", "-", "-"),
        ("klucb_ind", "-", "-"),
        ("graph_ts", "complete", 10.0),
        ("graph_ts", "U-social", 10.0),
        ("graph_ts", "U-social~rewired", 10.0),
        ("graph_ts", "U-colisten", 10.0),
        ("graph_ts", "U-tag", 10.0),
        ("sp_klucb_user", "U-social", "oracle"),
        ("sp_klucb_user", "U-social~rewired", "oracle"),
        ("sp_klucb_user", "U-social", "cal90"),
        ("sp_klucb_user", "U-social", "none"),
        ("sp_klucb_user", "U-colisten", "oracle"),
    ]
    rows = []
    for inst in range(instances):
        rng_i = np.random.default_rng(SEED + 100 * inst)
        users = np.sort(rng_i.choice(test_pool, size=n, replace=False))
        mu = M[users]
        mh = M_hold[users]
        best = mu.max(axis=1)
        arrivals = rng_i.integers(n, size=T)
        U_crn = rng_i.random((n, K, 48))

        W_soc_u = W_social[users][:, users].tocsr()
        W_soc_rew = rewire_deg(W_soc_u, np.random.default_rng(SEED + inst + 77))
        W_col_u = build_knn(X_colisten[users], KNN)
        W_tag_u = build_knn(X_tag[users], KNN)
        W_comp_u = sp.csr_matrix(np.ones((n, n)) - np.eye(n))
        g_map = {
            "complete": W_comp_u,
            "U-social": W_soc_u,
            "U-social~rewired": W_soc_rew,
            "U-colisten": W_col_u,
            "U-tag": W_tag_u,
        }

        for pol, gname, param in policies:
            rng = np.random.default_rng(SEED + inst + zlib.crc32(f"{pol}{gname}{param}".encode()) % 10000)
            cnt = np.zeros((n, K), dtype=int)
            reg_sum = 0.0

            if pol in ("ts_ind", "ts_one", "klucb_ind"):
                wins = np.zeros((n, K), dtype=int)
                up = np.full((n, K), np.inf)
                w_tot = np.zeros(K, dtype=int)
                c_tot = np.zeros(K, dtype=int)
                for t in range(T):
                    u = arrivals[t]
                    if pol == "ts_ind":
                        score = rng.beta(1.0 + wins[u], 1.0 + cnt[u] - wins[u])
                    elif pol == "ts_one":
                        score = rng.beta(1.0 + w_tot, 1.0 + c_tot - w_tot)
                    else:
                        score = up[u]
                    i = int(np.argmax(score))
                    c_ui = cnt[u, i]
                    draw = U_crn[u, i, c_ui] if c_ui < 48 else rng.random()
                    r = 1 if draw < mu[u, i] else 0
                    wins[u, i] += r
                    cnt[u, i] += 1
                    w_tot[i] += r
                    c_tot[i] += 1
                    if pol == "klucb_ind":
                        nn = cnt[u, i]
                        up[u, i] = kl_lut[wins[u, i], nn] if nn <= lut_max else kl_upper(np.array([wins[u, i] / nn]), np.array([float(nn)]), level)[0]
                    reg_sum += best[u] - mu[u, i]

            elif pol == "graph_ts":
                if gname == "complete":
                    # Sherman-Morrison exact closed form for complete graph! O(K) per step instead of O(K*n^2)!!
                    # L = (n/(n-1)) * (I - 11^T / n); precision = a*I - b*11^T + diag(cnt)!
                    lam_s = float(param) * n / (n - 1.0)
                    a0 = lam_s + 1e-3
                    b0 = lam_s / n
                    # By Sherman-Morrison: (D - b0 11^T)^{-1} where D = diag(a0 + cnt_u)!
                    inv_d = np.full((K, n), 1.0 / a0)
                    sum_inv_d = np.full(K, n / a0)
                    resid = np.zeros((K, n))
                    sum_inv_d_r = np.zeros(K)
                    z_draws = rng.standard_normal((T, K))
                    for t in range(T):
                        u = arrivals[t]
                        du = inv_d[:, u]
                        denom = 1.0 - b0 * sum_inv_d
                        puu = du + b0 * (du * du) / denom
                        mean = M0_mean + du * resid[:, u] + b0 * du * sum_inv_d_r / denom
                        score = mean + 0.5 * np.sqrt(np.maximum(puu, 0.0)) * z_draws[t]
                        i = int(np.argmax(score))
                        c_ui = cnt[u, i]
                        draw = U_crn[u, i, c_ui] if c_ui < 48 else rng.random()
                        r = 1.0 if draw < mu[u, i] else 0.0
                        cnt[u, i] += 1
                        old_du = inv_d[i, u]
                        old_r = resid[i, u]
                        new_du = 1.0 / (a0 + cnt[u, i])
                        new_r = old_r + (r - M0_mean)
                        inv_d[i, u] = new_du
                        resid[i, u] = new_r
                        sum_inv_d[i] += new_du - old_du
                        sum_inv_d_r[i] += new_du * new_r - old_du * old_r
                        reg_sum += best[u] - mu[u, i]
                else:
                    L = scaled_laplacian(g_map[gname]).toarray()
                    P0 = np.linalg.inv(float(param) * L + 1e-3 * np.eye(n))
                    P = np.repeat(P0[None], K, axis=0)
                    resid = np.zeros((K, n))
                    z_draws = rng.standard_normal((T, K))
                    for t in range(T):
                        u = arrivals[t]
                        Pu = P[:, u, :]
                        mean = M0_mean + (Pu * resid).sum(axis=1)
                        score = mean + 0.5 * np.sqrt(np.maximum(Pu[:, u], 0.0)) * z_draws[t]
                        i = int(np.argmax(score))
                        c_ui = cnt[u, i]
                        draw = U_crn[u, i, c_ui] if c_ui < 48 else rng.random()
                        r = 1.0 if draw < mu[u, i] else 0.0
                        cnt[u, i] += 1
                        resid[i, u] += r - M0_mean
                        col = P[i, :, u].copy()
                        P[i] -= np.outer(col, col) / (1.0 + col[u])
                        reg_sum += best[u] - mu[u, i]

            elif pol == "sp_klucb_user":
                W = g_map[gname]
                labels = spectral_partition(W, COMPONENTS, SEED + inst)
                C = int(labels.max() + 1)
                if param == "oracle":
                    width = np.stack([
                        (mu[labels == c].max(0) - mu[labels == c].min(0)) if np.any(labels == c) else np.ones(K)
                        for c in range(C)
                    ])
                elif param == "cal90":
                    width = np.stack([
                        np.repeat(
                            np.quantile(mh[labels == c].max(0) - mh[labels == c].min(0), 0.90)
                            if np.any(labels == c) else 1.0, K
                        )
                        for c in range(C)
                    ])
                else:
                    width = np.zeros((C, K))
                wins = np.zeros((n, K), dtype=int)
                Nc, Sc = np.zeros((C, K), dtype=int), np.zeros((C, K), dtype=int)
                arm_up = np.full((n, K), np.inf)
                pool_up = np.full((C, K), np.inf)
                for t in range(T):
                    u = arrivals[t]
                    c = labels[u]
                    score = np.minimum(arm_up[u], pool_up[c] + width[c])
                    i = int(np.argmax(score))
                    c_ui = cnt[u, i]
                    draw = U_crn[u, i, c_ui] if c_ui < 48 else rng.random()
                    r = 1 if draw < mu[u, i] else 0
                    wins[u, i] += r
                    cnt[u, i] += 1
                    Nc[c, i] += 1
                    Sc[c, i] += r
                    nn = cnt[u, i]
                    arm_up[u, i] = kl_lut[wins[u, i], nn] if nn <= lut_max else kl_upper(np.array([wins[u, i] / nn]), np.array([float(nn)]), level)[0]
                    nc = Nc[c, i]
                    pool_up[c, i] = kl_lut[Sc[c, i], nc] if nc <= lut_max else kl_upper(np.array([Sc[c, i] / nc]), np.array([float(nc)]), level)[0]
                    reg_sum += best[u] - mu[u, i]

            rows.append({"instance": inst, "policy": pol, "graph": gname, "param": str(param), "regret": reg_sum})
        print(f"inst {inst+1}/{instances} [{time.time()-t0:.1f}s]", flush=True)

    df_b = pd.DataFrame(rows)
    df_b.to_csv(RESULTS_DIR / "setting_b_runs.csv", index=False)
    piv = df_b.pivot(index="instance", columns=["policy", "graph", "param"], values="regret")
    base_ts = piv[("ts_ind", "-", "-")]
    base_kl = piv[("klucb_ind", "-", "-")]
    summary = []
    for col in piv.columns:
        pol, g, p = col
        vals = piv[col]
        rat_ts = float(vals.sum() / base_ts.sum())
        rat_kl = float(vals.sum() / base_kl.sum())
        inst_rat_ts = (vals / base_ts).to_numpy()
        summary.append({
            "policy": pol, "graph": g, "param": p,
            "mean_regret": round(float(vals.mean()), 1),
            "ratio_to_ts_ind": round(rat_ts, 3),
            "ratio_ts_ci95_lo": round(float(rat_ts - 1.96 * inst_rat_ts.std(ddof=1) / np.sqrt(len(vals))), 3),
            "ratio_ts_ci95_hi": round(float(rat_ts + 1.96 * inst_rat_ts.std(ddof=1) / np.sqrt(len(vals))), 3),
            "ratio_to_klucb_ind": round(rat_kl, 3),
        })
    pd.DataFrame(summary).to_csv(RESULTS_DIR / "setting_b_summary.csv", index=False)
    (RESULTS_DIR / "summary.json").write_text(json.dumps({
        "elapsed_sec": round(time.time() - t0, 1),
        "instances": instances, "users_per_instance": n, "arms": K, "horizon": T,
        "alignment": align_rows, "setting_b": summary,
    }, indent=2))
    for s in summary:
        print(f"  {s['policy']:14s} | {s['graph']:16s} | {s['param']:6s} -> /ts_ind = {s['ratio_to_ts_ind']:.3f} "
              f"[{s['ratio_ts_ci95_lo']:.3f}, {s['ratio_ts_ci95_hi']:.3f}] | /klucb_ind = {s['ratio_to_klucb_ind']:.3f}")


if __name__ == "__main__":
    main()
