"""Prototype: widths of the coordinate-score polytope certificate against B1'' and the ellipsoid
on the Wikipedia-calibrated worlds (random 5-slates, known model)."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "oct10_evening" / "code"))
import certificates_real as cr

c = cr.cal()
mu, labels, coef, E, Q = c["mu"], c["labels"], c["coef"], c["E"], c["Q"]
N = len(mu)
members = [np.flatnonzero(labels == j) for j in range(labels.max() + 1)]
eps = np.array([np.ptp(mu[m]) for m in members])
order = np.argsort(-mu)
b, s2 = order[0], order[1]
print("gap", mu[b] - mu[s2], "resid corr mean", np.corrcoef(E.T)[np.triu_indices(N, 1)].mean())
for alpha in (1 / N, 1e-3):
  for s in range(3):
    Y = mu + cr.simulate(100 + s, 730, "gauss", coef, E, Q)
    st = cr.InnovationAR(coef, Q, alpha)
    rng = np.random.default_rng(s)
    for t in range(730):
        for a in rng.choice(N, 5, replace=False):
            st.observe(int(a), Y[t, a])
        st.propagate()
    J = st.J
    Jinv = np.linalg.inv(J)
    mh = Jinv @ st.q
    Jd = np.diag(J)
    dl = 0.05 / N
    h = np.sqrt(2 * Jd * np.log(np.sqrt(Jd / alpha) / dl)) + alpha * 1.0
    rad = np.abs(Jinv) @ h
    w = np.zeros(N); w[b] = 1; w[s2] = -1
    crad = np.abs(Jinv @ w) @ h
    beta = np.sqrt(np.linalg.slogdet(J)[1] - N * np.log(alpha) + 2 * np.log(1 / 0.05)) + np.sqrt(alpha * N)
    sd = np.sqrt(np.diag(Jinv))
    lo, hi, _ = cr.plugin_bounds(st, members, eps, 0.05) if alpha == 1 / N else (np.zeros(N), np.ones(N), 0)
    offdiag = np.abs(J - np.diag(Jd)).sum(1) / Jd
    print(f"alpha={alpha:.4f} seed={s} full widths: plugin {np.median(hi-lo):.3f} ellipsoid {np.median(2*beta*sd):.3f} "
          f"polytope {np.median(2*rad):.3f} pointwise {np.median(4*sd):.3f} | contrast half-width best-2nd: "
          f"polytope {crad:.3f} ellipsoid {beta*np.sqrt(w@Jinv@w):.3f} pointwise2sd {2*np.sqrt(w@Jinv@w):.3f} "
          f"| beta {beta:.1f} scalar-mult {np.median(h/np.sqrt(Jd)):.2f} offdiag-ratio {np.median(offdiag):.2f} est-err {abs(mh-mu).max():.3f}")

print("--- multi-scale mixture ellipsoid ---")
GRID = np.array([10.0 ** k for k in range(-1, 7)])
alpha = 1 / N
for s in range(2):
    Y = mu + cr.simulate(100 + s, 730, "gauss", coef, E, Q)
    st = cr.InnovationAR(coef, Q, alpha)
    rng = np.random.default_rng(s)
    for t in range(730):
        for a in rng.choice(N, 5, replace=False):
            st.observe(int(a), Y[t, a])
        st.propagate()
        if t + 1 in (30, 90, 365, 730):
            G = st.J - alpha * np.eye(N)
            lam, V = np.linalg.eigh(G)
            lam = np.maximum(lam, 0)
            gam2 = np.log1p(lam[None, :] / GRID[:, None]).sum(1) + 2 * np.log(len(GRID) / 0.05)   # K
            A = V ** 2                                                                              # N x N: (e_i.V_k)^2
            quad = A @ ((lam[None, :] + GRID[:, None]) / (lam[None, :] + alpha) ** 2).T           # N x K
            sd = np.sqrt(A @ (1 / (lam + alpha)))
            rad = np.sqrt(gam2[None, :] * quad).min(1) + np.sqrt(alpha * N) * sd
            kbest = GRID[np.argmin((gam2[None, :] * quad), 1)]
            beta = np.sqrt(np.log1p(lam / alpha).sum() + 2 * np.log(1 / 0.05)) + np.sqrt(alpha * N)
            print(f"seed {s} day {t+1}: full width ellipsoid {np.median(2*beta*sd):.3f} multiscale {np.median(2*rad):.3f} "
                  f"pointwise {np.median(4*sd):.3f} | eig(G) range {lam.min():.1f}..{lam.max():.1f} kappa* {np.median(kbest):.0f} mult {np.median(rad/sd):.2f} vs {beta:.2f}")

print("--- shaped multi-scale mixture: M = kappa * M0 ---")
from scipy.linalg import eigh
c1 = 1 - coef.sum()
for name, M0 in (("I", np.eye(N)), ("diagQinv", np.diag(1 / np.diag(Q))), ("Qinv", np.linalg.inv(Q))):
    M0 = M0 / np.exp(np.linalg.slogdet(M0)[1] / N)   # unit determinant
    s = 0
    Y = mu + cr.simulate(100 + s, 730, "gauss", coef, E, Q)
    st = cr.InnovationAR(coef, Q, alpha)
    rng = np.random.default_rng(s)
    for t in range(730):
        for a in rng.choice(N, 5, replace=False):
            st.observe(int(a), Y[t, a])
        st.propagate()
        if t + 1 in (90, 730):
            G = st.J - alpha * np.eye(N)
            lam = np.maximum(eigh(G, M0, eigvals_only=True), 0)
            X = np.linalg.inv(st.J)
            base = np.diag(X) - alpha * np.diag(X @ X)
            shp = np.diag(X @ M0 @ X)
            best = None
            for kap in 10.0 ** np.arange(-1, 7):
                g2 = np.log1p(lam / kap).sum() + 2 * np.log(8 / 0.05)
                r = np.sqrt(g2 * (base + kap * shp))
                best = r if best is None else np.minimum(best, r)
            sd = np.sqrt(np.diag(X))
            print(f"M0={name} day {t+1}: mult median {np.median(best/sd):.2f} min {np.min(best/sd):.2f} max {np.max(best/sd):.2f}; gen-eig range {lam.min():.0f}..{lam.max():.0f}")
