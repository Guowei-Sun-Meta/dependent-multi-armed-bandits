# Dependent MAB — CISS 2027 vs. KDD 2027 Decision Memo & Section-by-Section Scope-Cut Plan

Prepared 2026-11-28. Addresses the dual-submission conflict and tightens `kdd/submission/main.tex` to an unambiguous, high-impact 8-page KDD 2027 Research Track submission.

## 1. Dual-Submission Decision: CISS 2027 vs. KDD 2027

**Recommendation: Submit the full spatiotemporal-bandits empirical + theoretical paper to KDD 2027 (Cycle 2, Feb 2027), and either (a) withdraw/skip CISS 2027 or (b) scope CISS 2027 strictly to a distinct, non-overlapping short theory note on the path-vs-clique / AR(2) information-geometry bounds.**

| Criterion | KDD 2027 (Research Track, Cycle 2) | CISS 2027 (Information Sciences & Systems) |
|---|---|---|
| **Venue prestige & audience fit** | Tier-1 ML/DM venue; directly matches KuaiRec + Wikipedia + OBD logged-platform framing | Specialist EE/info-theory conference; narrow audience for platform recommender logs |
| **Page budget** | 8 content pages + unlimited references & appendix (fits full theory + 3 datasets + Appendix F) | Short 6-page IEEE format; forces cutting almost all empirical evidence |
| **Dual-submission risk** | **Hard conflict** if both submissions share Theorems 1–4 / Proposition 1–4 or overlapping empirical tables | Same; ACM/IEEE dual-submission policies prohibit concurrent review of overlapping manuscripts |
| **Recommended role** | **Primary venue** for the complete paper (`kdd/submission/main.tex`) | **Do not dual-submit.** Only use CISS if you spin out a strictly disjoint pure-theory note (e.g., exact AR($p$) finite-sample schedule optimality & path-clique information programs) with zero shared theorems/tables. |

---

## 2. Section-by-Section KDD Scope-Cut Plan (Tighten to the Certification-Under-Persistence Core)

Currently `kdd/submission/main.tex` tries to carry **four** distinct stories in 8 pages: (1) static graph pooling on KuaiRec/OBD, (2) anytime-valid innovation confidence & B1/B2/B3 on Wikipedia/AR(1), (3) multi-scale vs. B1'' certificates, and (4) chronological dynamic-regret tracking on KuaiRec/Wikipedia. Reviewers at KDD frequently flag 4-story papers as "stretched thin / reads like two papers stapled together."

### Surgical Cut & Refocus Plan (Additive / Low-Churn)

1. **Title & Abstract (keep structure, sharpen thesis):**
   - Center the narrative cleanly on **two tightly coupled questions**: *(i) When can a bandit trust a logged graph for pooling? (ii) When can it trust its confidence intervals under persistent, bursty feedback?*
2. **Section 1 (Introduction, lines 50–67) — Keep, trim 10–15%:**
   - Keep the 4-item contribution list, but frame Item 4 (chronological tracking) explicitly as a *practical contrast between fixed-mean certification and dynamic-slot tracking* rather than a separate fourth paper.
3. **Section 2 (Spatiotemporal Reward Model, lines 69–106) — Keep intact:**
   - Clean, compact, essential foundation (Eq. 1 + Proposition 1).
4. **Section 3 (Trusting a Graph for Long-Run Appeal, lines 108–192) — Trim ~0.6 pages:**
   - **Move to Appendix:** The OBD actual-log Men position-1 pilot paragraph (lines 189–191) and the detailed CLUB $\gamma$-sweep numbers (keep a 2-sentence summary in main text, move exact $\gamma$ breakdown to Appendix D/F).
   - **Keep in main text:** Theorem 1 (A1), Table 1 (KuaiRec certificate gap), Figure 1 (dose-response), Table 2 (OBD simulator), and the headline finding that graph-free empirical-Bayes shrinkage matches or beats spectral/linear/clustering baselines.
5. **Section 4 (Confidence When Rewards Persist, lines 194–281) — Keep as the Centerpiece (+0.3 pages):**
   - Keep Theorems 2–4 (Innovation Regression, All-Time Confidence, B1), Propositions 2–3 (B2 inflation, B3 contrasts), Figure 2 (Wikipedia coverage vs. cost), and the "Inflating the iid radius is not a repair" paragraph (one of the strongest empirical results in the paper).
   - **Add 2 sentences pointing to Appendix F** for (a) the 8-year long-horizon separation experiment (`sec_long_horizon_addon.tex`: showing 100% certified best-vs-second separation in 2.7–5.1 years with 0/20 violations) and (b) the correlated-shocks toy + sensor-noise crossover (`tab_e2_correlated_addon.tex` + `ms_vs_b1_crossover_results.md`).
   - **Move to Appendix:** The 16-arm factorial screen and 100-arm AR(20) paragraph (lines 277–281) — these are secondary mechanism checks that dilute the crisp Wikipedia/AR(1) story; keep a 1-sentence pointer in main text.
6. **Section 5 (Acting on Persistence, lines 283–320) — Trim ~0.3 pages:**
   - Keep Table 3 (Chronological KuaiRec) and Figure 3 (paired controls) because KDD reviewers love chronological real-log validation.
   - **Move to Appendix:** The "What can be explored?" known-mean AR(1) lookahead paragraph (line 320) — it's already duplicated in Appendix F ("Objective and exploration controls").
7. **Section 6 (Related Work, lines 322–330) & Section 7 (Practical Guidance & Conclusion, lines 332–342) — Keep intact:**
   - The "Five rules for practitioners" is a standout KDD closer.

### Net Impact on Page Budget
- Frees **~0.9 pages** in the 8-page main body, giving breathing room for clean table/figure placement, eliminating any crowding before `\typeout{MAIN-TEXT-ENDS-ON-PAGE \thepage}`, and keeping **100% of the evidence** intact in the unlimited KDD appendix.
