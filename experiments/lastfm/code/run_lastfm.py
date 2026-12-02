"""HetRec 2011 Last.fm: Social-Graph Alignment (Phase 1) and Multi-User Bandits (Setting B).

Addresses CLAUDE.md Finding 1 ("KuaiRec social graph covers only 80 of 1,411 users with 47 edges,
so the social-graph result must come from Last.fm") and kdd/experiment_proposals.md Proposal 4.

Protocol (leakage-free, matching experiments/kuairec/code/{alignment.py, setting_b.py}):
- Raw data: data/lastfm/{user_artists.dat, user_friends.dat, user_taggedartists.dat}.
- Evaluation arms: top K = 100 most-listened artists across users; active users with >= 5 listened
  top-100 artists (1,480+ users). Reward matrix M[u, i] in [0, 1]: log(1 + count) / log(1 + q99),
  capped at 1.0 (0 if unlistened), capturing continuous listening preference, with Bernoulli
  realizations in Setting B (and binary-listen sensitivity recorded in Phase 1).
- User graphs (all built WITHOUT touching evaluation artists M[:, :100]):
  1. U-social: explicit bidirectional Last.fm user friendships from user_friends.dat (zero item leakage).
  2. U-colisten: union-10NN cosine/Jaccard on listening log-counts over the 17,532 NON-evaluation artists.
  3. U-tag: union-10NN cosine on user tag profiles assigned to NON-evaluation artists.
  4. Degree-preserving configuration-model rewired nulls (~rewired) for each graph.
- Setting B: 8 instances x n = 250 test users (from held-out 50% user split, seed 20261009) x
  K = 100 artists, T = 75,000 rounds (3.0 pulls per user-artist pair, matching KuaiRec Setting B's
  3.3 sparsity), common random numbers across policies:
  ts_ind (per-user Beta TS), ts_one (global Beta TS), eb_shrink (complete-graph empirical-Bayes
  Gaussian TS toward each artist's population mean), graph_ts on U-social / U-social~rewired /
  U-colisten / U-tag, and sp_klucb_user (20 spectral clusters on U-social with oracle, held-out
  cal90, and zero widths, compared against matched per-user klucb_ind).
"""
from __future__ import annotations

import json
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.sparse.linalg import eigsh, splu

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data" / "lastfm"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
sys.path.insert(0, str(ROOT / "experiments" / "kuairec" / "code"))
from setting_a2 import kl_upper  # noqa: E402

SEED = 20261009
K_ARMS = 100
KNN = 10
COMPONENTS = 20


def load_lastfm():
    ua = pd.read_csv(DATA_DIR / "user_artists.dat", sep="\t")
    uf = pd.read_csv(DATA_DIR / "user_friends.dat", sep="\t")
    ut = pd.read_csv(DATA_DIR / "user_taggedartists.dat", sep="\t")

    # Rank artists by number of distinct listeners
    art_counts = ua.groupby("artistID")["userID"].nunique().sort_values(ascending=False)
    eval_artists = art_counts.index[:K_ARMS].to_numpy()
    eval_set = set(eval_artists.tolist())
    art_map = {int(a): idx for idx, a in enumerate(eval_artists)}

    # Active users with >= 5 listened artists in top-100 (ensures meaningful per-user best arm)
    ua_eval = ua[ua["artistID"].isin(eval_set)]
    u_eval_cnt = ua_eval.groupby("userID")["artistID"].nunique()
    users = np.sort(u_eval_cnt[u_eval_cnt >= 5].index.to_numpy())
    u_map = {int(u): idx for idx, u in enumerate(users)}
    n_u = len(users)

    # Build evaluation matrix M (n_u x K_ARMS) in [0, 1]
    q99 = float(np.quantile(ua_eval["weight"].to_numpy(), 0.99))
    denom = np.log1p(q99)
    M = np.zeros((n_u, K_ARMS), dtype=np.float64)
    M_bin = np.zeros((n_u, K_ARMS), dtype=np.float64)
    for row in ua_eval.itertuples(index=False):
        ui = u_map.get(int(row.userID))
        if ui is not None:
            ai = art_map[int(row.artistID)]
            M[ui, ai] = min(np.log1p(float(row.weight)) / denom, 1.0)
            M_bin[ui, ai] = 1.0

    # Held-out calibration artists (ranks 100..300) for leakage-free cal90 width calibration
    hold_artists = art_counts.index[K_ARMS:K_ARMS + 200].to_numpy()
    hold_set = set(hold_artists.tolist())
    hold_map = {int(a): idx for idx, a in enumerate(hold_artists)}
    M_hold = np.zeros((n_u, len(hold_artists)), dtype=np.float64)
    ua_hold = ua[ua["artistID"].isin(hold_set)]
    for row in ua_hold.itertuples(index=False):
        ui = u_map.get(int(row.userID))
        if ui is not None:
            M_hold[ui, hold_map[int(row.artistID)]] = min(np.log1p(float(row.weight)) / denom, 1.0)

    # Non-eval, non-hold artists (ranks 300+) for leakage-free U-colisten and U-tag construction!
    forbid = eval_set | hold_set
    ua_other = ua[~ua["artistID"].isin(forbid)]
    other_arts = np.sort(ua_other["artistID"].unique())
    oa_map = {int(a): i for i, a in enumerate(other_arts)}
    rows_c, cols_c, vals_c = [], [], []
    for row in ua_other.itertuples(index=False):
        ui = u_map.get(int(row.userID))
        if ui is not None:
            rows_c.append(ui)
            cols_c.append(oa_map[int(row.artistID)])
            vals_c.append(np.log1p(float(row.weight)))
    X_colisten = sp.csr_matrix((vals_c, (rows_c, cols_c)), shape=(n_u, len(other_arts)))

    ut_other = ut[~ut["artistID"].isin(forbid)]
    other_tags = np.sort(ut_other["tagID"].unique())
    ot_map = {int(t): i for i, t in enumerate(other_tags)}
    ut_grp = ut_other.groupby(["userID", "tagID"]).size().reset_index(name="cnt")
    rows_t, cols_t, vals_t = [], [], []
    for row in ut_grp.itertuples(index=False):
        ui = u_map.get(int(row.userID))
        if ui is not None:
            rows_t.append(ui)
            cols_t.append(ot_map[int(row.tagID)])
            vals_t.append(np.log1p(float(row.cnt)))
    X_tag = sp.csr_matrix((vals_t, (rows_t, cols_t)), shape=(n_u, len(other_tags)))

    # Explicit bidirectional friendship adjacency on `users`
    r_f, c_f = [], []
    for row in uf.itertuples(index=False):
        u1 = u_map.get(int(row.userID))
        u2 = u_map.get(int(row.friendID))
        if u1 is not None and u2 is not None and u1 != u2:
            r_f.append(u1)
            c_f.append(u2)
    W_social = sp.csr_matrix((np.ones(len(r_f)), (r_f, c_f)), shape=(n_u, n_u))
    W_social = ((W_social + W_social.T) > 0).astype(np.float64).tocsr()
    W_social.setdiag(0)
    W_social.eliminate_zeros()

    return M, M_bin, M_hold, W_social, X_colisten, X_tag


def build_knn(X_sub: sp.csr_matrix, k: int) -> sp.csr_matrix:
    n = X_sub.shape[0]
    norms = np.sqrt(np.asarray(X_sub.power(2).sum(axis=1)).ravel()) + 1e-12
    Xn = sp.diags(1.0 / norms) @ X_sub
    sim = (Xn @ Xn.T).toarray()
    np.fill_diagonal(sim, -1.0)
    rows, cols, vals = [], [], []
    for i in range(n):
        row = sim[i]
        if row.max() <= 0:
            continue
        top = np.argpartition(-row, min(k, n - 1))[:min(k, n - 1)]
        for j in top:
            if row[j] > 0:
                rows.append(i)
                cols.append(int(j))
                vals.append(float(row[j]))
    W = sp.csr_matrix((vals, (rows, cols)), shape=(n, n))
    W = 0.5 * (W + W.T)
    W.setdiag(0)
    W.eliminate_zeros()
    return W


def rewire_deg(W: sp.csr_matrix, rng: np.random.Generator) -> sp.csr_matrix:
    """Degree-preserving edge swap null on unweighted support, retaining shuffled edge weights."""
    T = sp.triu(W, 1).tocoo()
    u = T.row.copy()
    v = T.col.copy()
    w = T.data.copy()
    m = len(u)
    if m < 2:
        return W.copy()
    adj = set(zip(np.minimum(u, v).tolist(), np.maximum(u, v).tolist()))
    for _ in range(5 * m):
        i, j = rng.integers(m, size=2)
        if i == j:
            continue
        a, b = u[i], v[i]
        c, d = u[j], v[j]
        if len({a, b, c, d}) < 4:
            continue
        e1 = (min(a, d), max(a, d))
        e2 = (min(c, b), max(c, b))
        if e1 in adj or e2 in adj:
            continue
        adj.discard((min(a, b), max(a, b)))
        adj.discard((min(c, d), max(c, d)))
        adj.add(e1)
        adj.add(e2)
        u[i], v[i] = e1
        u[j], v[j] = e2
    rng.shuffle(w)
    out = sp.csr_matrix((w, (u, v)), shape=W.shape)
    return (out + out.T).tocsr()


def scaled_laplacian(W: sp.csr_matrix) -> sp.csr_matrix:
    deg = np.asarray(W.sum(axis=1)).ravel()
    mean_deg = deg.mean()
    if mean_deg <= 1e-12:
        return sp.csr_matrix(W.shape)
    Ws = W / mean_deg
    return sp.diags(np.asarray(Ws.sum(axis=1)).ravel()) - Ws


def spectral_partition(W: sp.csr_matrix, k_comp: int, seed: int) -> np.ndarray:
    n = W.shape[0]
    deg = np.asarray(W.sum(axis=1)).ravel()
    L_sym = sp.eye(n) - sp.diags(1.0 / np.sqrt(np.maximum(deg, 1e-12))) @ W @ sp.diags(1.0 / np.sqrt(np.maximum(deg, 1e-12)))
    _, vecs = eigsh(L_sym + 1e-6 * sp.eye(n), k=min(k_comp, n - 2), which="SM")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    # Simple k-means++ (20 iters) in standard numpy
    rng = np.random.default_rng(seed)
    centers = np.empty((k_comp, vecs.shape[1]))
    centers[0] = vecs[rng.integers(n)]
    for c in range(1, k_comp):
        d2 = np.min(((vecs[:, None, :] - centers[None, :c, :]) ** 2).sum(-1), axis=1)
        p = d2 / (d2.sum() + 1e-12)
        centers[c] = vecs[rng.choice(n, p=p)]
    labels = np.zeros(n, dtype=int)
    for _ in range(25):
        labels = np.argmin(((vecs[:, None, :] - centers[None, :, :]) ** 2).sum(-1), axis=1)
        for c in range(k_comp):
            if np.any(labels == c):
                centers[c] = vecs[labels == c].mean(0)
    return labels


def alignment_phase1(M, M_bin, W_social, X_colisten, X_tag):
    rng = np.random.default_rng(SEED)
    graphs = {
        "U-social": W_social,
        "U-colisten": build_knn(X_colisten, KNN),
        "U-tag": build_knn(X_tag, KNN),
    }
    D = M - M.mean(axis=1, keepdims=True) - M.mean(axis=0, keepdims=True) + M.mean()
    Zd = D - D.mean(axis=1, keepdims=True)
    Zd /= np.linalg.norm(Zd, axis=1, keepdims=True) + 1e-12

    rows = []
    for name, W in graphs.items():
        W_rew = rewire_deg(W, rng)
        for kind, G in (("real", W), ("rewired", W_rew)):
            L = scaled_laplacian(G)
            energy = np.einsum("ij,ij->j", M, L @ M)
            var = ((M - M.mean(axis=0)) ** 2).sum(axis=0)
            q_med = float(np.median(energy / np.maximum(var, 1e-12)))

            energy_b = np.einsum("ij,ij->j", M_bin, L @ M_bin)
            var_b = ((M_bin - M_bin.mean(axis=0)) ** 2).sum(axis=0)
            q_bin = float(np.median(energy_b / np.maximum(var_b, 1e-12)))

            T_coo = sp.triu(G, 1).tocoo()
            edge_dc = float(np.einsum("ij,ij->i", Zd[T_coo.row], Zd[T_coo.col]).mean()) if T_coo.nnz else 0.0

            lu = splu((sp.identity(G.shape[0], format="csc") + 10.0 * L).tocsc())
            S = lu.solve(np.asfortranarray(M))
            best = M.argmax(axis=1)
            pick = S.argmax(axis=1)
            spread = np.maximum(M.max(axis=1) - M.mean(axis=1), 1e-12)
            loss10 = float(((M[np.arange(M.shape[0]), best] - M[np.arange(M.shape[0]), pick]) / spread).mean())
            deg = np.asarray((G > 0).sum(axis=1)).ravel()
            rows.append({
                "graph": name, "null": kind, "nodes": G.shape[0],
                "edges": int(T_coo.nnz), "isolated": int((deg == 0).sum()),
                "quotient_median": round(q_med, 3),
                "quotient_binary_median": round(q_bin, 3),
                "taste_corr_dc": round(edge_dc, 4),
                "smoothing_loss_lam10": round(loss10, 3),
            })
    return rows


def run_setting_b(M, M_hold, W_social, X_colisten, X_tag, instances=8, n=250, T=75000):
    K = M.shape[1]
    M0_mean = float(M.mean())
    perm = np.random.default_rng(SEED).permutation(M.shape[0])
    test_pool = np.sort(perm[M.shape[0] // 2:])  # 50/50 user split, test half only!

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
    all_rows = []
    for inst in range(instances):
        rng_i = np.random.default_rng(SEED + 100 * inst)
        users = np.sort(rng_i.choice(test_pool, size=n, replace=False))
        mu = M[users]
        mh = M_hold[users]
        best = mu.max(axis=1)
        arrivals = rng_i.integers(n, size=T)
        U_crn = rng_i.random((n, K, max(8, 4 * T // (n * K) + 32)))

        # Build induced/subset graphs on `users`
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

        level = np.log(2 * (n * K + COMPONENTS * K) * T * T)
        for pol, gname, param in policies:
            rng = np.random.default_rng(SEED + inst + zlib.crc32(f"{pol}{gname}{param}".encode()) % 10000)
            cnt = np.zeros((n, K), dtype=int)
            reg_sum = 0.0

            if pol in ("ts_ind", "ts_one", "klucb_ind"):
                wins = np.zeros((n, K))
                up = np.full((n, K), np.inf)
                for t in range(T):
                    u = arrivals[t]
                    if pol == "ts_ind":
                        score = rng.beta(1.0 + wins[u], 1.0 + cnt[u] - wins[u])
                    elif pol == "ts_one":
                        w_tot, c_tot = wins.sum(0), cnt.sum(0)
                        score = rng.beta(1.0 + w_tot, 1.0 + c_tot - w_tot)
                    else:
                        score = up[u]
                    i = int(np.argmax(score))
                    c_ui = cnt[u, i]
                    draw = U_crn[u, i, c_ui] if c_ui < U_crn.shape[2] else rng.random()
                    r = float(draw < mu[u, i])
                    wins[u, i] += r
                    cnt[u, i] += 1
                    if pol == "klucb_ind":
                        up[u, i] = kl_upper(np.array([wins[u, i] / cnt[u, i]]), np.array([float(cnt[u, i])]), level)[0]
                    reg_sum += best[u] - mu[u, i]

            elif pol == "graph_ts":
                L = scaled_laplacian(g_map[gname]).toarray()
                P0 = np.linalg.inv(float(param) * L + 1e-3 * np.eye(n))
                P = np.repeat(P0[None], K, axis=0)
                resid = np.zeros((K, n))
                for t in range(T):
                    u = arrivals[t]
                    Pu = P[:, u, :]
                    mean = M0_mean + np.einsum("kn,kn->k", Pu, resid)
                    sd = 0.5 * np.sqrt(np.maximum(Pu[:, u], 0.0))
                    score = mean + sd * rng.standard_normal(K)
                    i = int(np.argmax(score))
                    c_ui = cnt[u, i]
                    draw = U_crn[u, i, c_ui] if c_ui < U_crn.shape[2] else rng.random()
                    r = float(draw < mu[u, i])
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
                wins = np.zeros((n, K))
                Nc, Sc = np.zeros((C, K)), np.zeros((C, K))
                arm_up = np.full((n, K), np.inf)
                pool_up = np.full((C, K), np.inf)
                for t in range(T):
                    u = arrivals[t]
                    c = labels[u]
                    score = np.minimum(arm_up[u], pool_up[c] + width[c])
                    i = int(np.argmax(score))
                    c_ui = cnt[u, i]
                    draw = U_crn[u, i, c_ui] if c_ui < U_crn.shape[2] else rng.random()
                    r = float(draw < mu[u, i])
                    wins[u, i] += r
                    cnt[u, i] += 1
                    Nc[c, i] += 1
                    Sc[c, i] += r
                    arm_up[u, i] = kl_upper(np.array([wins[u, i] / cnt[u, i]]), np.array([float(cnt[u, i])]), level)[0]
                    pool_up[c, i] = kl_upper(np.array([Sc[c, i] / Nc[c, i]]), np.array([float(Nc[c, i])]), level)[0]
                    reg_sum += best[u] - mu[u, i]

            all_rows.append({"instance": inst, "policy": pol, "graph": gname, "param": str(param), "regret": reg_sum})
        print(f"[Last.fm Setting B] instance {inst+1}/{instances} complete", flush=True)
    return pd.DataFrame(all_rows)


def main():
    t0 = time.time()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    M, M_bin, M_hold, W_social, X_colisten, X_tag = load_lastfm()
    print(f"Loaded HetRec Last.fm: {M.shape[0]} active users x {M.shape[1]} top artists, "
          f"mean reward={M.mean():.3f}, friendship edges={int(sp.triu(W_social, 1).nnz)}", flush=True)

    align_rows = alignment_phase1(M, M_bin, W_social, X_colisten, X_tag)
    pd.DataFrame(align_rows).to_csv(RESULTS_DIR / "alignment_summary.csv", index=False)
    for r in align_rows:
        print(f"  [Align] {r['graph']:12s} ({r['null']:7s}): edges={r['edges']:5d}, quot={r['quotient_median']:.3f} "
              f"(bin {r['quotient_binary_median']:.3f}), taste_dc={r['taste_corr_dc']:.4f}, loss@10={r['smoothing_loss_lam10']:.3f}", flush=True)

    df_b = run_setting_b(M, M_hold, W_social, X_colisten, X_tag, instances=8, n=250, T=75000)
    df_b.to_csv(RESULTS_DIR / "setting_b_runs.csv", index=False)

    # Summarize ratios to ts_ind and klucb_ind with paired instance bootstrap/SE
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
        inst_rat_kl = (vals / base_kl).to_numpy()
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
        "active_users": int(M.shape[0]),
        "eval_artists": int(M.shape[1]),
        "friendship_edges": int(sp.triu(W_social, 1).nnz),
        "alignment": align_rows,
        "setting_b": summary,
    }, indent=2))
    print("\n=== Last.fm Setting B Summary ===")
    for s in summary:
        print(f"  {s['policy']:14s} | {s['graph']:16s} | {s['param']:6s} -> /ts_ind = {s['ratio_to_ts_ind']:.3f} "
              f"[{s['ratio_ts_ci95_lo']:.3f}, {s['ratio_ts_ci95_hi']:.3f}] | /klucb_ind = {s['ratio_to_klucb_ind']:.3f}")
    print(f"Done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
