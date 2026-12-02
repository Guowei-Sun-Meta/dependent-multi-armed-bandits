#!/usr/bin/env python3
"""Rebuild manuscript vector figures from the included result snapshots."""
from pathlib import Path
import csv
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
                     'axes.labelsize': 8, 'axes.titlesize': 8, 'legend.fontsize': 7,
                     'xtick.labelsize': 7, 'ytick.labelsize': 7,
                     'pdf.fonttype': 42, 'ps.fonttype': 42,
                     'axes.spines.top': False, 'axes.spines.right': False})
(HERE / 'figures').mkdir(exist_ok=True)


def wilson_ci_pct(k_succ: float, n: int, z: float = 1.959963984540054):
    p = k_succ / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt(max(p * (1.0 - p) / n + z * z / (4.0 * n * n), 0.0))
    return max(0.0, (center - half) * 100.0), min(100.0, (center + half) * 100.0)


# 1. Coverage and cost on the Wikipedia-calibrated worlds (200 worlds per cell)
with (HERE / 'data/real_dynamics_certificates_2026_11_26.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if r['policy'] == 'sp']
series = [('known', 'iid', 'IID', '#257de0', 'o'),
          ('known', 'lrv', 'IID, long-run variance', '#f47230', 's'),
          ('known', 'plugin', 'Scalar nuisance (B1$\'\'$)', '#00b894', '^'),
          ('known', 'ell', 'Ellipsoid, ridge prior', '#f2a600', 'D'),
          ('known', 'ms', 'Multi-scale, known model', '#ee7fac', 'v'),
          ('fitted', 'ms', 'Multi-scale, fitted model', '#008a17', 'P')]
fig, axes = plt.subplots(2, 1, figsize=(3.35, 3.9), layout='constrained')
step = 0.14
for k in (5, 10):
    for j, (model, cert, label, color, marker) in enumerate(series):
        row = next(r for r in rows if int(r['budget']) == k and r['model'] == model and r['cert'] == cert)
        x = (0 if k == 5 else 1) + (j - 2.5) * step
        y = float(row['failure_rate']) * 100
        err = [[y - float(row['ci_low']) * 100], [float(row['ci_high']) * 100 - y]]
        axes[0].errorbar(x, y, yerr=err, color=color, fmt=marker, ms=4, capsize=2, lw=1,
                         label=label if k == 5 else None)
        m, se = float(row['mean_regret']), float(row['regret_se'])
        axes[1].bar(x, m, width=step - 0.025, color=color)
        axes[1].errorbar(x, m, yerr=1.96 * se, color='#191919', fmt='none', capsize=1.5, lw=0.8)
axes[0].set(ylabel='Runs with violations (%)', ylim=(-4, 106))
axes[1].set(ylabel='Cumulative mean regret')
fig.legend(*axes[0].get_legend_handles_labels(), loc='outside upper center', ncols=2, frameon=False,
           handletextpad=0.3, columnspacing=1.0)
for ax in axes:
    ax.set_xticks([0, 1], ['Slate size 5', 'Slate size 10'])
    ax.grid(axis='y', alpha=.18)
    ax.set_axisbelow(True)
fig.savefig(HERE / 'figures/coverage_cost.pdf', metadata={'Title': 'Confidence validity and regret cost'})
plt.close(fig)

# 2. Chronological KuaiRec paired policy controls
with (HERE / 'data/kuairec_chronological_contrasts.csv').open() as f:
    rows = [r for r in csv.DictReader(f) if int(r['budget']) == 5 and r['policy'] == 'st_ucb']
refs = [('ts_iid', 'IID TS'), ('ar_ucb', 'Temporal UCB'), ('st_ucb_rewired', 'Rewired graph'),
        ('st_ucb_nograph', 'Common factor'), ('last_value', 'Last value')]
fig, ax = plt.subplots(figsize=(3.35, 2.05), layout='constrained')
for i, (key, label) in enumerate(refs):
    row = next(r for r in rows if r['reference'] == key)
    y = float(row['relative_difference']) * 100
    lo, hi = float(row['ci_low']) * 100, float(row['ci_high']) * 100
    ax.errorbar(y, i, xerr=[[y - lo], [hi - y]], fmt='o', color='#226384', capsize=2, ms=4)
ax.axvline(0, color='#666666', lw=.8, ls='--')
ax.set_yticks(range(len(refs)), [v for _, v in refs])
ax.invert_yaxis()
ax.set(xlabel='Joint UCB relative loss difference (%)', xlim=(-74, 68))
ax.set_xticks([-60, -30, 0, 30, 60])
ax.grid(axis='x', alpha=.18)
fig.savefig(HERE / 'figures/policy_controls.pdf', metadata={'Title': 'Chronological KuaiRec paired policy controls'})
plt.close(fig)

# 3. Companion figure: 200-world predictable contrasts & HetRec Last.fm Setting B
if (HERE / 'data/predictable_contrast_200w.csv').exists() and (HERE / 'data/lastfm_setting_b.csv').exists():
    with (HERE / 'data/predictable_contrast_200w.csv').open() as f:
        pc_rows = list(csv.DictReader(f))
    with (HERE / 'data/lastfm_setting_b.csv').open() as f:
        lf_rows = list(csv.DictReader(f))

    fig = plt.figure(figsize=(7.0, 2.55), layout='constrained')
    sub_left, sub_right = fig.subfigures(1, 2, width_ratios=[1.28, 1.0], wspace=0.03)
    ax_a, ax_b = sub_left.subplots(1, 2)
    ax_c = sub_right.subplots(1, 1)

    horizons = [730, 1460, 2920]
    x_pos = [0, 1, 2]
    x_labels = ['2 yr', '4 yr', '8 yr']
    pc_styles = [
        ('known', 'ms', 'MS, known', '#ee7fac', 'v', '-'),
        ('fitted', 'ms', 'MS, fitted', '#008a17', 'P', '--'),
        ('known', 'pred', 'Pred (B1$\'\'\'$), known', '#257de0', 'o', '-'),
        ('fitted', 'pred', 'Pred (B1$\'\'\'$), fitted', '#f47230', 's', '--'),
    ]

    ax_a.axhline(6.62, color='#444444', lw=1.0, ls=':', zorder=1)
    ax_a.text(0.02, 6.46, r'All-dir. $\chi^2_{30}$ floor (6.62)', fontsize=6.5, color='#333333', va='top')

    for model, kind, label, color, marker, ls in pc_styles:
        sub = [next(r for r in pc_rows if r['model'] == model and int(r['horizon']) == h) for h in horizons]
        mults = [float(r[f'mult_{kind}']) for r in sub]
        ax_a.plot(x_pos, mults, color=color, marker=marker, ls=ls, lw=1.2, ms=4.0, label=label)

        seps = [float(r[f'sep_{kind}_pct']) for r in sub]
        n_seeds = int(sub[0]['seeds'])
        yerr_lo, yerr_hi = [], []
        for s in seps:
            lo, hi = wilson_ci_pct(round(s * n_seeds / 100.0), n_seeds)
            yerr_lo.append(max(0.0, s - lo))
            yerr_hi.append(max(0.0, hi - s))
        jit = {'MS, known': -0.045, 'MS, fitted': -0.015,
               'Pred (B1$\'\'\'$), known': 0.015, 'Pred (B1$\'\'\'$), fitted': 0.045}[label]
        xj = [x + jit for x in x_pos]
        ax_b.errorbar(xj, seps, yerr=[yerr_lo, yerr_hi], color=color, marker=marker, ls=ls,
                      lw=1.1, ms=3.8, capsize=1.8, label=label)

    ax_a.set_xticks(x_pos, x_labels)
    ax_a.set(ylabel='Top-two half-width (× SE)', ylim=(5.0, 7.5), title='(a) Breaking the √N floor')
    ax_a.grid(axis='y', alpha=.18)
    ax_a.set_axisbelow(True)

    ax_b.set_xticks(x_pos, x_labels)
    ax_b.set(ylabel='Worlds separated (%)', ylim=(-5, 107), xlim=(-0.2, 2.2),
             title='(b) Top-two separation')
    ax_b.text(2.12, 4, 'Median −42%\n4.3→2.5 yr (known)\n2.7→1.6 yr (fitted)',
              ha='right', va='bottom', fontsize=6.2, color='#222222',
              bbox=dict(boxstyle='round,pad=0.22', fc='#f7f7f7', ec='#dddddd', lw=0.6))
    ax_b.grid(axis='y', alpha=.18)
    ax_b.set_axisbelow(True)

    sub_left.legend(*ax_a.get_legend_handles_labels(), loc='outside upper center', ncols=2,
                    frameon=False, fontsize=6.8, handlelength=1.8, handletextpad=0.35, columnspacing=1.1)

    # Panel (c): Last.fm Setting B
    lf_items = [
        ('sp_klucb_user', 'U-social', 'none', 'Social cluster, zero width', '#d9534f', 's'),
        ('ts_one', '-', '-', 'Global Beta TS', '#777777', 'd'),
        ('sp_klucb_user', 'U-social', 'cal90', 'Social cluster, cal90', '#226384', '^'),
        ('sp_klucb_user', 'U-social', 'oracle', 'Social cluster, oracle', '#226384', 'o'),
        ('sp_klucb_user', 'U-colisten', 'oracle', 'Co-listen cluster, oracle', '#226384', 'o'),
        ('graph_ts', 'U-social~rewired', '10.0', 'Social TS, rewired', '#888888', 'o'),
        ('graph_ts', 'U-social', '10.0', 'Social TS, friendships', '#257de0', 'o'),
        ('graph_ts', 'U-tag', '10.0', 'Tag-graph TS (held-out)', '#257de0', 'o'),
        ('graph_ts', 'complete', '10.0', 'EB shrinkage (complete)', '#f2a600', 'D'),
        ('graph_ts', 'U-colisten', '10.0', 'Co-listen TS (held-out)', '#008a17', 'P'),
    ]
    eb_row = next(r for r in lf_rows if r['policy'] == 'graph_ts' and r['graph'] == 'complete')
    eb_val = float(eb_row['ratio_to_ts_ind'])
    ax_c.axvline(1.0, color='#666666', lw=0.8, ls='--')
    ax_c.axvline(eb_val, color='#d48e00', lw=0.8, ls=':')

    for idx, (pol, gr, par, lbl, col, mk) in enumerate(lf_items):
        row = next(r for r in lf_rows if r['policy'] == pol and r['graph'] == gr and r['param'] == par)
        val = float(row['ratio_to_ts_ind'])
        lo = float(row['ratio_ts_ci95_lo'])
        hi = float(row['ratio_ts_ci95_hi'])
        ax_c.errorbar(val, idx, xerr=[[max(0.0, val - lo)], [max(0.0, hi - val)]],
                      fmt=mk, color=col, capsize=2, ms=4.0, lw=1.0)

    ax_c.set_yticks(range(len(lf_items)), [lbl for *_, lbl, _, _ in lf_items])
    ax_c.invert_yaxis()
    ax_c.set(xlabel='Regret / per-user Beta TS', xlim=(0.42, 1.35),
             title='(c) Last.fm Setting B (8 instances)')
    ax_c.set_xticks([0.5, 0.75, 1.0, 1.25])
    ax_c.grid(axis='x', alpha=.18)
    ax_c.set_axisbelow(True)
    ax_c.annotate('−11.2% vs.\nshrinkage', xy=(0.492, 9), xytext=(0.61, 8.65),
                  fontsize=6.3, color='#006b12',
                  arrowprops=dict(arrowstyle='->', color='#006b12', lw=0.7, shrinkA=1, shrinkB=3))

    fig.savefig(HERE / 'figures/pred_lastfm.pdf',
                metadata={'Title': 'Predictable contrast certificates and Last.fm user-graph benchmarks'})
    plt.close(fig)
    print('Built three vector figures from included CSV snapshots.')
else:
    print('Built two vector figures from included CSV snapshots.')
