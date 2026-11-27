# Overnight run, 26–27 November 2026

Started 22:00 EST on 26 November. This file is updated after every finished step. Everything written tonight is in this folder, plus the edits to the drafts listed under "Paper changes". Nothing is committed.

## Which drafts are live

| Draft | Status | Venue and format | How it differs |
| --- | --- | --- | --- |
| `kdd/submission/main.tex` | **Live, primary** | KDD 2027 research track, cycle 2 (February 2027). ACM `sigconf`, anonymous, 8 content pages + references + unlimited appendix | Full paper: theory interleaved with KuaiRec, OBD and Wikipedia evidence; proofs and extended related work in the appendix |
| `ciss/submission/main.tex` | **Live, practice round** | CISS 2027 (deadline expected early-to-mid December 2026). IEEEtran conference, 6 pages including references, not anonymous | Condensed from the KDD draft: keeps all theory with proof sketches in the body, compresses the evidence to one section, no appendix |
| `www/submission/main.tex` | Dead | WWW 2027 was dropped on 18 October (Dublin) | Frozen parent of the KDD draft. Not edited tonight |

The CISS draft was condensed from the KDD draft, so every shared statement changed tonight is changed in both.

## Shortcomings

Ranked as a sceptical KDD reviewer would raise them.

1. **The valid certificate is not usable, and the paper says so.** The headline theory (Theorems 2–4) gives confidence that is valid under persistence, but on the Wikipedia-calibrated worlds it eliminates nothing in 730 days and costs 441 against 37.8 mean regret. A reviewer reads this as "a correct theorem with no working algorithm". Part of the width is an avoidable choice: the mixing prior of the self-normalized bound is tied to the ridge regularizer (α = 1/N), which costs √(log det(J/α)) ≈ 20 standard errors when sensor noise is small. *Partly fixable tonight (T2, E1).*
2. **The regret theory for dependent rewards is conditional or conservative.** Theorem 4 (B1) is a realized-information rejection condition, not a regret bound. The only count-based statement is a one-line per-pull information bound for independent AR(1) arms, and Corollary 1 is a √T bound with a worst-case constant. No gap-dependent, logarithmic bound is stated, although the theory map (`research/correlated_arms`) has the ingredients (B1′). *Fixable tonight (T1).*
3. **The appendix refers to a "B1′ certificate" that the paper never defines** (two places in "Extended related work"). *Fixable tonight.*
4. **The simulations that test the bridge theory rest on 20 seeds per cell** (toy sweep) or 100 worlds (calibrated worlds), with no interval on the regret numbers. "85% of runs violated" from 20 seeds has a 95% interval of roughly 64–95%. *Fixable tonight (E1, E2).*
5. **Missing baselines in the mean-regret experiments.** (a) The obvious practitioner repair of iid confidence, inflating the radius by the long-run variance, is never run; a reviewer will ask why the innovation regression is needed. (b) Standard non-stationary bandits (sliding-window UCB, discounted UCB) and a Kalman posterior-sampling bandit appear only in the chronological KuaiRec panel, not in the controlled simulations where the truth is known. *Fixable tonight (E1, E2).*
6. **Experiments do not test the scaling the theory predicts.** No experiment varies persistence and compares the pull counts of the certified policy with the predicted constant. *Fixable tonight (T1 check, E2).*
7. **Real-data evaluation is mostly semi-synthetic or retrospective.** KuaiRec static and OBD use Bernoulli simulators with means estimated from logs; the only actual-log replay (OBD Men, propensity 1/34) is underpowered (10–16 clicks per trajectory); the chronological KuaiRec panel has three time windows and imputes missing cells with a same-day median; Wikipedia graphs use a later snapshot. The draft states all of this, but a reviewer will still count zero experiments with unbiased logged feedback at adequate power. *Not fixable tonight: needs KuaiRand (11 GB) or the ASOS experiment logs, both planned in `kdd/experiment_proposals.md`.*
8. **The practical certificates for the mean channel are either oracle or invalid.** Oracle and energy widths use the true simulated means; population and user quantile widths cover 47–90% of components marginally. No width in the paper is both data-driven and jointly valid. *Not fixable tonight; stated as open in the draft.*
9. **Known dynamics.** Every theorem assumes known AR orders, coefficients, Q_G and r. Fitted-model coverage is empirical only (5/100 violations at the fitted AR(20) check, 40/100 under joint misspecification). *Not fixable tonight; E1 adds fitted-model cells with more worlds.*
10. **Breadth against depth.** Four contributions, nine theoretical statements, three datasets and about fifteen experiments in 8 pages; several comparisons end "inconclusive". `kdd/README.md` already plans to cut to the certification-under-persistence story; that cut has not been made. *Owner's decision.*
11. **Dual submission.** CISS is archival (IEEE Xplore); the same content at KDD in February may be barred. Flagged in `ciss/README.md`. *Owner's decision.*
12. **Small inconsistencies between the drafts and the experiments.** The KDD body calls the scalar nuisance construction B1″ while its appendix mentions B1′ without definition. The CISS draft drops the scalar constructions but quotes the 0/100 result that was obtained with B1″, and attributes the 0.70 width to "the ellipsoid of Theorem 3", which was never run as a policy in that experiment (only its width was computed on random slates). *Fixable tonight after E1, which runs the ellipsoid as a policy.*

## Experiment plan

| Id | What | Fixes | Fits tonight? |
| --- | --- | --- | --- |
| T1 | Proof, written out: sharp per-pull information for independent AR(1) arms, scalar certificate (B1′), logarithmic gap-dependent mean-regret bound; numerical check of the lemma over random schedules | 2, 3, 6 | Yes (minutes) |
| T2 | Proof, written out: mixture prior decoupled from the ridge and shaped by the shock precision; finite grid of scales with a union bound ("multi-scale certificate") | 1 | Yes |
| E1 | Wikipedia-calibrated worlds (the setting of the paper's coverage figure), 200 worlds per cell: iid, long-run-variance-inflated iid, B1″, the Theorem 3 ellipsoid, the multi-scale certificate; SP-UCB and successive elimination; known and fitted dynamics | 1, 4, 5a, 12 | Yes (about 1 h at 2 processes) |
| E2 | Toy sweep (`certificates_under_persistence`), 100 seeds per cell instead of 20, with added baselines: long-run-variance iid, SW-UCB, D-UCB, Kalman posterior sampling, multi-scale certificate; mean regret and current-field loss | 4, 5, 6 | Yes (about 1.5 h at 2 processes) |
| E3 | ASOS feasibility check from `kdd/experiment_proposals.md` (lag-one autocorrelation of daily treatment–control differences) | 7 | Only if time remains; needs a public download |
| — | KuaiRand replay of certified pooling on logged clicks | 7 | No: 11 GB download and 5–7 days of work |
| — | Chronological Wikipedia rerun with dated links | 7 | No: needs dated link snapshots that are not cached |
| — | Jointly valid data-driven widths for the mean channel | 8 | No: open research problem |

Resource use: 2 processes, single-threaded BLAS, well under 2.5 GB. No heavy lock needed.

## Experiment log

### E0. Prototype: a coordinate-score polytope certificate (negative result)

Idea tried first: the N coordinate scores W_j = Σ_t u_{t,j} ε_t are scalar martingales, so N scalar mixture bounds |W_j| ≤ h_j hold jointly at a cost of log(N/δ) instead of N log T, and they give, for every direction v, |vᵀ(μ̂ − μ)| ≤ Σ_j |(J⁻¹v)_j| (h_j + αB). This is the exact feasible set of the event that B1″ relaxes by interval iteration, so it is never wider than B1″.

Command: `.venv/bin/python -I OVERNIGHT_2026-11-26/code/proto_widths.py` (seconds). Wikipedia-calibrated world, random 5-slates, known model, day 730, median full width of an arm interval:

| B1″ plug-in | Theorem 3 ellipsoid | Polytope | Pointwise ±2 sd |
| ---: | ---: | ---: | ---: |
| 1.74 | 0.70 | 0.68 | 0.07 |

Contrast half-width, best against second-best article (gap 0.135): polytope 0.72, ellipsoid 0.57. **The polytope removes B1″'s slack (1.74 → 0.68) but does not beat the ellipsoid**: the realized information matrix is far from diagonally dominant (median off-diagonal-to-diagonal ratio 1.78), so the ℓ1 geometry gives back what the smaller union bound saves. Not taken into the paper. The prototype also showed where the ellipsoid's width comes from (β ≈ 20), which led to T2.

### E1. Certificates on the Wikipedia-calibrated worlds, 200 worlds per cell

Commands (repo root, single-threaded BLAS):
`.venv/bin/python -I OVERNIGHT_2026-11-26/code/e1_certs_real.py --verify` (reproduces the October `runs.csv` exactly on worlds 0–4 for the iid and B1″ cells), then `... e1_certs_real.py --seeds 200 --jobs 2`. 7,200 runs, 67 minutes at 2 processes on a heavily loaded machine. Raw runs: `results/e1_runs.csv`; full tables: `results/tables_e1.md`; snapshot for the figure: `kdd/submission/data/real_dynamics_certificates_2026_11_26.csv`.

Setting: the paper's coverage-figure world (30 articles, 6 components, AR(7), Gaussian innovations, 730 days, slates of 5 or 10). Worlds 0–99 are the October worlds. New: 200 worlds; the long-run-variance iid radius; the Theorem 3 ellipsoid run as a policy (it had only been measured on random slates); the multi-scale certificate (T2); certified-contrast elimination for the two ellipsoids; lower-bound and contrast violations recorded as well as upper-bound ones.

SP-UCB, mean regret over 730 days (mean ± 1.96 SE) and runs with an upper-bound violation (95% Wilson):

| Certificate | Model | Slate 5: violations | Slate 5: regret | Slate 10: violations | Slate 10: regret |
| --- | --- | ---: | ---: | ---: | ---: |
| iid | — | 100/200 [43, 57]% | 37.0 ± 1.2 | 188/200 [90, 97]% | 45.0 ± 1.7 |
| iid radius with long-run variance | known | 0/200 [0, 1.9]% | 395.7 ± 2.5 | 0/200 | 349.1 ± 3.9 |
| B1″ scalar nuisance | known | 0/200 | 443.3 ± 7.6 | 0/200 | 464.1 ± 6.9 |
| Ellipsoid, prior = ridge (Theorem 3) | known | 0/200 | 603.9 ± 5.1 | 0/200 | 836.2 ± 6.9 |
| **Multi-scale ellipsoid (T2)** | known | 0/200 | **197.7 ± 4.4** | 0/200 | **182.5 ± 5.7** |
| iid radius with long-run variance | fitted | 0/200 | 316.7 ± 6.0 | 0/200 | 272.4 ± 5.9 |
| B1″ scalar nuisance | fitted | 0/200 | 462.0 ± 8.1 | 0/200 | 512.5 ± 24.4 |
| Ellipsoid, prior = ridge | fitted | 0/200 | 490.7 ± 9.0 | 0/200 | 607.3 ± 15.5 |
| **Multi-scale ellipsoid** | fitted | 0/200 | **148.2 ± 4.5** | 0/200 | **128.0 ± 5.0** |

Counting lower bounds too, the iid certificate is violated in 200/200 runs at both slate sizes; no other certificate has a violation of any kind (upper, lower, contrast) in any of its 200-world cells.

Successive elimination (slate 5; slate 10 is in `tables_e1.md`):

| Certificate | Model | Arms left of 30 | Median day of first drop | Regret | Best arm dropped |
| --- | --- | ---: | ---: | ---: | ---: |
| iid | — | 6.5 | 18 | 177 ± 4 | 0/200 (upper-bound violations in 146/200) |
| iid radius with long-run variance | known | 25.4 | 348 | 1051 ± 1 | 0/200 |
| B1″ | known | 30 | never | 1079 | 0/200 |
| Ellipsoid, prior = ridge | known | 26.8 | 259 | 1053 ± 1 | 0/200 |
| **Multi-scale** | known | **10.5** | **15** | **670 ± 6** | 0/200 |
| **Multi-scale** | fitted | **9.4** | **11** | **528 ± 11** | 0/200 |

At slate 10 the multi-scale certificate leaves 24.4 (known) and 20.9 (fitted) arms; the ridge ellipsoid and B1″ leave 30.

Terminal widths (SP-UCB, slate 5, known model): median arm interval 0.75 (multi-scale) against 1.21 (ridge ellipsoid) and 0.92 (B1″); best-against-second contrast half-width 0.20 against 0.53, with a true gap of 0.135. The median multiplier of the standard error is 9–10 for the multi-scale certificate against 19–20 for the ridge prior.

What it shows.
- **The paper's statement that valid certificates "are too wide to eliminate" was partly an artefact of tying the mixing prior to the ridge.** With the multi-scale prior the same theorem's certificate has 0/200 violations, 55% lower SP-UCB regret than B1″ (198 against 443), and under elimination it drops two thirds of the arms within two years, starting in the third week. It still does not separate the best from the second-best article in 730 days (half-width 0.20 against a gap of 0.135), and its regret is still about 5 times that of the invalid iid rule.
- **The simple long-run-variance repair is a strong baseline in this setting**: no violations in 200 worlds and lower SP-UCB regret than B1″ and the ridge ellipsoid. It has no validity proof under adaptive sampling; see E2b for where it breaks. The multi-scale certificate has about half its regret and eliminates far more.
- **The fitted model gives narrower certificates than the known model** (148 against 198) with no observed violation. Fitted coverage remains empirical: 0/200 bounds the failure rate below 1.9%; it does not prove validity.
- The iid numbers agree with the October ones within sampling error (October: 56/100 and 94/100; now 100/200 and 188/200), so the paper's "56–94%" becomes "50–94%".

### E2b. Scaling test of the logarithmic bound, and where the long-run-variance repair breaks

Command: `.venv/bin/python -I OVERNIGHT_2026-11-26/code/e2b_scaling.py 200 200000` (one process, 2.5 minutes). Output: `results/e2b_scaling.csv`, `results/tables_e2b.md`.

Five independent AR(1) arms, one best arm, gap 0.5, V = 1, r = 0.01, δ = 0.05, T = 200,000, 200 worlds per persistence level (the same worlds for every policy). Arm-level UCB with three radii. "Growth" is pulls at 200,000 divided by pulls at 20,000 (10 would be linear regret, 1 fully resolved).

| φ | Long-run variance + r | Innovation certificate (B1′): suboptimal pulls | growth | violations | Long-run-variance iid: pulls | growth | violations | iid: pulls | growth | violations | Theorem 1 count bound |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1.01 | 198 ± 8 | 1.08 | 1/200 | 530 ± 12 | 1.11 | 0/200 | 530 ± 12 | 1.11 | 0/200 | 2,050 |
| 0.5 | 3.01 | 397 ± 18 | 1.15 | 1/200 | 3,575 ± 62 | 1.44 | 7/200 | 1,222 ± 34 | 1.20 | 74/200 | 6,231 |
| 0.8 | 9.01 | 899 ± 49 | 1.23 | 1/200 | 31,576 ± 304 | 3.97 | 200/200 | 5,959 ± 220 | 1.83 | 200/200 | 19,468 |
| 0.9 | 19.01 | 1,652 ± 98 | 1.38 | 2/200 | 73,723 ± 407 | 6.81 | 200/200 | 21,654 ± 682 | 3.67 | 200/200 | 43,041 |
| 0.95 | 39.01 | 3,099 ± 186 | 1.51 | 1/200 | 100,769 ± 357 | 8.15 | 200/200 | 49,113 ± 1,124 | 6.14 | 200/200 | 94,596 |

What it shows.
- **The certified policy behaves as Theorem 1 says.** Its pulls stay inside the bound (by a factor of 10–30, so the bound is loose in constants), its violation rate is 0.5–1% against a nominal 5%, and its pulls grow from 198 to 3,099 as the long-run variance grows 39-fold: slower than proportionally (pulls ÷ long-run variance falls from 196 to 79), and far slower than (1 − φ)⁻², which is 400 at φ = 0.95.
- **Sample-mean confidence with an inflated radius is not a repair. This is a new negative result for the baseline, and it strengthens the paper's case.** At φ ≥ 0.8 both sample-mean policies have a violated bound in every world and near-linear growth of suboptimal pulls; the long-run-variance version is worse than the plain iid one because its wider radius explores more. A trace shows why: a suboptimal arm with mean 0.5 had sample mean 1.09 after 784 pulls. The learner stays on an arm while its readings are high and leaves when they are low, so the sample mean over-represents high excursions; the bias does not shrink like n^(−1/2). The innovation regression removes it because a reading predicted by the previous one adds little.
- This does not contradict E1, where the same repair had no violation in 200 worlds: there the horizon is 730 days with slates of 5–10, and the radius is wide relative to the bias. It does mean the repair has no claim to validity.

### E2. Certificates-under-persistence toy, 100 seeds per cell, with the missing baselines

Commands: `.venv/bin/python -I OVERNIGHT_2026-11-26/code/e2_toy.py --verify` (reproduces `coverage_runs_plugin.csv` on the checked worlds for the four unchanged policies), then `... e2_toy.py --config independent --seeds 100 --jobs 2` (9,600 runs, 72 minutes) and `... --config correlated --seeds 100 --jobs 2` (8,800 runs; started 00:32 and finished 08:56 because the laptop slept in between; about 75 minutes of compute). Raw runs: `results/e2_runs_independent.csv`, `results/e2_runs_correlated.csv`; all tables: `results/tables_e2.md`.

Setting: the October toy (20 arms in 4 components, AR(1), V = 1, sensor sd 0.1, T = 5,000, one-at-a-time or bursts of 25), seeds 0–19 identical to the October worlds. Added: 100 seeds; long-run-variance iid radius; multi-scale certificate; sliding-window UCB (window 200); discounted UCB (γ = 0.995); Kalman posterior sampling of the means (KTS); current-field loss; lower-bound violations.

Mean regret, independent shocks (standard errors at most 54; full ± in `tables_e2.md`):

| Burst | φ | iid | LRV iid | B1′ | B1″ | Multi-scale | KTS | SW-UCB | D-UCB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 354 | 354 | 314 | 298 | 617 | 409 | 1037 | 1033 |
| 1 | 0.5 | 449 | 610 | 374 | 377 | 644 | 421 | 1038 | 1035 |
| 1 | 0.9 | 552 | 811 | 550 | 532 | 710 | 500 | 1045 | 1022 |
| 1 | 0.97 | 651 | 988 | 674 | 710 | 743 | 639 | 1049 | 1032 |
| 25 | 0 | 374 | 374 | 321 | 315 | 615 | 451 | 1200 | 1154 |
| 25 | 0.5 | 388 | 576 | 469 | 472 | 830 | 667 | 1200 | 1153 |
| 25 | 0.9 | 643 | 914 | 794 | 733 | 998 | 922 | 1200 | 1148 |
| 25 | 0.97 | 743 | 1043 | 862 | 863 | 1041 | 974 | 1200 | 1146 |

What it shows.
- **The B2 failure rates hold up with 100 seeds.** With bursts of 25 the iid certificate has an upper-bound violation in 87/100 runs [79, 92]% at φ = 0.9 and 92/100 [85, 96]% at φ = 0.97 (October, 20 seeds: 85% and 95%). iid elimination drops the best arm in 36/100 [27, 46]% and 74/100 [65, 82]% of those runs (October: 45% and 90%, so the 20-seed figure at φ = 0.97 was high).
- **New: counted two-sidedly, iid confidence also fails without bursts.** With one-at-a-time sampling no upper bound is violated, as the October report said, but a lower bound is violated in 89/100 runs at φ = 0.5 and 100/100 at φ ≥ 0.9. The October conclusion "one-at-a-time sampling stays covered" was true only of upper bounds.
- **B1′ and B1″ are valid at their nominal level, not "never violated".** Counting lower bounds, they are violated in 0–4 of 100 runs per cell, consistent with δ = 0.05. The multi-scale certificate had no violation in any cell.
- **Negative result for the multi-scale certificate:** in this 20-arm toy with larger sensor noise it is wider than the scalar constructions (617 against 298–314 at φ = 0) because it still pays √N. Its advantage in E1 comes from small sensor noise and a long horizon. The paper says this in the appendix.
- **Forgetting baselines do not learn means.** SW-UCB and D-UCB stay at 1,020–1,200, near uniform play (1,178). D-UCB has the lowest current-field loss at φ = 0.97 without bursts (3,874 against 4,895 for iid pooling), the objective it targets.
- **Kalman posterior sampling is competitive on mean regret** (lowest point estimate at φ ≥ 0.9 without bursts, within sampling error of B1″) but has no certificate and degrades under bursts.
- **No valid certificate eliminates anything in 5,000 rounds** (all 20 arms kept in every cell, apart from B1″ dropping 0.2–0.3 arms on average at φ ≤ 0.5), and none drops the best arm.
- Correlated shocks: the same pattern, all 100 seeds complete in every cell. With bursts of 25 the iid certificate has an upper-bound violation in 82/100 runs at φ = 0.9 and 84/100 at φ = 0.97, and iid elimination drops the best arm in 33/100 and 72/100. Summed over the eight cells, B1″ has a violation (upper or lower) in 4 of 800 runs, the long-run-variance radius in 1 of 800, the multi-scale certificate in none. Mean regret at φ = 0.9 without bursts: B1″ 635, multi-scale 714, KTS 502, iid 682; at φ = 0.97 the multi-scale certificate (759) is ahead of B1″ (824).

### T1 check. Per-pull information lemma (supports the new Lemma 1)

Command: `.venv/bin/python -I OVERNIGHT_2026-11-26/code/t1_check.py` (2 s). Output in `results/t1_check.json`.

126 parameter cells (φ from 0 to 0.995, V ∈ {0.3, 1, 4}, r from 0 to 10) × 163 observation schedules each (consecutive, regular gaps, geometric gaps, mixed bursts). In every cell the smallest information increment was at least the proved bound (1 − φ)²/(q + r) (minimum ratio 1.000000, attained). It was also at least the long-run rate 1/(Ω + r) in every cell, which is sharper when r > 0; that sharper constant is **not proved** (the natural induction fails, see `derivations.md`).

### E3. ASOS feasibility check (for the owner's planned experiment 1; not used in the paper)

Commands: download of the public file `asos_digital_experiments_dataset.csv` (2.7 MB, OSF node 64jsb, SHA-256 `aa0cc3f8…51ce22`) into the git-ignored `data/asos/`; then `.venv/bin/python -I OVERNIGHT_2026-11-26/code/e3_asos_feasibility.py` (1 s). Outputs: `results/tables_e3.md`, `results/e3_asos_series.csv`.

The file has 78 experiments and 396 experiment × variant × metric series of cumulative counts, means and variances at 12-hour or daily checkpoints. The check in `kdd/experiment_proposals.md` asked for the lag-one autocorrelation of daily treatment–control differences, with "go" if the median |φ| exceeds 0.2. The series are cumulative user-level statistics, so the check was done on the score process that sequential tests assume has independent increments.

| Checkpoints | Metric | Series | Median lag-1 autocorrelation of standardized score increments | Share with autocorrelation > 0.2 | Median variance of standardized increments (1 under the iid model) |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 1 | 86 | −0.03 | 6% | 2.9 |
| All | 2 | 60 | −0.06 | 12% | 21.5 |
| All | 3 | 61 | −0.24 | 8% | 16.2 |
| All | 4 | 65 | −0.20 | 6% | 28.9 |
| Daily only | 1 | 63 | −0.05 | 8% | 2.9 |
| Daily only | 2–4 | 29–36 | −0.19 to −0.31 | 4–14% | 7.8–31.4 |

What it shows: **the proposed "positive day-to-day carryover" story does not appear on ASOS in this form.** Autocorrelation of the increments is near zero for metric 1 and negative for metrics 2–4, so B2's inflation factor (which needs positive autocorrelation) is not the mechanism. The increments are, however, far more variable than the independent-increment model allows (variance ratio 2.9 for metric 1, 8–31 for the others), most likely because the metrics are user-level totals that keep changing after a user enters the test. This is a rough check: the standardization divides by information increments that are sometimes small, and 3–20% of steps were dropped because the nominal information decreased. Verdict: the ASOS experiment needs a redesign around the accumulating-metric variance, not AR persistence, before it can be the paper's A/B-testing application.

## Paper changes

All edits are in the working tree, uncommitted. Both drafts were rebuilt with `~/.local/bin/tectonic -X compile main.tex` and build without errors or undefined references.

### `kdd/submission/main.tex` (16 pages; main text still ends on page 8)

| Where | Change | Reason |
| --- | --- | --- |
| Abstract | "iid certificates fail in 56–94% of runs, while innovation certificates show no failures but are too wide to eliminate" became "fail in 50–94% … no failures in 200 worlds; a multi-scale mixing prior halves their regret and lets them eliminate up to two thirds of the arms, though not separate the best two" | E1; the old claim was no longer true of the best valid certificate |
| Introduction, contribution 3 | Same correction | E1 |
| §4.1, after Theorem 4.3 | Per-pull information constant sharpened from (1 − φ)²/(V + r) to (1 − φ)²/(q + r), with a pointer to the new logarithmic bound; B1′ named | T1; shortcomings 2 and 3 |
| §4.1, "vector confidence set" paragraph | States that the mixing prior need not equal the ridge and introduces the multi-scale certificate; B1″ kept | T2; shortcoming 1 |
| §4.2, "Wikipedia-calibrated worlds" and the two following paragraphs | Rewritten with the 200-world rerun: five certificates, upper-bound and any-bound violations, regret, arms kept under elimination, terminal widths and multipliers | E1; shortcomings 1, 4, 5a, 12 |
| Figure 2 and caption | Rebuilt from the new snapshot: six series, Wilson intervals on violations, ±1.96 SE on regret | E1 |
| §4.2, new paragraph "Inflating the iid radius is not a repair" | Scaling test: sample-mean UCB with a long-run-variance radius fails in 200/200 worlds at φ ≥ 0.8 with near-linear suboptimal pulls; the certified policy stays inside Theorem C.4 | E2b; shortcomings 5a and 6 |
| §7, rule 3 and conclusion | Rule 3 warns against inflating an iid radius; the conclusion says the multi-scale certificate eliminates most arms at five times the regret of invalid iid confidence | E1, E2b |
| Appendix A, after Proposition A.1 | The (1 − φ)⁻² remark now points to the lemma | Consistency |
| Appendix B, proof of Theorem 4.3 | The inline AR(1) argument replaced by a reference to the lemma | Consistency |
| **New Appendix C, "Tighter valid certificates"** | Proposition C.1 (multi-scale mixture), Lemma C.2 (per-pull information), Proposition C.3 (scalar certificate B1′), Theorem C.4 (logarithmic mean regret), all with proofs; the unproved sharper constant 1/(Ω + r) is stated as numerically supported only | T1, T2 |
| Appendix D, Wikipedia protocol | Describes the 200-world rerun, the certificate parameters and the contrast elimination rule | Reproducibility |
| Appendix E (extended related work) | The two mentions of "B1′" now cite Proposition C.3; the "√(N log T) width … main open problem" sentence now says Proposition C.1 removes the logarithmic factor but not √N | Shortcoming 3 |
| Appendix F | New Table "Wikipedia-calibrated worlds" (all nine certificate–model cells), Table "Independent AR(1) arms", and Table plus paragraph "Baselines in the controlled toy" | E1, E2b, E2 |
| §4.2, toy elimination sentence | "Valid elimination … eliminates nothing through 20,000 rounds" replaced by the 100-seed numbers (best arm dropped by iid elimination in 36/100 and 74/100 runs; no valid certificate drops it or eliminates within 5,000 rounds) | E2; shortcoming 4 |

Other files: `kdd/submission/build_figures.py` (coverage figure now reads the new snapshot and draws six series; colours are the first six slots of the dataviz reference palette with distinct marker shapes; the palette validator could not be run because `node` is not installed), `kdd/submission/data/real_dynamics_certificates_2026_11_26.csv` (new; ignored by the root `.gitignore`, needs `git add -f`), `kdd/submission/figures/coverage_cost.pdf` (rebuilt), `kdd/submission/figures/policy_controls.pdf` (rewritten by the same script from the unchanged October snapshot), `kdd/submission/README.md` (change notes appended). `source_manifest.json` was not edited: it lists October sources, and tonight's sources are listed here instead.

### `ciss/submission/main.tex` (6 pages, the limit; about half of page 6 free)

| Where | Change | Reason |
| --- | --- | --- |
| Abstract and conclusion | Same corrections as the KDD draft | Consistency |
| After Theorem 3 | The multi-scale mixture certificate, stated in one sentence with its radius | T2 |
| After Theorem 4 | New Proposition 2 (independent AR(1) arms) with a proof sketch; replaces the one-line (1 − φ)²/(V + r) remark. Temporal inflation and the AR(2) schedule comparison are now Propositions 3 and 4 | T1 |
| "Coverage on calibrated worlds" | 200-world numbers; each number is attributed to the certificate that produced it (the earlier text credited the ellipsoid of Theorem 3 with a result obtained with the scalar nuisance construction); new sentence on the long-run-variance radius | E1, E2b; shortcoming 12 |
| Fig. 2 and caption | Copied from the KDD draft | Consistency |

Also `ciss/submission/README.md` (change notes appended).

### Not edited

`www/submission/` (dead draft), every `CLAUDE.md`, `research/` (the theory notes are the owner's; the new proofs are in `derivations.md` here and should be merged into `research/correlated_arms/README.md` by the owner), `experiments/` (existing code is imported, not modified).

## Still open

**Not finished or not attempted.**
- No longer-horizon run of E1 (how many years until a valid certificate separates the two best articles). Planned, not started: it would have exceeded two processes alongside E2.
- The correlated-shock toy results (E2) are complete and in the tables here, but only summarized in one sentence in the KDD appendix; the appendix table shows independent shocks.
- The overnight run was interrupted by a usage limit between about 23:30 and 08:54; the queued jobs ran on their own and all finished. No experiment was left incomplete.
- `source_manifest.json` in `kdd/submission` was not extended with tonight's result files.
- The palette of the rebuilt coverage figure was not run through the dataviz validator (`node` is not installed).

**Not proved.**
- The sharper per-pull constant 1/(Ω + r) for r > 0 (derivations.md, T1(d)). Numerically it held in all 126 × 163 tested cases. The paper states it as unproved.
- Validity of anything with fitted dynamics. 0/200 violations bounds the failure rate below 1.9% in that one calibrated world; it is not a theorem.
- A per-pull information bound with correlated shocks, and any certificate that avoids the √N of an all-direction set under correlated shocks. The multi-scale certificate removes the logarithmic factor only.
- The proofs in `derivations.md` were written and checked by one agent in one night. Lemma 1 is also checked numerically; Proposition 2 and Theorem 1 are short, but the owner should read them before submission.

**Only the owner can supply or decide.**
- Whether the CISS submission goes ahead given KDD's dual-submission rule (the new Proposition 2 and the multi-scale certificate now appear in both drafts), and the CISS author block.
- Whether to cut the KDD paper to the certification story, as `kdd/README.md` planned. Tonight's results make that story stronger: a valid certificate that acts, a logarithmic bound, and a demonstration that the obvious repair fails.
- Unbiased logged-feedback evidence (KuaiRand, 11 GB) and a redesigned A/B-testing experiment; E3 shows the ASOS design as proposed will not show positive carryover.
- Merging `derivations.md` into `research/correlated_arms/README.md`, and updating the October statements there and in `experiments/simulations/certificates_under_persistence/README.md` that B1′/B1″ are "never violated" and that one-at-a-time sampling "stays covered" (both hold for upper bounds only).
- `git add -f kdd/submission/data/real_dynamics_certificates_2026_11_26.csv` (ignored by the root `.gitignore`), and whether to keep the downloaded `data/asos/` file (check its licence before redistributing).
