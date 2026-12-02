# KDD 2027 submission draft

Converted on 18 October 2026 from the WWW draft (`www/submission`, final state at commit `ab4139a`). The content follows the [KDD 2027 research-track call](../README.md#call-for-papers-research-track).

| Artifact | Purpose |
| --- | --- |
| [main.tex](main.tex) / `main.pdf` | Anonymous ACM `sigconf,anonymous,review` paper; 8 content pages limit |
| [references.bib](references.bib) | Bibliography |
| [build_figures.py](build_figures.py), [data/](data/), [figures/](figures/) | Vector figure generator (`coverage_cost.pdf`, `policy_controls.pdf`, `pred_lastfm.pdf`) and CSV snapshots |
| [build_and_verify.sh](build_and_verify.sh) | One-step figure rebuild, Tectonic compile, and 8-page / reference / overfull-box audit |
| [source_manifest.json](source_manifest.json) | SHA-256 checksums of the experiment snapshots behind the numerical claims |

Compile and audit from this directory with `./build_and_verify.sh` (or `tectonic -X compile --keep-logs main.tex`, with tectonic at `~/.local/bin`).

## Changes from the WWW draft

1. Conference metadata, header comments and title: "Web Bandits" became "Bandits on Logged Platform Data".
2. The page-1 paragraph "Relevance to the Web", which the WWW call required, is now "Why this is a data-mining problem": the same facts, framed as graph mining, time-series estimation and sequential inference on logged data, without the WWW track statement.
3. "Web platforms" became "online platforms"; "WWW systems" became "platform systems"; the related-work heading "Confidence and Web evaluation" became "Confidence and evaluation on logged data".
4. The reproducibility statement promises an anonymized repository at submission, as the call recommends.
5. The three related-work paragraphs cite the core papers of the 2024–2026 scan ([kdd/related_work_abstracts.md](../related_work_abstracts.md)), and Appendix E ("Extended related work, 2024–2026") positions the paper against them by theme.

## Changes on 26–27 November 2026 (overnight run)

Details, commands and tables are in [OVERNIGHT_2026-11-26/PROGRESS.md](../../OVERNIGHT_2026-11-26/PROGRESS.md); proofs are in [OVERNIGHT_2026-11-26/derivations.md](../../OVERNIGHT_2026-11-26/derivations.md).

1. **Appendix C "Tighter valid certificates"**: multi-scale mixture certificate (Proposition C.1), sharp per-pull information lemma for independent AR(1) arms, scalar certificate B1′ and logarithmic mean-regret bound.
2. **Coverage and cost on the Wikipedia-calibrated worlds rerun with 200 worlds per cell** (`data/real_dynamics_certificates_2026_11_26.csv`, `figures/coverage_cost.pdf`).
3. **Paragraph "Inflating the iid radius is not a repair"** and Appendix Table "Independent AR(1) arms", plus 20-arm AR(1) toy baselines.

## Changes on 1 December 2026

1. **Exact AR(1) per-pull lower bound & spectral misspecification guarantee (Appendix C)**: tightened independent AR(1) per-pull information bound to $(\Omega_i+r)^{-1}\le u_t^2\le(q_i+r)^{-1}$ (`Lemma~\ref{lem:pull}`, `Theorem~\ref{thm:log}`), proved predictable residual-steering contrast certificates (`Proposition~\ref{prop:pred}`, B1$'''$), and derived anytime-valid confidence inflation under spectral nuisance error (`Proposition~\ref{prop:misspec}`).
2. **200-world predictable-contrast confirmation & HetRec 2011 Last.fm benchmark**: confirmed predictable contrasts across 200 Wikipedia-calibrated worlds (`data/predictable_contrast_200w.csv`, Table F.7) and benchmarked explicit friendships against held-out niche co-listening across 8 Setting B instances on Last.fm (`data/lastfm_setting_b.csv`, Table F.8).
3. **Companion vector figure (`figures/pred_lastfm.pdf`) & verification script (`build_and_verify.sh`)**: added 3-panel vector figure (`Figure~\ref{fig:pred-lastfm}`) to `build_figures.py` and updated `source_manifest.json` SHA-256 checksums.
