# Dependent Multi-Armed Bandits — Gemini 1-Pager Summary (2026-11-28)

## What Was Done (Additive)
1. **8-Year Long-Horizon Separation Experiment (`exp_long_horizon_separation.py` → `long_horizon_results.{md,json}`):**
   - Ran 20 Wikipedia-calibrated AR(7) worlds ($k=5$, $T=2{,}920$ days = 8 yr, best–2nd gap `0.135`).
   - **Result:** 0/20 violations and **20/20 (100%) certified best-vs-second separation** by year 8 in all 4 cells (`known/sp` median 4.3 yr, `known/se` 5.1 yr, `fitted/sp` 2.7 yr, `fitted/se` 3.1 yr), directly answering the open 2-year separation question in Section 4.
2. **Multi-Scale (MS) vs. Scalar Nuisance (B1'') Sensor-Noise Crossover (`exp_ms_vs_b1_crossover.py` → `ms_vs_b1_crossover_results.{md,json}`):**
   - Swept `r_obs ∈ {0.01, 0.05, 0.10, 0.30}` × `φ ∈ {0.5, 0.9}` on the 20-arm correlated-shocks toy (`batch=1`, `T=5,000`, 20 seeds/cell).
   - **Result:** 0/20 violations in all cells; `B1''` beats `MS` across all sensor-noise levels at `φ=0.5` (`MS − B1'' = +199.6` to `+246.2`) and `φ=0.9` (`+91.9` to `+129.7`). This refines the Appendix F discussion: `MS` overtakes `B1''` specifically under **slate observations** ($k=5,10$) or **very high persistence** ($\varphi=0.97$), not merely from smaller sensor noise.
3. **Draft Integration (`kdd/submission/main.tex`):**
   - Integrated `\input{../../GEMINI_2026-11-28/tab_e2_correlated_addon.tex}` and `\input{../../GEMINI_2026-11-28/sec_long_horizon_addon.tex}` into Appendix F (`\section{Additional results}`).
4. **CISS 2027 vs. KDD 2027 Decision Memo & Scope-Cut Plan (`KDD_SCOPE_CUT_PLAN.md`):**
   - Recommends submitting the full paper to **KDD 2027 (Cycle 2, Feb 2027)** and avoiding dual submission to CISS 2027 unless spinning out a strictly disjoint pure-theory note.
   - Provides a concrete section-by-section cut plan freeing ~0.9 pages in the 8-page main body while preserving 100% of evidence in the unlimited appendix.

## Hard-to-Close Gaps
- Decide whether to apply the optional 0.9-page body trim from `KDD_SCOPE_CUT_PLAN.md` after checking page count via `tectonic`.
- Tighter per-contrast anytime-valid certificates (removing the $\sqrt{N}$ all-direction ellipsoid factor) remain a genuine open research problem.

## Handoff Checklist for Other Agent (Build & Push)
```bash
cd /Users/qian/Documents/research/dependent-multi-armed-bandits/kdd/submission
~/.local/bin/tectonic -X compile main.tex
cd /Users/qian/Documents/research/dependent-multi-armed-bandits
git status
git add kdd/submission/main.tex GEMINI_2026-11-28/
git commit -m "Dependent MAB: integrate Appendix F addons, crossover sweep, and KDD scope-cut plan"
git push origin overnight-2026-11-26
```
