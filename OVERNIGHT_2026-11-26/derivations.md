# Derivations written on 26–27 November 2026

Two results, each proved in full below, and one conjecture that is supported numerically but **not proved**. Notation follows `kdd/submission/main.tex`: rewards $`X_{i,t}=\mu_i+z_{i,t}`$, observation $`Y_t=X_{a_t,t}+\xi_t`$ with $`\xi_t\sim N(0,r)`$, innovation regression $`R_t=u_t^\top\mu+\epsilon_t`$ with $`\epsilon_t\mid\mathcal H_t,a_t\sim N(0,1)`$ (Theorem "Predictable innovation experiments"), information $`\mathcal I_T=\sum_tu_tu_t^\top`$, score $`W_T=\sum_tu_t\epsilon_t`$, so that $`q_T=\sum_tu_tR_t=\mathcal I_T\mu+W_T`$.

| Result | Status |
| --- | --- |
| T1(a). Per-pull information of an independent AR(1) arm is at least $`(1-\varphi)^2/(q+r)`$ | Proved (Lemma 1). Sharper than the draft's $`(1-\varphi)^2/(V+r)`$; equals the long-run rate $`1/\Omega`$ when $`r=0`$ |
| T1(b). Scalar certificate for independent shocks (B1′) | Proved (Proposition 1). It was stated in `research/correlated_arms/README.md`; the proof is written out here with the exact radius |
| T1(c). Logarithmic, gap-dependent mean-regret bound for certified UCB and certified pooling on independent AR(1) arms | Proved (Theorem 1) |
| T1(d). Per-pull information is at least $`1/(\Omega+r)`$ for every $`r\ge0`$ | **Not proved.** Held in every one of 126 parameter cells × 163 schedules (`code/t1_check.py`). The obvious inductive invariant is false (see the end of T1) |
| T2. Mixing prior decoupled from the ridge; finite family of mixing precisions | Proved (Proposition 2). A direct extension of the method of mixtures |
| E0. Coordinate-score polytope | Valid by the same scalar bounds, but numerically no better than the ellipsoid; not pursued |

---

## T1. Independent AR(1) arms: sharp information, scalar certificate, logarithmic regret

**Setting.** $`Q_G=\mathrm{diag}(q_i)`$. Arm $`i`$ follows $`z_{i,t}=\varphi_iz_{i,t-1}+\eta_{i,t}`$ with $`0\le\varphi_i<1`$, stationary variance $`V_i=q_i/(1-\varphi_i^2)`$, long-run variance $`\Omega_i=q_i/(1-\varphi_i)^2=V_i(1+\varphi_i)/(1-\varphi_i)`$. Sensor variance $`r\ge0`$ with $`q_i+r>0`$. Means satisfy $`|\mu_i|\le B_\infty`$.

### Step 0. The filter decouples

In the proof of the innovation-regression theorem the state is $`s_t=z_t`$ (order one, $`C=I`$), with $`z_t\mid\mu,\mathcal H_t\sim N(g_t+D_t\mu,P_t)`$, $`g_1=0`$, $`D_1=0`$, $`P_1=\Gamma=\mathrm{diag}(V_i)`$ and $`F=\mathrm{diag}(\varphi_i)`$.

*Claim: $`D_t`$ and $`P_t`$ are diagonal for every $`t`$.* Induction. If they are diagonal and arm $`a`$ is read, then $`v_{t,a}=e_a+D_t^\top e_a=(1+D_{aa})e_a`$, $`d=P_{aa}+r`$, $`k_t=P_te_a/d=(P_{aa}/d)e_a`$, and

```math
D_t^+=D_t-k_tv_{t,a}^\top=D_t-\tfrac{P_{aa}}{d}(1+D_{aa})\,e_ae_a^\top,\qquad P_t^+=P_t-k_te_a^\top P_t=P_t-\tfrac{P_{aa}^2}{d}\,e_ae_a^\top ,
```

both diagonal. Prediction gives $`D_{t+1}=FD_t^+`$ and $`P_{t+1}=FP_t^+F+Q_G`$, diagonal again. ∎

So $`u_t=\frac{1+D_{t,aa}}{\sqrt{d_t}}e_{a_t}`$ has one nonzero entry, $`\mathcal I_T`$ is diagonal, and for each arm the scalar quantities

```math
I_i(T)=\sum_{t\le T:\,a_t=i}u_t^2,\qquad W_i(T)=\sum_{t\le T:\,a_t=i}u_t\epsilon_t,\qquad q_i(T)=I_i(T)\mu_i+W_i(T)
```

(writing $`u_t`$ for the nonzero entry) carry everything about $`\mu_i`$.

### Lemma 1 (per-pull information)

Fix an arm and drop its index. Let $`v=1+D`$ and $`P`$ be its filter coefficient and predictive variance immediately before one of its readings, under any (adaptive) schedule. Then

```math
\frac{(1-\varphi)^2}{q+r}\ \le\ u^2=\frac{v^2}{P+r}\ \le\ \frac1{q+r}.
```

*Proof.* Between two readings of this arm only the prediction step acts on its coordinates (Step 0), so the arm's state evolves by two maps.

*Reading.* With $`k=P/(P+r)\in[0,1]`$: $`D^+=D-k(1+D)`$ and $`P^+=P-kP`$, that is

```math
v^+=(1-k)\,v,\qquad P^+=(1-k)\,P .
```

*Prediction over a gap of $`h\ge1`$ rounds.* With $`a=\varphi^h\in[0,\varphi]`$: $`D\leftarrow\varphi^hD^+`$ and $`P\leftarrow\varphi^{2h}P^++q\sum_{j<h}\varphi^{2j}`$, that is

```math
v'=1-a+a\,v^+,\qquad P'=a^2P^++(1-a^2)V .
```

Before the first reading, $`(v,P)=(1,V)`$.

1. *$`0\le v\le1`$.* Initially $`v=1`$. A reading multiplies $`v`$ by $`1-k\in[0,1]`$; a prediction maps $`v^+\in[0,1]`$ to a convex combination of 1 and $`v^+`$.
2. *$`q\le P\le V`$ before every reading.* Initially $`P=V`$. After a prediction, $`P'\ge(1-a^2)V\ge(1-\varphi^2)V=q`$, and $`P'\le a^2P+(1-a^2)V\le V`$ because $`P^+\le P\le V`$.
3. *Invariant: $`v\ge\beta_0P`$ with $`\beta_0=1/((1+\varphi)V)`$ before every reading.* Initially $`1\ge V\beta_0=1/(1+\varphi)`$. A reading scales $`v`$ and $`P`$ by the same factor, so $`v^+\ge\beta_0P^+`$. After the prediction,

```math
v'-\beta_0P'\ \ge\ 1-a+a\beta_0P^+-\beta_0a^2P^+-\beta_0(1-a^2)V=(1-a)\big[1-\beta_0(1+a)V\big]+a(1-a)\beta_0P^+\ \ge0,
```

   because $`\beta_0(1+a)V=(1+a)/(1+\varphi)\le1`$ for $`a\le\varphi`$.
4. *Lower bound.* The map $`x\mapsto x^2/(x+r)`$ is nondecreasing on $`x\ge0`$. By 3 and 2,

```math
\frac{v^2}{P+r}\ \ge\ \beta_0^2\frac{P^2}{P+r}\ \ge\ \beta_0^2\frac{q^2}{q+r}=\frac{(1-\varphi^2)^2V^2}{(1+\varphi)^2V^2\,(q+r)}=\frac{(1-\varphi)^2}{q+r}.
```

5. *Upper bound.* $`v\le1`$ and $`P\ge q`$. ∎

**Remarks.**
- The draft's constant is $`(1-\varphi)^2/(V+r)`$. Since $`q=(1-\varphi^2)V\le V`$, Lemma 1 is never weaker and is strictly stronger when $`\varphi>0`$.
- Write the bound as $`1/(\Omega+r/(1-\varphi)^2)`$. With $`r=0`$ it is exactly $`1/\Omega`$, the reciprocal of the long-run variance, and it is attained in the limit of consecutive readings. So for noiseless readings **the iid count bound carries over with $`\sigma^2`$ replaced by the long-run variance, for every schedule, not only asymptotically.**
- *Not proved (T1(d)):* that the increment is at least $`1/(\Omega+r)`$ when $`r>0`$. `code/t1_check.py` found no schedule that violates it (126 parameter cells, 163 schedules each, minimum ratio 1.0000). The natural inductive invariant $`v^2(\Omega+r)\ge P+r`$ is **not** preserved by the two maps from an arbitrary point of the invariant set (a numerical search finds violations of the induction step at $`P=V`$, for example $`\varphi=0.81`$, $`r=2V`$), so a proof needs a finer description of the reachable set. The paper states only Lemma 1.

### Proposition 1 (scalar certificate, B1′)

Let $`\alpha>0`$, $`J_i=\alpha+I_i`$, $`\hat\mu_i=q_i/J_i`$. For a partition into components $`C_c`$ with valid widths $`\varepsilon_c\ge\max_{i,j\in C_c}|\mu_i-\mu_j|`$ let $`J_c=\alpha+\sum_{i\in C_c}I_i`$ and $`\hat\mu_c=\sum_{i\in C_c}q_i/J_c`$. With $`\delta'=\delta/(N+M)`$ define

```math
\rho(J)=\sqrt{\frac{2\log(1/\delta')+\log(J/\alpha)}{J}}+\frac{\alpha B_\infty}{J}.
```

With probability at least $`1-\delta`$, simultaneously for all rounds, arms and components,

```math
|\hat\mu_i-\mu_i|\le\rho(J_i),\qquad v_c\le\hat\mu_c+\rho(J_c)+\varepsilon_c .
```

*Proof.* Fix $`i`$ and $`\theta\in\mathbb R`$. Because $`\epsilon_t\mid\mathcal H_t,a_t\sim N(0,1)`$ and $`u_t\mathbf 1\{a_t=i\}`$ is determined by $`(\mathcal H_t,a_t)`$,

```math
M_T(\theta)=\exp\big(\theta W_i(T)-\tfrac12\theta^2I_i(T)\big)
```

is a nonnegative martingale with $`M_0=1`$ (rounds with $`a_t\ne i`$ multiply it by 1). Mixing over $`\theta\sim N(0,1/\alpha)`$ gives the nonnegative martingale $`\sqrt{\alpha/J_i}\exp(W_i^2/(2J_i))`$ with initial value 1. Ville's inequality gives, with probability at least $`1-\delta'`$, for all $`T`$,

```math
|W_i(T)|\le\sqrt{J_i\,(2\log(1/\delta')+\log(J_i/\alpha))}.
```

Since $`\hat\mu_i-\mu_i=(W_i-\alpha\mu_i)/J_i`$, the arm statement follows. For a component, $`W_c=\sum_{i\in C_c}W_i=\sum_{t:a_t\in C_c}u_t\epsilon_t`$ is again a scalar martingale with quadratic variation $`I_c=J_c-\alpha`$, and $`\sum_{i\in C_c}q_i=I_c\bar\mu_c+W_c`$ with $`\bar\mu_c=\sum_iI_i\mu_i/I_c\in[v_c-\varepsilon_c,v_c]`$ (when $`I_c=0`$ the claimed bound is at least $`B_\infty\ge v_c`$). The same mixture bound gives $`|\hat\mu_c-\bar\mu_c|\le\rho(J_c)`$, hence $`v_c\le\bar\mu_c+\varepsilon_c\le\hat\mu_c+\rho(J_c)+\varepsilon_c`$. A union bound over the $`N+M`$ scalar processes completes the proof. ∎

The construction needs diagonal $`Q_G`$: with correlated shocks $`u_t`$ has several nonzero entries and $`q_i`$ involves other arms' means.

### Theorem 1 (logarithmic mean regret for independent AR(1) arms)

Let $`\kappa_i=(1-\varphi_i)^2/(q_i+r)`$, $`\kappa_c=\min_{i\in C_c}\kappa_i`$, $`\underline s=\min_i(q_i+r)`$ and

```math
\beta_T=\sqrt{2\log\tfrac{N+M}{\delta}+\log\Big(1+\frac{T}{\alpha\,\underline s}\Big)}+\sqrt\alpha\,B_\infty .
```

Run SP-UCB with the bounds of Proposition 1: $`U_i=\hat\mu_i+\rho(J_i)`$, $`U_c=\min\{\max_{i\in C_c}U_i,\ \hat\mu_c+\rho(J_c)+\varepsilon_c\}`$, select $`c_t\in\arg\max_cU_c`$ and pull $`\arg\max_{i\in C_{c_t}}U_i`$. With probability at least $`1-\delta`$,

```math
R_\mu(T)\le\sum_{c\in\mathcal O}A'_c+\sum_{c\notin\mathcal O}\min\{A'_c,H'_c\},\quad
A'_c=\sum_{i\in C_c:\Delta_i>0}\Big(\Delta_i+\frac{4\beta_T^2}{\kappa_i\Delta_i}\Big),\quad
H'_c=(\Gamma_c+\varepsilon_c)\Big(1+\frac{4\beta_T^2}{\kappa_c(\Gamma_c-\varepsilon_c)^2}\Big),
```

with $`H'_c=\infty`$ unless $`\varepsilon_c<\Gamma_c`$. Without pooling ($`M=0`$, every arm its own component) this is $`R_\mu(T)\le\sum_{i:\Delta_i>0}\big(\Delta_i+4\beta_T^2(q_i+r)/((1-\varphi_i)^2\Delta_i)\big)`$.

*Proof.* Work on the event of Proposition 1.

*Radius in counts.* Let $`n`$ be the number of readings of arm $`i`$ so far. By Lemma 1, $`\alpha+\kappa_in\le J_i\le\alpha+n/(q_i+r)`$. Therefore

```math
\rho(J_i)\le\sqrt{\frac{2\log(1/\delta')+\log(1+n/(\alpha(q_i+r)))}{\alpha+\kappa_in}}+\frac{\alpha B_\infty}{\alpha+\kappa_in}\le\frac{\beta_T}{\sqrt{\alpha+\kappa_in}},
```

using $`n\le T`$ and $`\alpha/(\alpha+\kappa_in)\le\sqrt{\alpha/(\alpha+\kappa_in)}`$. For a component with $`N_c`$ readings in total, $`\alpha+\kappa_cN_c\le J_c\le\alpha+N_c/\underline s`$ and the same bound holds with $`\kappa_c`$.

*Arms.* If arm $`i`$ in component $`c`$ is pulled at round $`t`$, then $`U_i=\max_{j\in C_c}U_j\ge U_c\ge U_{c^\star}\ge\mu^\star`$, where $`c^\star`$ contains an optimal arm and $`U_{c^\star}\ge v_{c^\star}=\mu^\star`$ on the event. Also $`U_i\le\mu_i+2\rho(J_i)`$. So $`\Delta_i\le2\beta_T/\sqrt{\alpha+\kappa_in}`$, which gives $`n\le4\beta_T^2/(\kappa_i\Delta_i^2)`$ before the pull and at most $`1+4\beta_T^2/(\kappa_i\Delta_i^2)`$ pulls in total.

*Components.* If a suboptimal component $`c`$ with $`\varepsilon_c<\Gamma_c`$ is selected, then $`\mu^\star\le U_c\le\hat\mu_c+\rho(J_c)+\varepsilon_c\le\bar\mu_c+2\rho(J_c)+\varepsilon_c\le v_c+\varepsilon_c+2\rho(J_c)`$, so $`\Gamma_c-\varepsilon_c\le2\beta_T/\sqrt{\alpha+\kappa_cN_c}`$ and the component is selected at most $`1+4\beta_T^2/(\kappa_c(\Gamma_c-\varepsilon_c)^2)`$ times. Each such pull costs at most $`\Gamma_c+\varepsilon_c`$.

Taking, for each component, the smaller of the arm-wise and component-wise totals gives the claim, exactly as in the iid theorem (A1). ∎

**Reading.** The bound is the iid theorem with $`8\sigma^2\ell`$ replaced by $`4\beta_T^2/\kappa`$. For noiseless readings $`1/\kappa_i=\Omega_i`$: the price of persistence in logarithmic mean regret is the long-run variance, $`(1+\varphi)/(1-\varphi)`$ times the marginal variance, not $`(1-\varphi)^{-2}`$. With sensor noise the proved constant is $`\Omega_i+r/(1-\varphi_i)^2`$.

**Experiment that tests it:** E2b in `PROGRESS.md`.

---

## T2. Multi-scale mixture certificate (correlated shocks, general AR)

**Setting.** The general model of the paper; $`H=\alpha I+\lambda L_\mu`$ with $`\alpha>0`$, $`J_T=H+\mathcal I_T`$, $`\hat\mu_T=J_T^{-1}q_T`$, $`\mu^\top L_\mu\mu\le S^2`$, $`\|\mu\|\le B`$.

### Proposition 2

Let $`\mathcal M`$ be a finite set of positive-definite $`N\times N`$ matrices and $`(\delta_M)_{M\in\mathcal M}`$ positive numbers with $`\sum_M\delta_M\le\delta`$, all fixed before any observation. Define

```math
\gamma_T(M)=\sqrt{\log\frac{\det(\mathcal I_T+M)}{\det M}+2\log\frac1{\delta_M}} .
```

With probability at least $`1-\delta`$, simultaneously for all $`T`$, all $`v\in\mathbb R^N`$ and all $`M\in\mathcal M`$,

```math
|v^\top(\hat\mu_T-\mu)|\ \le\ \gamma_T(M)\sqrt{v^\top J_T^{-1}(\mathcal I_T+M)J_T^{-1}v}\ +\ \sqrt{\alpha B^2+\lambda S^2}\,\|v\|_{J_T^{-1}} .
```

The certificate uses the minimum of the right-hand side over $`M\in\mathcal M`$. For $`\mathcal M=\{H\}`$ it is the paper's theorem, because $`J_T^{-1}(\mathcal I_T+H)J_T^{-1}=J_T^{-1}`$.

*Proof.* For fixed $`\theta\in\mathbb R^N`$, $`\exp(\theta^\top W_T-\tfrac12\theta^\top\mathcal I_T\theta)`$ is a nonnegative martingale with initial value 1, because $`u_t`$ is predictable and $`\epsilon_t\mid\mathcal H_t,a_t\sim N(0,1)`$. Mixing over $`\theta\sim N(0,M^{-1})`$ gives the nonnegative martingale

```math
\sqrt{\frac{\det M}{\det(\mathcal I_T+M)}}\ \exp\Big(\tfrac12\|W_T\|^2_{(\mathcal I_T+M)^{-1}}\Big),
```

again with initial value 1. By Ville's inequality, with probability at least $`1-\delta_M`$, $`\|W_T\|_{(\mathcal I_T+M)^{-1}}\le\gamma_T(M)`$ for all $`T`$. A union bound over $`\mathcal M`$ makes all of these hold together with probability at least $`1-\delta`$.

On that event, use $`\hat\mu_T-\mu=J_T^{-1}(W_T-H\mu)`$. For the stochastic part, Cauchy–Schwarz in the inner product of $`\mathcal I_T+M`$ gives

```math
|v^\top J_T^{-1}W_T|=|(J_T^{-1}v)^\top W_T|\le\|J_T^{-1}v\|_{\mathcal I_T+M}\,\|W_T\|_{(\mathcal I_T+M)^{-1}} .
```

For the bias, $`|v^\top J_T^{-1}H\mu|\le\|v\|_{J_T^{-1}}\sqrt{\mu^\top HJ_T^{-1}H\mu}\le\|v\|_{J_T^{-1}}\sqrt{\mu^\top H\mu}`$ because $`J_T\succeq H`$ implies $`HJ_T^{-1}H\preceq H`$, and $`\mu^\top H\mu\le\alpha B^2+\lambda S^2`$. ∎

**Consequences.** Every statement of the paper that is proved "on the event of the confidence theorem" (valid pooling, realized-information rejection, the optimal-stopping remark) holds with this radius in place of $`\beta_T\|v\|_{J_T^{-1}}`$, because those proofs use only that the radius bounds $`|v^\top(\hat\mu-\mu)|`$ for all $`v`$ and $`T`$.

**Why it is narrower.** Take $`M=\kappa M_0`$ and let $`\lambda_1,\dots,\lambda_N`$ be the generalized eigenvalues of $`(\mathcal I_T,M_0)`$. Then $`\gamma_T^2=\sum_k\log(1+\lambda_k/\kappa)+2\log(1/\delta_M)`$, and when $`\mathcal I_T\approx\lambda M_0`$ and $`\alpha`$ is small the quadratic form is about $`(1+\kappa/\lambda)\,v^\top\mathcal I_T^{-1}v`$. The squared multiplier of the standard error is then about

```math
(1+\kappa/\lambda)\,\big(N\log(1+\lambda/\kappa)+2\log(1/\delta_M)\big),
```

minimized near $`\kappa\approx\lambda`$ at roughly $`2(N\log2+2\log(1/\delta_M))`$. The paper's choice $`M=H=\alpha I`$ gives $`N\log(\lambda/\alpha)+2\log(1/\delta)`$, which grows without bound as the sensor noise shrinks or the horizon grows. A grid of scales keeps the multiplier near its optimum at every time at a cost of $`2\log|\mathcal M|`$. The shape $`M_0`$ matters when the information is far from isotropic: with the innovation precision $`Q_G^{-1}`$ (the information shape of full-field observation with common dynamics, by the long-run information proposition) the generalized eigenvalues were within a factor 1.2 of each other on the Wikipedia-calibrated world under random slates, against a factor 130 for $`M_0=I`$.

**What it does not do.** It is still an all-direction ellipsoid, so the multiplier cannot fall below the fixed-sample value $`\sqrt{\chi^2_{N,1-\delta}}`$ (6.6 for $`N=30`$); pointwise ±2 standard errors is out of reach for any all-direction set. It assumes known dynamics exactly as the original theorem does; with a fitted $`Q_G`$ the shape $`M_0`$ is still fixed before the test data, so validity is not affected by the choice of $`M_0`$, only by the misspecified likelihood, as before.

**Choice used in the experiments.** $`M_0=Q_G^{-1}`$ scaled to unit determinant; $`\kappa\in\{10^{-1},10^{-0.5},\dots,10^{6}\}`$ (15 values); $`\delta_M=\delta/15`$; $`\alpha=1/N`$, $`\lambda=0`$, $`B=\sqrt N`$ as in the existing code.

---

## E0. Coordinate-score polytope (valid, not useful)

With correlated shocks each coordinate score $`W_j=\sum_tu_{t,j}\epsilon_t`$ is still a scalar martingale with quadratic variation $`(\mathcal I_T)_{jj}`$, so the scalar mixture bound gives $`|W_j|\le h_j`$ for all $`j`$ and $`T`$ at level $`\delta/N`$ each. On that event, for every $`v`$,

```math
|v^\top(\hat\mu_T-\mu)|=|(J_T^{-1}v)^\top(W_T-\alpha\mu)|\le\sum_j|(J_T^{-1}v)_j|\,(h_j+\alpha B_\infty).
```

This is the exact support function of the set that the B1″ interval iteration relaxes, so it is never wider than B1″ (by comparing the Neumann series of the iteration with $`|J^{-1}|`$ entrywise). On the Wikipedia-calibrated world it gave a median arm width of 0.68 against 1.74 for B1″ and 0.70 for the ellipsoid, and a wider best-against-second contrast than the ellipsoid (0.72 against 0.57). The ℓ1 geometry loses what the smaller union bound gains whenever the information matrix is far from diagonally dominant. Recorded as a negative result.
