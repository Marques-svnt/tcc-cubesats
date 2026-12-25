# GLOSSARY.md — Canonical Domain Vocabulary (FUV v3.0)

This glossary defines the canonical engineering and computational terminology used across the `tcc-cubesats` codebase and manuscripts, aligned strictly with **FUV v3.0** ([`truth.json`](truth.json)).

---

## Core Structural & Geometric Terms

### 1U CubeSat Chassis
Standardized nanosatellite primary structure complying with the CalPoly CubeSat Design Specification (CDS): external envelope $100.0 \times 100.0 \times 113.5\text{ mm}$ with four continuous $8.5 \times 8.5\text{ mm}$ monolithic deployer guide rails.

### Reference Design $\mathbf{x}_0$ vs. Selected Design $\mathbf{x}^*$
- **$\mathbf{x}_0$ (reference crossed cell):** $\theta = 65.75^\circ$, $t = 0.613\text{ mm}$, $l = 10.42\text{ mm}$, $h = 14.85\text{ mm}$; $h/l = 1.425 < 2\sin\theta = 1.824$ (crossed struts). Homogenized $\nu_{zx}^H = +2.041$ (RVE mesh $96$, $\epsilon = 10^{-3}$; $+2.282$ at $\epsilon = 10^{-5}$).
- **$\mathbf{x}^*$ (selected FUV v3.0 design):** $\theta = 48.56^\circ$, $t = 0.616\text{ mm}$, $l = 9.25\text{ mm}$, $h = 13.83\text{ mm}$, $\rho_{\text{rel,voxel}} = 0.2215$, structural mass **$m = 0.1672\text{ kg}$**, fundamental frequency **$f_1 = 859.33\text{ Hz}$** (`guided_rails`), macro rail stress $\sigma_{3\sigma} = 1.723\text{ MPa}$, payload acceleration $G_{\text{rms,pay}} = 15.402\text{ G}_{\text{rms}}$, transmissibility **$T = 1.092$** (nominal $14.1\text{ G}_{\text{rms}}$; $1.090$ relative to integrated PSD $14.136\text{ G}_{\text{rms}}$).

### Geometric Crossing Criterion
Exact condition distinguishing an **open** re-entrant cell (capable of negative Poisson's ratio) from a **self-crossed** cell (behaving as a 3D X-braced frame) for finite strut wall thickness $t$:
$$h/l > 2\sin\theta + t/l \quad \text{(open, non-crossing)} \qquad \text{vs.} \qquad h/l \le 2\sin\theta + t/l \quad \text{(crossed, X-braced)}$$
Both $\mathbf{x}_0$ and $\mathbf{x}^*$ violate the open condition and are therefore **not auxetic**.

### Effective Homogenized Poisson's Ratio ($\nu_{zx}^H$)
Out-of-plane/in-plane effective Poisson's ratio extracted from periodic 3D FEM homogenization (voxel RVE mesh $96$, void stiffness $\epsilon = 10^{-5}$):
- Crossed reference $\mathbf{x}_0$: $\nu_{zx}^H = +2.041$ ($\epsilon=10^{-3}$) / $+2.282$ ($\epsilon=10^{-5}$) — positive.
- Selected $\mathbf{x}^*$: $\nu_{zx}^H = +1.062$ ($\epsilon=10^{-5}$) — positive.
- Non-crossing control ($h = 25\text{ mm}$): $\nu_{zx}^H = -1.480$ ($\epsilon=10^{-3}$) / $-1.588$ ($\epsilon=10^{-5}$) — genuinely auxetic.

### Voxel Void Stiffness Ratio ($\epsilon$)
Regularization stiffness multiplier assigned to void voxels during periodic homogenization (`ER = epsilon * E_s`). In bending-dominated open cells, $\epsilon = 10^{-3}$ artificially stiffens the void phase; FUV v3.0 adopts $\epsilon = 10^{-5}$ as the converged baseline.

### Deployer Rails & P-POD Boundary Conditions
Three idealized support models evaluated in `scikit-fem` (TetP2 `16×32`):
- **`guided_rails`:** Rigid lateral support along the four $8.5 \times 8.5\text{ mm}$ deployer rails (design case; $f_1 = 859.33\text{ Hz}$, $MS_{\text{wall}} = +3.89$, $MS_e = +0.94$).
- **`elastic_guides`:** Linear lateral springs ($k_{\text{guide}} = 10^3\text{ N/mm}$). **Inconclusive** because the $3\sigma$ lateral displacement ($1.04\text{ mm}$) exceeds the nominal P-POD rail clearance ($0.20\text{ mm}$) without unilateral contact modeling.
- **`clamped_feet`:** Bottom rail feet clamped with no lateral guidance ($f_1 = 644.10\text{ Hz}$; fails yield $MS_{\text{wall}} = -0.58$ and fatigue $MS_e = -0.83$ at $2.00\text{ kg}$ total mass).

---

## Materials & Additive Manufacturing (DfAM)

### AlSi10Mg (L-PBF, EOS As-Manufactured Vertical)
Reference aerospace aluminum alloy in [`configs/material_alsi10mg.yaml`](configs/material_alsi10mg.yaml): **as-manufactured (no heat treatment), vertical build** (EOS M 290, $30\ \mu\text{m}$ layer):
$E_s = 68.0\text{ GPa}$, $\nu_s = 0.33$, $\rho_s = 2680\text{ kg/m}^3$, $\sigma_y = 230.0\text{ MPa}$, $\sigma_u = 460.0\text{ MPa}$, elongation $A = 6.3\%$. (EOS stress-relieved sensitivity scenario: $200/310\text{ MPa}$.)

### L-PBF DfAM Constraints
Design rules enforced in [`configs/optimization_bounds.yaml`](configs/optimization_bounds.yaml):
- Minimum strut wall thickness: **$t \ge 0.50\text{ mm}$** (range $[0.50, 1.80]\text{ mm}$).
- Minimum self-supporting overhang angle: $\theta_{\text{overhang}} \ge 45^\circ$.
- Minimum powder evacuation clearance: $\ge 1.5\text{ mm}$.

---

## Dynamic Analysis, Fatigue & Surrogates

### NASA GEVS (GSFC-STD-7000B)
General Environmental Verification Standard random vibration qualification profile for hardware $< 22.7\text{ kg}$: **$14.1\text{ G}_{\text{rms}}$** nominal ($14.136\text{ G}_{\text{rms}}$ integrated), $20$–$2000\text{ Hz}$, $120\text{ s}$/axis, $\zeta = 2.0\%$. Breakpoints: $0.026\text{ g}^2/\text{Hz}$ ($20\text{ Hz}$), $0.160\text{ g}^2/\text{Hz}$ ($50$–$800\text{ Hz}$), $0.026\text{ g}^2/\text{Hz}$ ($2000\text{ Hz}$).

### Dynamic Transmissibility ($T$)
Ratio of payload RMS acceleration to base input RMS acceleration. At $\mathbf{x}^*$ (`guided_rails`, Z-axis): **$T = 1.092$** (nominal $14.1\text{ G}_{\text{rms}}$; $1.090$ integrated), representing slight high-frequency **amplification**, **not** attenuation.

### Bloch–Floquet Dispersion Analysis
Periodic unit-cell wave propagation eigenvalue problem (`BlochFloquetAnalyzer`). For $\mathbf{x}_0$ (mesh $128$), the first optical branch opens at $39.94\text{ kHz}$ with **0 complete bandgaps** and wavelength ratio $a/\lambda \le 0.0042 \ll 1$ across $20$–$2000\text{ Hz}$.

### Primary Fatigue Metric ($MS_e$) vs. Spectral Damage ($D$)
- **Primary gate ($MS_e$):** Stress-ratio margin $\sigma_e / \sigma_{3\sigma,\text{wall}} - 1$ against the *as-built* Marin-corrected endurance limit $\sigma_e = 75.0 \times 0.610 = 45.7\text{ MPa}$ ($FS = 1.0$): $+0.94$ (`guided_rails`), $-0.83$ (`clamped_feet`, $2.00\text{ kg}$).
- **Spectral damage ($D_{\text{Dirlik}}, D_{\text{TB}}, D_{\text{Steinberg}}$):** Auxiliary Palmgren–Miner metrics ($1.63\text{–}2.39 \times 10^{-15}$ on the macro rail). Values far below $10^{-6}$ reflect Basquin extrapolation below $\sigma_e$ and are **not** used as the primary design gate.

### Physics-Guided ResNet Surrogate & Prior Bias
Ten-seed ensemble trained on $N = 230$ FEA designs ($R^2_{f_1} = 0.904 \pm 0.065$ per-seed mean; $0.898$ pooled; NRMSE $7.59\%$). At $\mathbf{x}^*$, the surrogate underpredicts $f_1$ by **$-10.24\%$** ($771.32$ vs. $859.33\text{ Hz}$). Ablation ($K=5$ independent ensembles) attributes $-10.03\text{ pp}$ ($p = 4.0 \times 10^{-4}$) to the monotonicity prior applied to the invalid post-crossing analytical relative density.

### Single Source of Truth (`truth.json`, FUV v3.0)
Versioned JSON registry of all verified numerical results across solvers, studies (`F1`/`F3`), and benchmarks. All LaTeX macros and documentation tables derive from it via `make check`.
