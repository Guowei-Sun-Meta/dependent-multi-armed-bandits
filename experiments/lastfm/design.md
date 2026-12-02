# HetRec 2011 Last.fm: Social-Graph Alignment & Setting B Design

1 December 2026. Implements Proposal 4 of `kdd/experiment_proposals.md` and resolves Finding 1 of `CLAUDE.md` (KuaiRec's social graph covered only 80 of 1,411 evaluation users with 47 edges, leaving explicit user-declared friendship untested).

## Data & Leakage-Free Construction

- **Source**: HetRec 2011 Last.fm (`data/lastfm/`, 1,892 users, 17,632 artists, 12,717 bidirectional friendships, 92,834 user–artist listening weights, 186,479 tag assignments).
- **Evaluation Matrix ($M$)**: Top $K = 100$ artists by distinct listeners; active users with $\ge 5$ listened top-100 artists. Continuous preference $M_{u,i} = \min(\log(1 + w_{u,i}) / \log(1 + q_{0.99}), 1) \in [0, 1]$ (0 if unlistened), plus binary indicator $M^{\text{bin}}_{u,i} \in \{0, 1\}$ for Phase 1 sensitivity.
- **Held-Out Calibration Matrix ($M_{\text{hold}}$)**: Artists ranked $101\text{--}300$ (disjoint from $M$) supply leakage-free `cal90` cluster-width calibration.
- **User Graphs (zero evaluation-item leakage)**:
  1. `U-social`: Explicit bidirectional Last.fm friendships from `user_friends.dat`.
  2. `U-colisten`: Union-10NN cosine graph built strictly on artists ranked $> 300$.
  3. `U-tag`: Union-10NN cosine graph on user tag profiles over artists ranked $> 300$.
  4. `~rewired`: Degree-preserving edge-swap configuration nulls for each graph.

## Phase 1 & Setting B Protocol

1. **Phase 1 Alignment**: Scaled Laplacian smoothness quotient (mean degree 1, so random $\approx 1$), double-centered personal-taste edge correlation, and choice regret after $(I + 10L)^{-1}$ smoothing.
2. **Setting B Multi-User Bandits**: Held-out 50% user split (`seed = 20261009`), 8 instances $\times$ $n = 250$ test users $\times$ $K = 100$ artists, $T = 75{,}000$ rounds (3.0 pulls per user–artist pair, matching KuaiRec Setting B's 3.3 density) with common random numbers across per-user Beta TS (`ts_ind`), global Beta TS (`ts_one`), complete-graph empirical-Bayes Gaussian TS (`graph_ts` complete), user-graph Gaussian TS (`U-social`, `U-social~rewired`, `U-colisten`, `U-tag`), and certified user-cluster pooling (`sp_klucb_user` with `oracle`, `cal90`, and `none` widths vs. matched `klucb_ind`).
