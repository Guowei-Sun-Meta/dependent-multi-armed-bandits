# Predictable Residual-Steering Contrast Certificates (2026-12-01)

Reproduces `GEMINI_2026-12-01/exp_predictable_contrast.py` (`predictable_contrast_results.json`).

## Motivation & Theory (Proposition C.2)

By Lattimore (COLT 2023), self-normalized bounds for the post-hoc ridge/GLS estimator $\hat\mu_T = J_T^{-1} q_T$ under adaptive $N$-dimensional covariates incur an unavoidable $\Omega(\sqrt{N})$ inflation even in a single fixed direction $v$, because $J_T^{-1} v$ depends on future design rows $U_{t+1:T}$. Any all-direction ellipsoid in $\mathbb{R}^{30}$ also faces the asymptotic fixed-sample floor $\sqrt{\chi^2_{30,0.95}} = 6.62$.

To remove $\sqrt{N}$ over a finite set of decision contrasts $\mathcal{V}$ (arms $e_i$, components $w_c$, and pairs $e_j - e_i$, paying only $\sqrt{2\log(|\mathcal{K}||\mathcal{V}|/\delta)} = O(\sqrt{\log N})$), we choose $\mathcal{H}_t$-predictable weights $w_t(v) \in \mathbb{R}^k$ before round $t$'s standardized innovation $R_t = U_t \mu + \epsilon_t$ is observed:
```math
w_t(v) = \big(I_k + \lambda_\perp U_{t,\perp} U_{t,\perp}^\top\big)^{-1}\!\left(\frac{U_t v}{\|v\|_2^2} - \lambda_\perp U_{t,\perp} s_{t-1}(v)\right),
```
updated across all $v \in \mathcal{V}$ in $O(|\mathcal{V}|k)$ time via Sherman–Morrison on $(I_k + \lambda_\perp U_t U_t^\top)^{-1}$. Because $M_T(v) = \sum_{t=1}^T w_t(v)^\top \epsilon_t$ is an exact 1D Gaussian martingale with quadratic variation $V_T(v) = \sum_{t=1}^T \|w_t(v)\|_2^2$, boundedness $\mu \in [0, 1]^N$ gives the exact anytime-valid radius $(b_T(v) + \tfrac{1}{2}\|s_T(v) - \tau_T v\|_1)/\tau_T$ for $\tau_T = v^\top s_T(v)/\|v\|_2^2 > 0$.

## 1. 20-Arm Correlated-Shocks AR(1) Toy (20 seeds, $T=5{,}000$)

Comparison with `OVERNIGHT_2026-11-26/results/tables_e2.md` (`B1''` and `MS`):

| `(batch, φ)` | `B1''` (100 seeds) | `MS` (100 seeds) | **Predictable Contrast (`pred`, 20 seeds)** | `pred` Violations (any bound) |
| --- | ---: | ---: | ---: | ---: |
| `(1, 0.00)` | $295 \pm 14$ | $545 \pm 17$ | **$306.7 \pm 33.2$** | `0/20` |
| `(1, 0.50)` | $390 \pm 22$ | $623 \pm 17$ | **$367.8 \pm 49.9$** | `0/20` |
| `(1, 0.90)` | $635 \pm 30$ | $714 \pm 30$ | **$588.0 \pm 85.3$** | `0/20` |
| `(1, 0.97)` | $824 \pm 50$ | $759 \pm 39$ | **$810.9 \pm 149.0$** | `0/20` |
| `(25, 0.00)` | $307 \pm 13$ | $566 \pm 15$ | **$320.8 \pm 30.0$** | `0/20` |
| `(25, 0.50)` | $474 \pm 22$ | $782 \pm 17$ | **$478.0 \pm 47.1$** | `0/20` |
| `(25, 0.90)` | $786 \pm 35$ | $977 \pm 18$ | **$801.9 \pm 86.7$** | `0/20` |
| `(25, 0.97)` | $889 \pm 43$ | $1000 \pm 23$ | **$908.3 \pm 94.2$** | `0/20` |

`pred` eliminates `MS`'s $\sqrt{N}$ penalty at low/moderate persistence (matching `B1''` at $\varphi=0$ and beating both `B1''` and `MS` at $b=1,\ \varphi \in \{0.5, 0.9\}$) with zero violations in all cells.

## 2. Wikipedia-Calibrated Worlds (200-Seed Confirmation, slate $k=5$, true top-two gap `0.135`)

SP-UCB driven by intersected `MS + Pred` ($\delta = 0.025 + 0.025 = 0.05$), reporting standalone `MS` ($\delta=0.05$), standalone `Pred` ($\delta=0.05$, $|\mathcal{V}|=471$ covering all 30 arms, 6 components, and 435 pairs simultaneously), and intersected `Comb` across **200 independent worlds per model**:

| Model | Horizon | SP-UCB Regret ($\pm 1.96\,\text{SE}$) | Half-width (`MS` / `Pred` / `Comb`) | SE Multiplier (`MS` / `Pred`) | Top-2 Separated (`MS` / `Pred` / `Comb`) | Median Sep. Day (`MS` / `Pred` / `Comb`) | Anytime Violations (`Pred` / `Comb`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Known | 2 yr (730 d) | $177.1 \pm 3.8$ | `0.200` / **`0.157`** / `0.162` | `7.20` / **`5.66`** | `1.0%` / **`20.0%`** / `15.5%` | `1,571` / **`914`** / `966` d | `0/200` / `0/200` |
| Known | 4 yr (1460 d) | $221.2 \pm 4.6$ | `0.140` / **`0.109`** / `0.112` | `7.00` / **`5.42`** | `37.0%` / **`92.5%`** / `89.5%` | `1,571` / **`914`** / `966` d | `0/200` / `0/200` |
| Known | 8 yr (2920 d) | $267.9 \pm 5.8$ | `0.096` / **`0.076`** / `0.078` | `6.68` / **`5.30`** | `100%` / **`100%`** / `100%` | `1,571` / **`914`** / `966` d | `0/200` / `0/200` |
| Fitted | 2 yr (730 d) | $140.6 \pm 4.0$ | `0.161` / **`0.125`** / `0.128` | `7.10` / **`5.51`** | `18.0%` / **`63.5%`** / `58.5%` | `985` / **`569`** / `614` d | `1/200` / `1/200` |
| Fitted | 4 yr (1460 d) | $173.2 \pm 5.2$ | `0.112` / **`0.087`** / `0.090` | `6.84` / **`5.36`** | `82.5%` / **`97.5%`** / `97.5%` | `985` / **`569`** / `614` d | `3/200` / `2/200` |
| Fitted | 8 yr (2920 d) | $209.7 \pm 6.3$ | `0.077` / **`0.061`** / `0.063` | `6.60` / **`5.25`** | `100%` / **`100%`** / `100%` | `985` / **`569`** / `614` d | `3/200` / `2/200` |

Key takeaways across all 200 worlds:
1. **Exact nominal validity**: Under known AR(7) dynamics, both `Pred` (simultaneously across all 471 arm, component, and pairwise bounds) and `Comb` record **`0/200` violations** across all 2,920 days (95% Wilson upper endpoint `1.9%`, matching Table F.4). Under uninflated 365-day prefix-fitted AR(7) dynamics, anytime violations across 8 years remain **`3/200` (`1.5%`)** for `Pred` and **`2/200` (`1.0%`)** for `Comb` (`1/200 = 0.5%` through year 2), well inside $\delta = 5\%$.
2. **Breaks the $\mathbb{R}^{30}$ ellipsoid floor**: `MS` approaches $\sqrt{\chi^2_{30,0.95}} = 6.62$ from above (`6.68` known, `6.60` fitted at year 8), whereas `Pred` reaches multipliers of **`5.25–5.66`** across all horizons.
3. **Cuts top-two separation time by 42%**: Under known dynamics, median certified separation of the #1 and #2 articles drops from **1,571 days (4.3 yr)** for `MS` to **914 days (2.5 yr)** for `Pred` (**92.5%** separated by year 4 vs. **37.0%** for `MS`); under fitted dynamics, `Pred` separates **63.5% of worlds within 2 years** and **97.5% by year 4** (median **569 days = 1.6 yr**, vs. **985 days = 2.7 yr** for `MS`).
