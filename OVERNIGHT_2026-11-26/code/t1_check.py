"""T1 check: per-pull information of the scalar innovation regression for one AR(1) arm.

Lemma (derivations.md, T1): for 0 <= phi < 1, stationary variance V, innovation variance
q = (1 - phi^2) V, sensor variance r >= 0 and any observation schedule, every reading adds
u_t^2 >= (1 - phi)^2 / (q + r) to the information about the arm's mean. The paper's earlier
constant was (1 - phi)^2 / (V + r). We also record how the smallest increment compares with the
long-run rate 1 / (Omega + r), Omega = V (1 + phi) / (1 - phi), which is the limit of the
per-reading information under consecutive readings.

Usage: .venv/bin/python -I OVERNIGHT_2026-11-26/code/t1_check.py
"""
import itertools
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "results" / "t1_check.json"


def increments(phi, V, r, gaps):
    """Information increments u_t^2 for readings separated by the given gaps (first reading at
    stationarity). State before a reading: z | mu, history ~ N(g + D mu, P)."""
    q = (1 - phi ** 2) * V
    D, P = 0.0, V
    out = []
    for h in gaps:
        v, d = 1.0 + D, P + r
        out.append(v * v / d)
        k = P / d
        D, P = D - k * v, P - k * P
        D, P = phi ** h * D, phi ** (2 * h) * P + (1 - phi ** (2 * h)) * V
    return np.array(out), q


def main():
    rng = np.random.default_rng(20261126)
    worst_new, worst_old, worst_lr = np.inf, np.inf, np.inf
    rows = []
    for phi, V, r in itertools.product((0.0, 0.2, 0.5, 0.8, 0.9, 0.97, 0.995), (0.3, 1.0, 4.0), (0.0, 1e-4, 0.01, 0.25, 1.0, 10.0)):
        q = (1 - phi ** 2) * V
        new, old, lr = (1 - phi) ** 2 / (q + r) if q + r > 0 else np.inf, (1 - phi) ** 2 / (V + r), 1 / (V * (1 + phi) / (1 - phi) + r)
        mins = []
        scheds = [np.ones(400, int), np.full(400, 2), np.full(400, 50)]
        scheds += [rng.geometric(p, size=400) for p in (0.05, 0.3, 0.9) for _ in range(40)]
        scheds += [np.where(rng.random(400) < 0.5, 1, rng.integers(1, 200, 400)) for _ in range(40)]
        for g in scheds:
            inc, _ = increments(phi, V, r, g)
            mins.append(inc.min())
        m = min(mins)
        rows.append({"phi": phi, "V": V, "r": r, "min_increment": m, "bound_new": new, "bound_old": old, "long_run_rate": lr})
        worst_new, worst_old, worst_lr = min(worst_new, m / new), min(worst_old, m / old), min(worst_lr, m / lr)
        assert m >= new * (1 - 1e-9), (phi, V, r, m, new)
    res = {"cells": len(rows), "schedules_per_cell": 163, "min_ratio_increment_to_new_bound": worst_new,
           "min_ratio_increment_to_old_bound": worst_old, "min_ratio_increment_to_long_run_rate": worst_lr, "rows": rows}
    OUT.write_text(json.dumps(res, indent=1))
    print(f"lemma holds in all {len(rows)} cells x 163 schedules; min increment / new bound = {worst_new:.6f}, "
          f"/ old bound = {worst_old:.4f}, / long-run rate 1/(Omega+r) = {worst_lr:.4f}")
    bad = [x for x in rows if x["min_increment"] < x["long_run_rate"] * (1 - 1e-9)]
    print(f"cells where some increment is below the long-run rate 1/(Omega+r): {len(bad)} of {len(rows)}")
    for x in bad[:5]:
        print("  e.g.", {k: round(v, 5) for k, v in x.items()})


if __name__ == "__main__":
    main()
