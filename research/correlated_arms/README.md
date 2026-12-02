# Correlated Arms: Theory Map for the Long Paper

Updated 1 December 2026 (incorporating the 26–27 November derivations and 1 December refinements for the KDD 2027 submission). The paper merges the graph-alignment work and the spatiotemporal work into one model of correlated arms. Graphs are the tool for encoding correlation. This note lists each result, where it was proved, and the bridging results (B1–B3, B1′, B1″, multi-scale T2, predictable contrasts B1‴, and spectral misspecification inflation), with complete proofs.

Source labels:
- **[A]** [alignment_paper/manuscript.tex](../alignment_paper/manuscript.tex)
- **[S]** [spatiotemporal_bandits/manuscript.tex](../spatiotemporal_bandits/manuscript.tex)
- **[P]** [predictive_ar1](../predictive_ar1/README.md), [two_arm_ar1](../two_arm_ar1/README.md), [ar_p_bandits](../ar_p_bandits/README.md)
- **[N]** the repo note [graph_spectral_bandits.md](../graph_spectral_bandits.md)
- **[D]** [OVERNIGHT_2026-11-26/derivations.md](../../OVERNIGHT_2026-11-26/derivations.md) and [GEMINI_2026-12-01/](../../GEMINI_2026-12-01/predictable_contrast_results.md)

## Model

$`N`$ arms. At each round the learner pulls one arm, or a slate of $`k`$ arms, and every arm keeps evolving:

```math
Y_t=\mu_{a_t}+z_{a_t,t}+\xi_t,\qquad z_t=\sum_{r=1}^{p}A_r z_{t-r}+\eta_t,\qquad \eta_t\sim N(0,Q_G),\qquad \xi_t\sim N(0,r)
```

- **Mean channel.** $`\mu`$ is fixed and unknown, in $`[0, 1]^N`$ (or $`\|\mu\|\le B`$, $`|\mu_i|\le B_\infty`$). A graph supplies either a component partition with certified diameters $`\varepsilon_c\ge\max_{i\in C_c}\mu_i-\min_{i\in C_c}\mu_i`$, or an energy certificate $`\mu^\top L\mu\le S^2`$. **[A] Lemma 1** converts energy into diameters through the resistance diameter.
- **Fluctuation channel.** Stable AR dynamics, known in the theory and estimated in the experiments. The innovation covariance $`Q_G`$ is built from a graph.
- **Regrets.**
    - Mean regret: $`\mathcal R_T=\sum_t(\mu^\star-\mu_{a_t})`$.
    - Dynamic regret: against $`\max_i X_{i,t}`$.
- **iid case:** $`A_r = 0`$ and $`Q_G`$ diagonal.

## Reused results

| Label | Statement (short) | Source | Role in the paper |
| --- | --- | --- | --- |
| A1 | SP-UCB regret: $`\sum_{c\in\mathcal O}A_c+\sum_{c\notin\mathcal O}\min\{A_c,H_c\}`$, with $`H_c`$ finite only when $`\varepsilon_c < \Gamma_c`$ | [A] Thm "Alignment-sensitive finite-time guarantee" | Mean channel, iid noise; template for B1 |
| A2 | Path versus clique: the same diameters but information costs differing by a factor growing with $`m`$; GDE-UCB attains the path rate | [A] main separation and GDE-UCB theorem | Graph geometry, not diameter, sets the value of correlation |
| A3 | Graph-error inflation: $`(1 - \eta)L \preceq \widehat L \preceq (1 + \eta)L`$, so energy radius $`\sqrt{1 + \eta}\,S`$ | [A] perturbation section | Certificates from estimated graphs |
| A4 | The cost of loosening a certificate is governed by the resistance radius $`\rho_L`$ | [A] information sensitivity | Explains why loose (energy) certificates barely help on KuaiRec |
| N1 | A misaligned fixed smoother gives linear regret (explicit counterexample) | [N] §4 | Motivates certification |
| S1 | **Innovation regression.** Under adaptive restless sampling, $`R_t=u_t^\top\mu+\epsilon_t`$ with predictable $`u_t`$ and $`\epsilon_t\mid\mathcal H_t,a_t\sim N(0,1)`$ | [S] Thm "Predictable innovation experiments" | Foundation of B1 |
| S2 | **All-time confidence.** $`\lvert v^\top(\widehat\mu_T-\mu)\rvert\le\beta_T\lVert v\rVert_{J_T^{-1}}`$ for all $`T`$ and all contrasts $`v`$, with $`J_T = H + \mathcal I_T`$ | [S] Thm "All-time confidence at a fixed mean" | B1 validity |
| S3 | **Full-field information.** $`\mathcal I_n=\mathcal I_p+(n-p)D_cQ_G^{-1}D_c`$; long-run covariance $`D_c^{-1}Q_GD_c^{-1}+rI`$ | [S] Prop "General full-field information" | B3 |
| S4 | KL of adaptive experiments: $`\tfrac12\mathbb E[(\mu-\nu)^\top\mathcal I_T(\mu-\nu)]`$ | [S] information-limits section | B3 lower bounds |
| S5 | **Innovation lower bound** on dynamic regret: $`T\{\mathcal G(\mu,K_0)-\mathcal G(\mu,K_0-Q_G)\}`$ | [S], [P] | Fluctuation channel |
| S6 | Contrast information: an observation reduces the variance of a future difference by $`(C_j-C_k)^2/d`$; common shocks cancel | [S] README §5 | Why correlated shocks help comparisons |
| P1 | Exact two-period score; joint predictive sampling; sparse-monitoring lower bound (two arms) | [P], [S] §6 | Fluctuation-channel policies |

## Bridging results

### B1. Certified pooling under correlated, persistent rewards

**Policy (SP-UCB-ST).** Run the innovation regression S1 with $`J_t=H+\mathcal I_t`$ and $`\widehat\mu_t=J_t^{-1}q_t`$. With $`\beta_t`$ from S2 (or its multi-scale refinement T2 below), define:

```math
U_i=\widehat\mu_i+\beta_t\lVert e_i\rVert_{J_t^{-1}},\qquad
U_c=\min\Big\{\max_{i\in C_c}U_i,\ \min_{w\in\Delta(C_c)}\big(w^\top\widehat\mu+\beta_t\lVert w\rVert_{J_t^{-1}}\big)+\varepsilon_c\Big\}
```

Choose $`c_t\in\arg\max_cU_c`$ and pull $`\arg\max_{i\in C_{c_t}}U_i`$.

**Theorem B1.** Suppose the certificates are valid and the dynamics, $`Q_G`$ and $`r`$ are correctly specified.

1. *(Validity.)* With probability at least $`1 - \delta`$, simultaneously at every round, $`U_i \ge \mu_i`$ for every arm and $`U_c \ge v_c = \max_{i\in C_c} \mu_i`$ for every component (and two-sided lower bounds hold simultaneously on the same event).
2. *(Realized-information rejection.)* If a suboptimal component $`c`$ with $`\varepsilon_c < \Gamma_c`$ is selected at round $`t`$, then on the confidence event:

```math
\min_{w\in\Delta(C_c)} w^\top J_t^{-1} w \ge \frac{(\Gamma_c-\varepsilon_c)^2}{4\beta_t^2}.
```

   Suppose each pull of an arm in $`C_c`$ raises $`1/\min_{w\in\Delta(C_c)}\lVert w\rVert^2_{J_t^{-1}}`$ by at least $`\iota_c`$, and each pull of arm $`i`$ raises $`1/\lVert e_i\rVert^2_{J_t^{-1}}`$ by at least $`\iota_i`$. Then $`N_c(T)\le1+4\beta_T^2/(\iota_c(\Gamma_c-\varepsilon_c)^2)`$, $`n_i(T)\le1+4\beta_T^2/(\iota_i\Delta_i^2)`$, and $`\mathcal R_T\le\sum_{c\in\mathcal O}A^{\iota}_c+\sum_{c\notin\mathcal O}\min\{A^{\iota}_c,H^{\iota}_c\}`$.

*Note on pooling information:* For scalar readings of independent arms, pooling sums information across arms in $`C_c`$ ($`\sum_{i\in C_c}\mathcal I_{ii}`$); it does not multiply a single reading's information by $`|C_c|`$.

---

### Exact Per-Pull Information, Scalar Certificate B1′, and Logarithmic Regret (Independent AR(1) Arms)

**Setting.** $`Q_G=\mathrm{diag}(q_i)`$. Arm $`i`$ follows $`z_{i,t}=\varphi_iz_{i,t-1}+\eta_{i,t}`$ with $`0\le\varphi_i<1`$, stationary variance $`V_i=q_i/(1-\varphi_i^2)`$, long-run variance $`\Omega_i=q_i/(1-\varphi_i)^2=V_i(1+\varphi_i)/(1-\varphi_i)`$, and sensor variance $`r\ge0`$ with $`q_i+r>0`$. By induction, $`D_t`$ and $`P_t`$ stay diagonal, each $`u_t`$ has one nonzero entry at $`a_t`$, and $`\mathcal I_T=\mathrm{diag}(I_i(T))`$ with $`I_i(T)=\sum_{t\le T:a_t=i}u_t^2`$ and $`q_i(T)=I_i(T)\mu_i+W_i(T)`$.

**Lemma (Exact per-pull information; upgrades [D] Lemma 1 and resolves T1(d)).** Under *any* adaptive schedule, every reading of arm $`i`$ satisfies

```math
\frac{1}{\Omega_i + r}\ \le\ u_t^2\ \le\ \frac{1}{q_i + r},
```

and the lower bound $`1/(\Omega_i + r)`$ is attained in the limit of consecutive readings.

*Proof.* Drop the arm index. Let $`v=1+D`$ and $`P`$ be the arm's filter coefficient and predictive variance immediately before a reading, starting at $`(v_1,P_1)=(1,V)`$, so $`u^2=v^2/(P+r)`$. For $`\varphi=0`$ we have $`(v,P)=(1,V)`$ and $`\Omega=V`$; for $`r=0`$, $`v=1-\varphi^h\ge1-\varphi`$ and $`P=(1-\varphi^{2h})V\ge q`$ after a gap $`h\ge1`$, giving $`v^2/P\ge(1-\varphi)^2/q=1/\Omega`$ (using $`v\ge P/((1+\varphi)V)`$). Now assume $`\varphi\in(0,1)`$ and $`r>0`$.

A reading maps $`(v,P)\mapsto(v^+,P^+)=\big(\frac{rv}{P+r},\frac{rP}{P+r}\big)`$, and a gap of $`h\ge1`$ rounds ($`a=\varphi^h\in(0,\varphi]`$) maps $`(v^+,P^+)\mapsto(v',P')=\big(1-a(1-v^+),\,V-a^2(V-P^+)\big)`$. Let $`(v_\star,P_\star)`$ be the unique stationary fixed point under consecutive readings ($`a=\varphi`$): $`P_\star\in(0,V)`$ solves $`P_\star(P_\star+r)-\varphi^2rP_\star=q(P_\star+r)`$, and $`v_\star=\frac{(1-\varphi)(P_\star+r)}{P_\star+(1-\varphi)r}\in(0,1)`$. Expanding $`(\Omega+r)(P_\star+r)`$ via $`q(P_\star+r)=P_\star(P_\star+(1-\varphi^2)r)`$ gives

```math
(\Omega+r)(P_\star+r)=\frac{P_\star^2+2(1-\varphi)rP_\star+(1-\varphi)^2r^2}{(1-\varphi)^2}=\left(\frac{P_\star+(1-\varphi)r}{1-\varphi}\right)^2=\frac{P_\star+r}{v_\star^2},
```

so $`v_\star^2/(P_\star+r)=1/(\Omega+r)`$, $`V-P_\star=\frac{\varphi^2P_\star^2}{(1-\varphi^2)(P_\star+r)}`$, $`1-v_\star=\frac{\varphi P_\star}{P_\star+(1-\varphi)r}`$, and

```math
\psi_\star:=\frac{(1-v_\star)^2}{V-P_\star}=\frac{(1-\varphi^2)(P_\star+r)}{(P_\star+(1-\varphi)r)^2}=\frac{\Omega}{V(\Omega+r)}.
```

Consider the parabolic set $`\mathcal S=\big\{(P,v):P_\star\le P\le V,\ 1-\sqrt{\psi_\star(V-P)}\le v\le1\big\}`$, which contains $`(V,1)`$.
1. *Reading step:* If $`(P,v)\in\mathcal S`$, then $`P^+=\frac{rP}{P+r}\ge\frac{rP_\star}{P_\star+r}=P_\star^+`$. Since $`1-v^+\le\frac{P+r\sqrt{\psi_\star(V-P)}}{P+r}`$ and $`V-P^+=\frac{VP+r(V-P)}{P+r}`$, the inequality $`(1-v^+)^2\le\psi_\star(V-P^+)`$ is equivalent—after cancelling $`r^2\psi_\star(V-P)`$ and dividing by $`P>0`$—to $`f(P):=\psi_\star\big((V-r)P+2rV\big)-P-2r\sqrt{\psi_\star(V-P)}\ge0`$. Because $`-\sqrt{V-P}`$ is convex, $`f`$ is convex on $`[P_\star,V]`$, satisfies $`f(P_\star)=0`$ by fixed-point stationarity, and has strictly positive derivative at $`P_\star`$:

```math
f'(P_\star)=\psi_\star(V-r)-1+\frac{r\psi_\star}{1-v_\star}=\frac{r(1-\varphi)(P_\star+r)\big((1-\varphi)P_\star+(1-\varphi^2)r\big)}{\varphi P_\star\big(P_\star+(1-\varphi)r\big)^2}>0.
```

   Hence $`f(P)\ge0`$ for all $`P\in[P_\star,V]`$.
2. *Prediction step:* For any $`a\in(0,\varphi]`$, $`P'=V-a^2(V-P^+)\in[V-\varphi^2(V-P_\star^+),V]=[P_\star,V]`$, and $`(1-v')^2=a^2(1-v^+)^2\le a^2\psi_\star(V-P^+)=\psi_\star(V-P')`$. Thus $`(P',v')\in\mathcal S`$ before every reading.
3. *Target bound on $`\mathcal S`:* Define $`g(P)=\sqrt{P+r}+\sqrt{\frac{\Omega}{V}(V-P)}`$. Then $`g`$ is concave on $`[P_\star,V]`$, $`g(P_\star)=\sqrt{\Omega+r}\,(v_\star+1-v_\star)=\sqrt{\Omega+r}`$, and $`g'(P_\star)<0`$ because $`\frac{\varphi^2P_\star^2}{1-\varphi^2}<\frac{1+\varphi}{1-\varphi}(P_\star+r)^2`$ implies $`V(V-P_\star)<\Omega(P_\star+r)`$. Hence $`g(P)\le\sqrt{\Omega+r}`$ on $`[P_\star,V]`$, which rearranges to $`1-\sqrt{\psi_\star(V-P)}\ge\sqrt{(P+r)/(\Omega+r)}`$, i.e. $`v^2/(P+r)\ge1/(\Omega+r)`$. The upper bound uses $`v\le1`$ and $`P\ge q`$. ∎

**Proposition B1′ (Scalar certificate for independent shocks).** Assume $`Q_G=\mathrm{diag}(q_i)`$, $`|\mu_i|\le B_\infty`$, and $`H=\alpha I`$. Let $`J_i=\alpha+I_i`$, $`\hat\mu_i=q_i/J_i`$, $`J_c=\alpha+\sum_{i\in C_c}I_i`$, $`\hat\mu_c=\sum_{i\in C_c}q_i/J_c`$, $`\delta'=\delta/(N+M)`$, and

```math
\rho(J)=\sqrt{\frac{2\log(1/\delta')+\log(J/\alpha)}{J}}+\frac{\alpha B_\infty}{J}.
```

With probability at least $`1-\delta`$, simultaneously for all rounds, $`|\hat\mu_i-\mu_i|\le\rho(J_i)`$ for every arm and $`v_c\le\hat\mu_c+\rho(J_c)+\varepsilon_c`$ for every component with a valid width $`\varepsilon_c`$. *(Proof: 1D Gaussian mixture on each scalar martingale $`W_i`$ and $`\sum_{i\in C_c}W_i`$ with Ville's inequality and a union bound over $`N+M`$ processes; see [D] Proposition 1.)*

**Theorem B1′ (Sharp logarithmic mean regret, independent AR(1) arms).** Set $`\kappa_i=(\Omega_i+r)^{-1}`$, $`\kappa_c=\min_{i\in C_c}\kappa_i`$, and $`\beta_T=\sqrt{2\log\frac{N+M}{\delta}+\log(1+\frac{T}{\alpha\min_i(q_i+r)})}+\sqrt\alpha B_\infty`$. Running SP-UCB with Proposition B1′ satisfies, with probability at least $`1-\delta`$,

```math
R_\mu(T)\le\sum_{c\in\mathcal O}A'_c+\sum_{c\notin\mathcal O}\min\{A'_c,H'_c\},\qquad
A'_c=\sum_{i\in C_c:\Delta_i>0}\Big(\Delta_i+\frac{4\beta_T^2}{\kappa_i\Delta_i}\Big),\qquad
H'_c=(\Gamma_c+\varepsilon_c)\Big(1+\frac{4\beta_T^2}{\kappa_c(\Gamma_c-\varepsilon_c)^2}\Big).
```

Thus for *every* $`r\ge0`$ and *every* adaptive schedule, the iid count bound carries over with $`\sigma^2`$ replaced by the exact long-run observation variance $`\Omega_i+r`$.

---

### Correlated Shocks: Multi-Scale Ellipsoids (T2), Iterated Nuisance (B1″), Predictable Contrasts (B1‴), and Spectral Misspecification

With non-diagonal $`Q_G`$, each design vector $`u_t`$ couples recently observed arms. Three anytime-valid constructions and a formal nuisance-misspecification bound apply:

1. **Multi-Scale Mixture Ellipsoid (T2 / Proposition `prop:ms`).** Let $`\mathcal M`$ be a finite set of positive-definite matrices fixed before measurement (e.g., $`M=\kappa M_0`$ with $`M_0=Q_G^{-1}/(\det Q_G^{-1})^{1/N}`$ across a geometric grid of scales $`\kappa`$) and $`\sum_{M\in\mathcal M}\delta_M\le\delta`$. With $`\gamma_T(M)=\sqrt{\log(\det(\mathcal I_T+M)/\det M)+2\log(1/\delta_M)}`$, simultaneously for all $`T`$, $`v\in\mathbb R^N`$ and $`M\in\mathcal M`$,

```math
|v^\top(\hat\mu_T-\mu)|\le\min_{M\in\mathcal M}\gamma_T(M)\,\|J_T^{-1}v\|_{\mathcal I_T+M}+\sqrt{\alpha B^2+\lambda S^2}\,\|v\|_{J_T^{-1}}.
```

   This removes the ridge-coupled $`\log(\lambda/\alpha)`$ growth of S2, keeping the standard-error multiplier near $`\sqrt{2(N\log 2+2\log(|\mathcal M|/\delta))}`$. By Lattimore (COLT 2023), the $`\Omega(\sqrt{N})`$ dependence is unavoidable for any confidence set centered at the post-hoc ridge/GLS estimator $`\hat\mu_T=J_T^{-1}q_T`$ under general adaptive covariates.

2. **Scalar Nuisance Iteration (B1″).** Bounds each coordinate score $`|W_i|\le h_i`$ via 1D mixtures ($`\delta_i=\delta/(N+M)`$) and iterates valid intervals $`[m_j-\rho_j,m_j+\rho_j]\subseteq[0,1]`$ through $`\hat\mu_i=(q_i-\sum_{j\ne i}G_{ij}m_j)/J_{ii}`$ and $`\widetilde\rho_i=(h_i+\alpha B+\sum_{j\ne i}|G_{ij}|\rho_j)/J_{ii}`$. Narrow when $`G`$ is nearly diagonal ($`\varphi`$ small, single-arm pulls), conservative when off-diagonal coupling is strong (slates or $`\varphi\to 1`$).

3. **Predictable Residual-Steering Contrasts (B1‴ / Proposition `prop:pred` — breaks the $`\sqrt{N}`$ floor).** To avoid $`\sqrt{N}`$ over a finite set of decision contrasts $`\mathcal V`$ (arms $`e_i`$, components $`w_c`$, and pairs $`e_j-e_i`$, where $`\log|\mathcal V|=O(\log N)`$), replace post-hoc GLS weights with $`\mathcal H_t`$-predictable weights $`w_t(v)\in\mathbb R^k`$ chosen before round $`t`$'s standardized slate innovation $`R_t=U_t\mu+\epsilon_t`$ ($`\epsilon_t\mid\mathcal H_t\sim N(0,I_k)`$):

```math
w_t(v)=\big(I_k+\lambda_\perp U_{t,\perp}U_{t,\perp}^\top\big)^{-1}\!\left(\frac{U_t v}{\|v\|_2^2}-\lambda_\perp U_{t,\perp}s_{t-1}(v)\right),\qquad U_{t,\perp}=U_t\Big(I-\frac{vv^\top}{\|v\|_2^2}\Big),
```

   updating $`s_t(v)=s_{t-1}(v)+U_t^\top w_t(v)`$, $`V_t(v)=V_{t-1}(v)+\|w_t(v)\|_2^2`$, and $`Y_t(v)=Y_{t-1}(v)+w_t(v)^\top R_t`$ in $`O(|\mathcal V|k)`$ time via Sherman–Morrison on $`(I_k+\lambda_\perp U_t U_t^\top)^{-1}`$. Since $`M_T(v)=Y_T(v)-s_T(v)^\top\mu=\sum_{t=1}^T w_t(v)^\top\epsilon_t`$ is an exact 1D Gaussian martingale with quadratic variation $`V_T(v)`$, a 1D multi-scale mixture over $`\kappa\in\mathcal K`$ bounds $`|M_T(v)|\le b_T(v)`$ simultaneously for all $`T`$ and $`v\in\mathcal V`$ at cost $`\sqrt{2\log(|\mathcal K||\mathcal V|/\delta)}`$. For $`\mu\in[0,1]^N`$ and $`\tau_T=v^\top s_T(v)/\|v\|_2^2>0`$, writing $`r_T=s_T(v)-\tau_T v`$, we have $`r_T^\top\mu\in[\tfrac12\mathbf 1^\top r_T-\tfrac12\|r_T\|_1,\,\tfrac12\mathbf 1^\top r_T+\tfrac12\|r_T\|_1]`$, giving the exact anytime-valid bound:

```math
\left|\frac{Y_T(v)-\tfrac12\mathbf 1^\top r_T}{\tau_T}-v^\top\mu\right|\ \le\ \frac{b_T(v)+\tfrac12\|s_T(v)-\tau_T v\|_1}{\tau_T}.
```

   Intersecting B1‴ ($`\delta/2`$) with T2 ($`\delta/2`$) retains both guarantees while breaking below the $`\sqrt{\chi^2_{N,1-\delta}}`$ ellipsoid floor on active contrasts.

4. **Confidence Inflation under Spectral Misspecification (Proposition `prop:misspec`).** Suppose the innovation filter runs with $`\mathcal H_0`$-measurable fitted parameters $`(\widehat A_i,\widehat Q_G,\widehat r)`$ while true rewards follow $`(A_i,Q_G,r)`$, and let $`\mathcal S_Y(\omega)=\Lambda(\omega)Q_G\Lambda(\omega)^*+rI_N`$ and $`\widehat{\mathcal S}_Y(\omega)=\widehat\Lambda(\omega)\widehat Q_G\widehat\Lambda(\omega)^*+\widehat rI_N`$ satisfy $`\alpha_-\widehat{\mathcal S}_Y(\omega)\preceq\mathcal S_Y(\omega)\preceq\alpha_+\widehat{\mathcal S}_Y(\omega)`$ for all $`\omega\in[-\pi,\pi]`$. Specifically, if $`\underline q\widehat Q_G\preceq Q_G\preceq\overline q\widehat Q_G`$, $`\underline r\widehat r\le r\le\overline r\widehat r`$ (omitted if $`r=\widehat r=0`$), and $`\max_{i,\omega}|A_i(e^{-{\rm i}\omega})-\widehat A_i(e^{-{\rm i}\omega})|\le\varepsilon_A`$ with $`\sqrt{\kappa_Q}\varepsilon_A<\widehat a_{\min}=\min_{i,\omega}|\widehat A_i(e^{-{\rm i}\omega})|`$ and $`\kappa_Q=\lambda_{\max}(\widehat Q_G)/\lambda_{\min}(\widehat Q_G)`$ ($`\kappa_Q=1`$ for pooled filters or diagonal $`\widehat Q_G`$), then

```math
\alpha_+=\max\!\left\{\frac{\overline q}{(1-\sqrt{\kappa_Q}\,\varepsilon_A/\widehat a_{\min})^2},\,\overline r\right\},\qquad
\alpha_-=\min\!\left\{\frac{\underline q}{(1+\sqrt{\kappa_Q}\,\varepsilon_A/\widehat a_{\min})^2},\,\underline r\right\}.
```

   By Parseval's identity, $`\alpha_-\widehat\Xi_T\preceq\Xi_T\preceq\alpha_+\widehat\Xi_T`$ holds pathwise on every adaptive schedule; multiplying the $`\alpha_+`$-scaled reference mixture martingale under $`\widetilde P_\mu`$ (covariance $`\alpha_+\widehat\Xi_T`$) by the likelihood ratio $`\frac{d\widetilde P_\mu}{dP_\mu}\big|_{\mathcal F_T}\ge(\alpha_+/\alpha_-)^{-m_T/2}`$ (where adaptive policy factors cancel identically) yields anytime validity with $`\gamma_T(M)`$ and $`b_T(v)`$ replaced by

```math
\widetilde\gamma_T(M)=\sqrt{\alpha_+\Big(\log\frac{\det(\widehat{\mathcal I}_T+M)}{\det M}+2\log\frac1{\delta_M}+m_T\log\frac{\alpha_+}{\alpha_-}\Big)},\quad
\widetilde b_T(v)=\min_{\kappa\in\mathcal K}\sqrt{\alpha_+(\widehat V_T(v)+\kappa)\Big(\log\big(1+\tfrac{\widehat V_T(v)}{\kappa}\big)+2\log\frac{|\mathcal K||\mathcal V|}{\delta}+m_T\log\frac{\alpha_+}{\alpha_-}\Big)}.
```

   Scalar covariance inflation $`\gamma\ge\alpha_+`$ removes multiplicative underestimation ($`\alpha_+/\gamma\le1`$) while leaving the spectral condition ratio $`\alpha_+/\alpha_-`$ invariant, cleanly separating variance underestimation from lag-misspecification selection drift.

---

### B2 & B3. Failure of iid Confidence (Including LRV Inflation) and Spatiotemporal Contrasts

- **Proposition B2 (Block inflation).** For $`b`$ consecutive noiseless readings, $`\mathrm{Var}(\bar X_i)=(G_0)_{ii}f_i(b)/b`$ with $`f_i(b)=1+2\sum_{h=1}^{b-1}(1-h/b)\rho_i(h)`$. Moreover, under adaptive UCB sampling, **inflating a sample-mean iid radius by the long-run variance $`\Omega_i+r`$ still fails in 200/200 worlds at $`\varphi\ge0.8`$** (`OVERNIGHT_2026-11-26` E2b): adaptive persistence keeps the learner on an arm during positive excursions, biasing the unweighted sample mean at scale $`\gg n^{-1/2}`$.
- **Proposition B3 (Long-run modes and slate contrasts).** Simultaneous consecutive contrasts satisfy $`n\mathrm{Var}(\bar Y_i-\bar Y_j)\to\Omega_{ii}+\Omega_{jj}-2\Omega_{ij}`$ with $`\Omega=D_c^{-1}Q_GD_c^{-1}+rI`$.

## Updated Empirical Summary (Reconciling October Upper-Bound vs. November–December Two-Sided Checks)

1. **Two-sided vs. upper-bound coverage (`OVERNIGHT_2026-11-26` E1 & E2, 100–200 seeds/cell):**
   - Earlier October notes reported 0% violations for one-at-a-time iid sampling and "never violated" for $`B1'/B1''`$; **those counts tracked upper bounds only**.
   - Counted **two-sidedly** (including lower bounds and contrasts), **iid confidence fails in 89–100/100 runs at $`\varphi\ge0.5`$ even under one-at-a-time sampling** (and 200/200 runs on Wikipedia slates), while $`B1'`$ and $`B1''`$ violate in **0–4/100 runs** on the 20-arm toy (matching nominal $`\delta=0.05`$), and under known dynamics **Multi-Scale (T2)** and **Predictable Contrasts (B1‴)** had **0/200 violations** across all 2,920 days and all 471 arm/component/pairwise bounds (and at most `3/200 = 1.5%` under uninflated 365-day prefix-fitted AR(7) dynamics, well inside $`\delta=0.05`$).
2. **Wikipedia-calibrated worlds (`N=30`, AR(7), 200 worlds across 2, 4, and 8 yr):**
   - At 2 years ($`k=5`$, known dynamics), SP-UCB mean regret is `197.7` for Multi-Scale (`177.1 ± 3.8` when intersected with B1‴ across 200 worlds), against `443.3` for $`B1''`$ and `603.9` for the ridge ellipsoid; successive elimination with Multi-Scale drops two-thirds of arms (`10.5` kept vs. `30` for $`B1''`$).
   - Across 200 worlds, B1‴ breaks the $`\sqrt{\chi^2_{30,0.95}}=6.62`$ ellipsoid floor (SE multiplier `5.25–5.66` vs. `6.60–7.20` for Multi-Scale), cutting median certified top-two separation by 42%: from **4.3 yr (1,571 d)** to **2.5 yr (914 d)** (`92.5%` separated by year 4 vs. `37.0%` for Multi-Scale) under known dynamics, and from **2.7 yr (985 d)** to **1.6 yr (569 d)** (`63.5%` separated within 2 years, `97.5%` by year 4) under fitted dynamics (`GEMINI_2026-12-01`).
