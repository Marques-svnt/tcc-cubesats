# Canonical Engineering Parameters Matrix (FUV v3.0)

> [!IMPORTANT]
> **Single Source of Truth:** This document mirrors [`truth.json`](../truth.json) (**FUV v3.0**, reference commit `6d7f0b71`). Do **not** edit numbers manually; regenerate/verify via `make check` when `truth.json` changes. All pre-FUV v3.0 parameter sets and earlier standard revisions are obsolete and must never be cited.

---

## 1. Material Properties — EOS AlSi10Mg (L-PBF, As-Manufactured Vertical)

Source: `configs/material_alsi10mg.yaml` (no heat treatment; EOS M 290, $30\ \mu\text{m}$ layer).

| Symbol | Property | Canonical Value | Unit | Notes / Provenance |
| :---: | :--- | :---: | :---: | :--- |
| $E_s$ | Young's modulus | $68.0$ | GPa | Assumed reference value |
| $\nu_s$ | Poisson's ratio | $0.33$ | — | Assumed reference value |
| $\rho_s$ | Mass density | $2680$ | $\text{kg/m}^3$ | Assumed reference value (`configs/material_alsi10mg.yaml`) |
| $\sigma_y$ | Yield strength ($0.2\%$) | $230.0$ | MPa | EOS AlSi10Mg datasheet (01/2022), vertical as-manufactured |
| $\sigma_u$ | Ultimate tensile strength | $460.0$ | MPa | EOS AlSi10Mg datasheet (01/2022), vertical as-manufactured |
| $A$ | Elongation at break | $6.3$ | $\%$ | EOS AlSi10Mg datasheet (01/2022) |
| $HV$ | Vickers hardness | $115$ ($100$–$125$) | HV0.3 | Assumed from literature (not in EOS datasheet) |
| $\sigma_{e,\text{mach}}$ | Fatigue limit ($10^7$, $R=-1$) | $75.0$ | MPa | Assumed machined reference |
| $k_a$ | Marin surface factor (*as-built*) | $0.6097$ | — | *As-forged* curve (`a=272, b=-0.995`); $\sigma_{e,\text{ab}} = 45.73\text{ MPa}$ |
| $m, C$ | Basquin parameters | $6.8,\ 1.2\times 10^{20}$ | — | Auxiliary damage metrics only |
| $FS_y / FS_u$ | Safety factors | $1.25 / 1.40$ | — | $\sigma_{\text{adm,y}} = 184.0\text{ MPa}$ |

*EOS stress-relieved sensitivity scenario (90 min at $270^\circ\text{C}$):* $\sigma_y = 200.0\text{ MPa}$, $\sigma_u = 310.0\text{ MPa}$.

---

## 2. NASA GEVS Random Vibration Environment (GSFC-STD-7000B)

Source: `configs/gevs_specs.yaml` (qualification, hardware $< 22.7\text{ kg}$).

| Frequency (Hz) | PSD ($\text{g}^2/\text{Hz}$) | Slope / Segment |
| :---: | :---: | :--- |
| $20$ | $0.026$ | $+6\text{ dB/octave}$ ramp up |
| $50$–$800$ | $0.160$ | Flat qualification plateau |
| $2000$ | $0.026$ | $-6\text{ dB/octave}$ ramp down |

- Nominal overall level: **$14.1\text{ G}_{\text{rms}}$** (numerical integral of profile: **$14.1356\text{ G}_{\text{rms}}$**).
- Duration: $120.0\text{ s}$ per orthogonal axis ($X, Y, Z$); structural damping ratio $\zeta = 2.0\%$.

---

## 3. Envelope, Design Bounds & Reference Geometries

Source: `configs/optimization_bounds.yaml`, `truth.json` (`reference_cell_x0`, `x_star`).

- **CubeSat 1U CDS envelope:** $100.0 \times 100.0 \times 113.5\text{ mm}$; four monolithic rails $8.5 \times 8.5\text{ mm}$.
- **DfAM constraints:** $t \in [0.50, 1.80]\text{ mm}$ ($t \ge 0.50\text{ mm}$), overhang $\ge 45^\circ$, depowdering clearance $\ge 1.5\text{ mm}$, $\rho_{\text{rel}} \in [0.10, 0.38]$.

| Parameter | Reference $\mathbf{x}_0$ | Selected $\mathbf{x}^*$ | Non-crossing control ($h=25$) |
| :--- | :---: | :---: | :---: |
| $\theta$ (deg) | $65.75$ | $48.556$ | $65.75$ |
| $t$ (mm) | $0.613$ | $0.616$ | $0.613$ |
| $l$ (mm) | $10.42$ | $9.247$ | $10.42$ |
| $h$ (mm) | $14.85$ | $13.834$ | $25.00$ |
| $h/l$ vs. $2\sin\theta$ | $1.425 < 1.824$ (crossed) | $1.4961 < 1.4992$ (crossed) | Open (non-crossing) |
| $\rho_{\text{rel}}$ (voxel / analytical) | $0.357 / 0.478$ (mesh 96) | $0.2215 / 0.2357$ | $0.1971 / 0.2118$ |
| $\nu_{zx}^H$ ($\epsilon=10^{-3}$ / $10^{-5}$) | $+2.041 / +2.282$ | $+1.062$ ($\epsilon=10^{-5}$) | $-1.480$ ($\epsilon=10^{-3}$) |

---

## 4. Primary FEA, Verification & Structural Results at $\mathbf{x}^*$

| Metric | Value | Boundary Condition / Scope |
| :--- | :---: | :--- |
| Structural mass $m$ | $0.1672\text{ kg}$ | TetP2 `16×32` ($17{,}088$ tets) |
| $f_1$ (`scikit-fem` / `Code_Aster`) | $859.326$ / $859.327\text{ Hz}$ | `guided_rails` (max rel. diff. $7.17\times 10^{-6}$, 12 modes) |
| $f_1$ (`elastic_guides`, $k=10^3\text{ N/mm}$) | $147.27\text{ Hz}$ | **Inconclusive** ($3\sigma$ lateral disp. $1.04\text{ mm} > 0.20\text{ mm}$ gap) |
| $f_1$ (`clamped_feet`) | $644.10\text{ Hz}$ | Fails yield & fatigue at $2.00\text{ kg}$ total mass |
| Payload $G_{\text{rms}}$ / Transmissibility $T_z$ | $15.402\text{ G}_{\text{rms}}$ / $1.092$ ($1.090$ int.) | `guided_rails`, $1.0\text{ kg}$ payload (amplification, no attenuation) |
| Bloch–Floquet ($\mathbf{x}_0$, mesh $128$) | $1$st optical: $39.94\text{ kHz}$ | $0$ complete bandgaps; $a/\lambda \le 0.0042$ |
| Macro $\sigma_{3\sigma}$ (`guided_rails`, $1.0\text{ kg}$) | $1.723\text{ MPa}$ (rail) | Wall bound $K_t/\rho_{\text{rel}} = 23.52\text{ MPa}$; RVE max $14.00\text{ MPa}$ |
| Macro $\sigma_{3\sigma}$ (`clamped_feet`, $2.00\text{ kg}$) | $57.70\text{ MPa}$ (rail) | Wall bound $272.92\text{ MPa}$; RVE max $200.46\text{ MPa}$ |
| $MS_{\text{wall,yield}}$ ($FS_y = 1.25$) | $+3.89$ (guided) / $-0.58$ (clamped) | Stress-relieved sensitivity: $+3.25$ / $-0.63$ |
| $MS_e$ (*as-built* $\sigma_e = 45.7\text{ MPa}$, $FS=1.0$) | $+0.94$ (guided) / $-0.83$ (clamped) | Primary fatigue criterion |
| Auxiliary damage $D$ (macro rail) | $1.82\times 10^{-15}$ (Dirlik) | TB $1.63\times 10^{-15}$, Steinberg $2.39\times 10^{-15}$ (extrapolation below $\sigma_e$) |
| Helicoil M3 pullout (`15g`) | $6852\text{ N}$ vs. $147\text{ N}$ | $MS_{\text{pullout}} = +32.3$ ($FS_u = 1.40$) |
| Wall Euler buckling ($K=1$) | $110.9\text{ MPa}$ (vert.) / $250.2\text{ MPa}$ (incl.) | Free lengths $13.83$ / $9.21\text{ mm}$ |

---

## 5. Surrogate, Optimization & Compute Wall Time

- **Production surrogate ($N = 230$, $10$ seeds):** per-seed mean $R^2_{f_1} = 0.904 \pm 0.065$ (NRMSE $7.59\%$), $R^2_\sigma = 0.922 \pm 0.101$, $R^2_{G_{\text{rms}}} = 0.899 \pm 0.047$; pooled ($350$ pairs) $R^2_{f_1} = 0.898$, $R^2_\sigma = 0.919$, $R^2_{G_{\text{rms}}} = 0.897$.
- **Bias at $\mathbf{x}^*$:** $771.32$ vs. $859.33\text{ Hz}$ ($-10.24\%$); ablation ($K=5$ ensembles) shows monotonicity prior accounts for $-10.03\text{ pp}$ ($p=4.0\times 10^{-4}$); without priors bias drops to $-1.28\%$.
- **BO vs. surrogate (`qLogNEHVI` on FEA, $10$ seeds):** $\text{HV}_{\text{norm}} = 0.535 \pm 0.004$ vs. $0.526 \pm 0.014$ (paired diff $+0.0091$, $7/10$ better, Wilcoxon $p = 0.064$).
- **Serial FEA wall time:** $140.8 \pm 57.6\text{ s}$ per chassis design ($N=10$, i5-13420H, 33.3 GB RAM).
- **Non-performed verification:** No physical printing, mechanical coupon testing, shaker testing, X-ray porosity tomography, random-vibration `Code_Aster` run, or shock SRS simulation was performed.
