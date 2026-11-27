# KDD 2027 submission draft

Converted on 18 October 2026 from the WWW draft (`www/submission`, final state at commit `ab4139a`). The content is unchanged except where noted; the format follows the [KDD 2027 research-track call](../README.md#call-for-papers-research-track).

| Artifact | Purpose |
| --- | --- |
| [main.tex](main.tex) / `main.pdf` | Anonymous ACM `sigconf,anonymous,review` paper; 8 content pages, 12 pages total at the last build |
| [references.bib](references.bib) | Bibliography |
| [build_figures.py](build_figures.py), [data/](data/), [figures/](figures/) | Figure sources and result snapshots, copied from the WWW draft |
| [source_manifest.json](source_manifest.json) | Checksums of the experiment tables behind the numerical claims |

Compile from this directory with `tectonic -X compile main.tex` (tectonic is at `~/.local/bin`).

## Changes from the WWW draft

1. Conference metadata, header comments and title: "Web Bandits" became "Bandits on Logged Platform Data".
2. The page-1 paragraph "Relevance to the Web", which the WWW call required, is now "Why this is a data-mining problem": the same facts, framed as graph mining, time-series estimation and sequential inference on logged data, without the WWW track statement.
3. "Web platforms" became "online platforms"; "WWW systems" became "platform systems"; the related-work heading "Confidence and Web evaluation" became "Confidence and evaluation on logged data".
4. The reproducibility statement promises an anonymized repository at submission, as the call recommends.

5. The three related-work paragraphs cite the core papers of the 2024–2026 scan ([kdd/related_work_abstracts.md](../related_work_abstracts.md)), and a new appendix, "Extended related work, 2024–2026", positions the paper against them by theme. Thirty-three entries were added to `references.bib`.

Not yet done: KDD's appendix has no page limit, so the proofs and protocols that were compressed for WWW's 12-page cap can be expanded; the Laplacian-kernelized bandit (ICLR 2026) should be added as a baseline in Setting B.

## Changes on 26–27 November 2026 (overnight run)

Details, commands and tables are in [OVERNIGHT_2026-11-26/PROGRESS.md](../../OVERNIGHT_2026-11-26/PROGRESS.md); proofs are in [OVERNIGHT_2026-11-26/derivations.md](../../OVERNIGHT_2026-11-26/derivations.md). The build is 16 pages; the main text still ends on page 8.

1. **New appendix "Tighter valid certificates"**: the multi-scale mixture certificate (Proposition C.1), the sharp per-pull information lemma for independent AR(1) arms (Lemma C.2), the scalar certificate B1′ (Proposition C.3, previously referred to but not defined) and a logarithmic mean-regret bound (Theorem C.4).
2. **Coverage and cost on the Wikipedia-calibrated worlds rerun with 200 worlds per cell** and five certificates (Figure 2, Appendix Table "Wikipedia-calibrated worlds", Section 4.2). The figure is built from `data/real_dynamics_certificates_2026_11_26.csv`; the October snapshot is kept. The root `.gitignore` ignores folders named `data`, so the new snapshot needs `git add -f`.
3. **New paragraph "Inflating the iid radius is not a repair"** and Appendix Table "Independent AR(1) arms" (scaling test of Theorem C.4); Appendix Table and paragraph "Baselines in the controlled toy" (100-seed rerun with long-run-variance, sliding-window, discounted and Kalman posterior-sampling baselines).
4. Abstract, contribution 3, rule 3 and the conclusion updated to match: iid failure range 50–94% (was 56–94%), and valid certificates are no longer described as unable to eliminate.

`build_figures.py` also rewrote `figures/policy_controls.pdf` from the unchanged October snapshot; the content is the same.
