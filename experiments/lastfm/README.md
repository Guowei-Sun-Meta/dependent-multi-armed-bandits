# HetRec 2011 Last.fm: Social-Graph Alignment & Setting B Report

1 December 2026. Resolves `CLAUDE.md` Finding 1 (KuaiRec's social graph covered only 80 of 1,411 evaluation users with 47 edges) and implements Proposal 4 of `kdd/experiment_proposals.md`. Design: [design.md](design.md); code: [code/run_lastfm.py](code/run_lastfm.py); outputs: [results/](results).

## Findings

1. **Explicit user friendships carry real homophily (`U-social`, 1,446 active users, 9,780 friendship edges).** Smoothness quotient on top-100 artist preferences is **0.853** versus **0.982** for its degree-preserving rewiring (0.792 vs. 0.929 on binary listening indicators), double-centered personal-taste edge correlation is **0.2481** versus **0.0521** rewired (4.8×), and choice loss under $(I + 10L)^{-1}$ smoothing is **0.157** versus **0.274** rewired.
2. **Social friendships still trail empirical-Bayes shrinkage in bandits, while niche co-listening beats it.** Across 8 Setting B instances ($n = 250$ held-out users $\times$ $K = 100$ artists, $T = 75{,}000$, 3.0 pulls per pair):
   - Social-graph Gaussian TS (`U-social`, **0.776** [0.754, 0.798] of per-user Beta TS) edges its rewiring (**0.803** [0.790, 0.817], $-3.4\%$) and loses to graph-free complete-graph shrinkage (**0.554** [0.541, 0.567]).
   - **Behavioral co-listening on held-out artists (`U-colisten`, quotient 0.774, double-centered correlation 0.2836) reaches 0.492 [0.477, 0.507], beating population shrinkage by 11.2% [8.9%, 13.5%]**—identifying strong genre/taste clustering (correlation $\approx 0.28$ vs. $0.02$ on KuaiRec) as the regime where a user graph genuinely outperforms empirical-Bayes shrinkage.
3. **Certification protects against misspecified social clusters.** Uncertified social cluster pooling (`sp_klucb_user` `none`) degrades to **1.278×** per-user TS (**1.194×** matched `klucb_ind`), `cal90` calibration prevents the blow-up (**1.003×** `klucb_ind`), and oracle widths reduce regret to **0.901×** `klucb_ind` on `U-social` (vs. **0.934×** rewired) and **0.846×** on `U-colisten`.

## Phase 1 Alignment (`results/alignment_summary.csv`)

| Graph | Null | Edges | Smoothness Quotient | Binary Quotient | Taste Corr. (DC) | Smoothing Loss ($\lambda=10$) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `U-social` (friendships) | real | 9,780 | **0.853** | 0.792 | **0.2481** | **0.157** |
| `U-social` | rewired | 9,780 | 0.982 | 0.929 | 0.0521 | 0.274 |
| `U-colisten` (held-out artists) | real | 10,414 | **0.774** | 0.765 | **0.2836** | **0.176** |
| `U-colisten` | rewired | 10,414 | 1.044 | 1.034 | -0.0012 | 0.497 |
| `U-tag` (held-out tags) | real | 9,498 | **0.886** | 0.877 | **0.1400** | **0.203** |
| `U-tag` | rewired | 9,498 | 1.009 | 0.988 | 0.0081 | 0.372 |

## Setting B Multi-User Bandits (`results/setting_b_summary.csv`)

| Policy | Graph | Width / $\lambda$ | Regret / `ts_ind` (95% CI) | Regret / `klucb_ind` |
| --- | --- | --- | ---: | ---: |
| Per-user Beta TS (`ts_ind`) | — | — | 1.000 [1.000, 1.000] | 0.934 |
| Global Beta TS (`ts_one`) | — | — | 1.133 [1.119, 1.147] | 1.058 |
| Per-user KL-UCB (`klucb_ind`) | — | — | 1.070 [1.067, 1.074] | 1.000 |
| Empirical-Bayes shrinkage (`graph_ts`) | `complete` | 10.0 | **0.554** [0.541, 0.567] | **0.517** |
| User-graph TS (`graph_ts`) | `U-social` | 10.0 | 0.776 [0.754, 0.798] | 0.725 |
| User-graph TS (`graph_ts`) | `U-social~rewired` | 10.0 | 0.803 [0.790, 0.817] | 0.751 |
| User-graph TS (`graph_ts`) | `U-tag` | 10.0 | 0.708 [0.687, 0.730] | 0.662 |
| **User-graph TS (`graph_ts`)** | **`U-colisten`** | **10.0** | **0.492 [0.477, 0.507]** | **0.459** |
| Certified cluster (`sp_klucb_user`) | `U-social` | `oracle` | 0.964 [0.958, 0.971] | 0.901 |
| Certified cluster (`sp_klucb_user`) | `U-social~rewired` | `oracle` | 1.000 [0.994, 1.005] | 0.934 |
| Certified cluster (`sp_klucb_user`) | `U-social` | `cal90` | 1.073 [1.068, 1.079] | 1.003 |
| Uncertified cluster (`sp_klucb_user`) | `U-social` | `none` | 1.278 [1.265, 1.292] | 1.194 |
| Certified cluster (`sp_klucb_user`) | `U-colisten` | `oracle` | 0.905 [0.897, 0.914] | 0.846 |
