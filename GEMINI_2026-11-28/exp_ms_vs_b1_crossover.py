"""Dependent MAB Sensor-Noise Crossover Experiment: Multi-Scale (MS) vs Scalar Nuisance (B1'').

Pure NumPy/SciPy (Gemini 2026-11-28). Maps the exact sensor-noise crossover boundary on the
20-arm correlated-shocks AR(1) toy (config='correlated', batch=1, T=5,000, 20 seeds per cell):
  - Sensor noise SD r_obs in {0.01, 0.05, 0.10, 0.30}
  - Persistence phi in {0.5, 0.9}
  - Policies: sp_st2 (scalar nuisance B1'') vs sp_ms (multi-scale mixture ellipsoid)
Reports mean regret, SE, violation rate, and paired win rate (MS < B1'').
"""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "OVERNIGHT_2026-11-26" / "code"))
sys.path.insert(0, str(ROOT / "experiments" / "simulations" / "certificates_under_persistence" / "code"))

import numpy as np  # noqa: E402
import coverage as cv  # noqa: E402
from e1_certs_real import Ellipsoids, unit_det  # noqa: E402

N, COMP, EPS, DELTA = cv.N, cv.COMP, cv.EPS, 0.05


def run_one(phi, r_obs, seed, policy, T=5000):
    cv.R_OBS = r_obs
    mu, labels, C, q, Y = cv.world(cv.SEED + seed, phi, "correlated", T, shuffle=True)
    vstar = mu.max()
    v_c = np.array([mu[labels == c].max() for c in range(COMP)])
    members = [np.flatnonzero(labels == c) for c in range(COMP)]
    Wc = np.zeros((COMP, N))
    for c, m in enumerate(members):
        Wc[c, m] = 1.0 / len(m)
    eye = np.eye(N)
    st = cv.InnovationRegression(phi, q * C, C, alpha=1.0 / N)
    M0 = unit_det(np.linalg.inv(C)) if policy == "sp_ms" else None
    reg = np.zeros(T)
    ub_rounds = lb_rounds = 0

    for t in range(T):
        if policy == "sp_st2":
            lo, hi, pool = cv.plugin_bounds(st, members, DELTA)
        else:
            el = Ellipsoids(st, M0, "ms")
            r_arm = el.rad(eye)
            lo, hi = el.mu_hat - r_arm, el.mu_hat + r_arm
            Wi = np.zeros((COMP, N))
            for c, m in enumerate(members):
                w = 1.0 / np.maximum(r_arm[m] ** 2, 1e-300)
                Wi[c, m] = w / w.sum()
            pool = np.minimum(Wc @ el.mu_hat + el.rad(Wc), Wi @ el.mu_hat + el.rad(Wi)) + EPS
        comp_up = np.array([min(hi[m].max(), pool[c]) for c, m in enumerate(members)])
        ub_rounds += int((hi < mu - 1e-12).any() or (comp_up < v_c - 1e-12).any())
        lb_rounds += int((lo > mu + 1e-12).any())
        c = int(np.argmax(comp_up))
        a = int(members[c][np.argmax(hi[members[c]])])
        st.observe(a, Y[t, a])
        reg[t] = vstar - mu[a]

    return {
        "regret": float(reg.sum()),
        "viol": bool(ub_rounds > 0 or lb_rounds > 0),
        "term_med_width": float(np.median(hi - lo) / 2.0),
    }


def main():
    t0 = time.time()
    seeds = list(range(20))
    T = 5000
    rows = []
    for phi in (0.5, 0.9):
        for r_obs in (0.01, 0.05, 0.10, 0.30):
            tc = time.time()
            res_b1 = [run_one(phi, r_obs, s, "sp_st2", T) for s in seeds]
            res_ms = [run_one(phi, r_obs, s, "sp_ms", T) for s in seeds]
            r_b1 = np.array([x["regret"] for x in res_b1])
            r_ms = np.array([x["regret"] for x in res_ms])
            diff = r_ms - r_b1
            row = {
                "phi": phi,
                "r_obs": r_obs,
                "n_seeds": len(seeds),
                "T": T,
                "b1_regret_mean": float(r_b1.mean()),
                "b1_regret_se": float(r_b1.std(ddof=1) / np.sqrt(len(seeds))),
                "b1_viol": int(sum(x["viol"] for x in res_b1)),
                "b1_med_hw": float(np.mean([x["term_med_width"] for x in res_b1])),
                "ms_regret_mean": float(r_ms.mean()),
                "ms_regret_se": float(r_ms.std(ddof=1) / np.sqrt(len(seeds))),
                "ms_viol": int(sum(x["viol"] for x in res_ms)),
                "ms_med_hw": float(np.mean([x["term_med_width"] for x in res_ms])),
                "ms_minus_b1_mean": float(diff.mean()),
                "ms_minus_b1_se": float(diff.std(ddof=1) / np.sqrt(len(seeds))),
                "ms_win_frac": float((r_ms < r_b1).mean()),
                "winner": "MS" if r_ms.mean() < r_b1.mean() else "B1''",
            }
            rows.append(row)
            print(f"phi={phi:.1f} r_obs={r_obs:.2f} [{time.time() - tc:.1f}s]: "
                  f"B1''={row['b1_regret_mean']:.1f}±{row['b1_regret_se']:.1f} (viol {row['b1_viol']}/20) | "
                  f"MS={row['ms_regret_mean']:.1f}±{row['ms_regret_se']:.1f} (viol {row['ms_viol']}/20) | "
                  f"MS-B1''={row['ms_minus_b1_mean']:+.1f} (MS wins {row['ms_win_frac']*100:.0f}%)", flush=True)

    out_json = HERE / "ms_vs_b1_crossover_results.json"
    json.dump(rows, open(out_json, "w"), indent=2)

    lines = [
        "# Multi-Scale (MS) vs. Scalar Nuisance (B1'') Sensor-Noise Crossover (Correlated Shocks, T=5,000, 20 Seeds)\n",
        "| φ | Sensor SD ($r_{\\text{obs}}$) | B1'' Regret (±SE) | MS Regret (±SE) | MS − B1'' (±SE) | MS Win % | Violations (B1'' / MS) | Winner |",
        "|---:|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['phi']:.1f} | {r['r_obs']:.2f} | {r['b1_regret_mean']:.1f} ± {r['b1_regret_se']:.1f} | "
            f"{r['ms_regret_mean']:.1f} ± {r['ms_regret_se']:.1f} | {r['ms_minus_b1_mean']:+.1f} ± {r['ms_minus_b1_se']:.1f} | "
            f"{r['ms_win_frac']*100:.0f}% | {r['b1_viol']}/20 / {r['ms_viol']}/20 | **{r['winner']}** |"
        )
    lines.append("")
    out_md = HERE / "ms_vs_b1_crossover_results.md"
    open(out_md, "w").write("\n".join(lines))
    print(f"Done in {time.time() - t0:.1f}s -> {out_md}", flush=True)


if __name__ == "__main__":
    main()
