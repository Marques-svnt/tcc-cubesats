# 1U CubeSat Cellular Chassis (`tcc-cubesats`): Finite-Element Structural Analysis, Metamaterial Crossing Diagnostics, and Physics-Guided Surrogate Optimization

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Standard: NASA GEVS](https://img.shields.io/badge/Standard-NASA%20GSFC--STD--7000B-red.svg)](https://standards.nasa.gov/)
[![Single Source of Truth: FUV v3.0](https://img.shields.io/badge/Data-FUV%20v3.0%20(truth.json)-informational.svg)](truth.json)
[![Test Suite: 227 Collected](https://img.shields.io/badge/pytest-227%20collected-blue.svg)](tests/)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Physics: scikit-fem | Code_Aster](https://img.shields.io/badge/FEA-scikit--fem%20%7C%20Code__Aster-orange.svg)](https://code-aster.org)

An open-source computational framework for the parametric geometry modeling, periodic FEM homogenization, Bloch–Floquet dispersion analysis, full 3D chassis modal and random-vibration spectral analysis, physics-guided surrogate modeling, and multi-objective optimization of an architected **1U CubeSat chassis** in **AlSi10Mg** (Laser Powder Bed Fusion, L-PBF) under the **NASA GSFC-STD-7000B (GEVS)** random vibration environment ($14.1\text{ G}_{\text{rms}}$, $20$–$2000\text{ Hz}$).

> [!IMPORTANT]
> **Key Physical Findings (FUV v3.0 — [`truth.json`](truth.json)):**
> 1. **Not auxetic in the 1U flight envelope:** Under the non-crossing geometric criterion $h/l > 2\sin\theta + t/l$, both the reference cell $\mathbf{x}_0$ ($h/l = 1.425 < 1.824$, $\nu_{zx}^H = +2.041$ on RVE mesh $96$, $+2.282$ at $\epsilon = 10^{-5}$) and the selected design $\mathbf{x}^*$ ($h/l = 1.4961 < 1.4992$, $\nu_{zx}^H = +1.062$) have **crossed struts**, behaving structurally as **3D X-braced frames**, not auxetic cores. A non-crossing configuration ($h = 25\text{ mm}$) *is* auxetic ($\nu_{zx}^H = -1.480$ at $\epsilon = 10^{-3}$; $-1.588$ at $\epsilon = 10^{-5}$), but lacks axial/modal stiffness.
> 2. **No passive vibration attenuation:** Hypothesis $H_2$ ($T < 0.5$) is **formally refuted**. At $\mathbf{x}^*$, payload transmissibility is **$T = 1.092$** ($G_{\text{rms,pay}} = 15.40\text{ G}_{\text{rms}}$ vs. $14.1\text{ G}_{\text{rms}}$ nominal input; $1.090$ relative to the integrated PSD $14.136\text{ G}_{\text{rms}}$). Bloch–Floquet dispersion of $\mathbf{x}_0$ (mesh $128$) shows the first optical branch at **$39.94\text{ kHz}$** with **0 complete bandgaps** and $a/\lambda \le 0.0042 \ll 1$ across $20$–$2000\text{ Hz}$.
> 3. **Conditional margins only:** Structural margins are positive **only under rigid lateral rail guidance** (`guided_rails`, $MS_{\text{wall,yield}} = +3.89$, $MS_e = +0.94$ against Marin *as-built* limit $\sigma_e = 45.7\text{ MPa}$). Under `clamped_feet` ($2.00\text{ kg}$ total mass), the wall violates yield ($MS_{\text{wall,yield}} = -0.58$) and fatigue ($MS_e = -0.83$). Elastic guides ($k = 10^3\text{ N/mm}$) yield a lateral $3\sigma$ excursion ($1.04\text{ mm}$) exceeding the nominal P-POD clearance ($0.20\text{ mm}$), making linear bilateral springs inconclusive.
> 4. **Numerical verification, not flight qualification:** All results are computational. No physical hardware manufacturing, mechanical testing, shaker vibration testing, or formal TRL qualification has been performed.

---

## Executive Performance Summary (FUV v3.0 — `truth.json`)

Reference material: **AlSi10Mg** (EOS M 290, $30\ \mu\text{m}$, **as-manufactured, vertical build**, no heat treatment): $E = 68.0\text{ GPa}$, $\nu = 0.33$, $\rho = 2680\text{ kg/m}^3$, $\sigma_y = 230\text{ MPa}$, $\sigma_u = 460\text{ MPa}$ ([`configs/material_alsi10mg.yaml`](configs/material_alsi10mg.yaml)).

### Selected Design $\mathbf{x}^*$ vs. Structural Baselines (`guided_rails`, $1.0\text{ kg}$ payload, Z-axis PSD)

| Design / Baseline | Structural Mass $m$ (kg) | $f_1$ (Hz) | Specific Stiffness $f_1 / m$ (Hz/kg) | $f_1 / f_1(\mathbf{x}^*)$ | Transmissibility $T_z$ (vs. $14.136\text{ G}_{\text{rms}}$) | Macro $\sigma_{3\sigma,\text{max}}$ (MPa) | Structural Role / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **$\mathbf{x}^*$ (crossed re-entrant / X-bracing)** | **$0.1672$** | **$859.33$** | **$5139.9$** | **$1.00\times$** | **$1.090$** ($1.092$ nominal) | **$1.723$** (rail) | $\theta=48.56^\circ$, $t=0.616\text{ mm}$, $l=9.25\text{ mm}$, $h=13.83\text{ mm}$, $\rho_{\text{rel}}=0.2215$ |
| Equivalent-mass solid panel | $0.1672$ | $385.32$ | $2304.7$ | $0.45\times$ | $1.082$ | $9.333$ | Outperformed by $\mathbf{x}^*$ ($2.23\times$ higher $f_1$) |
| Machined Al 6061-T6 frame | $0.1684$ | $386.42$ | $2294.2$ | $0.45\times$ | $1.080$ | $9.416$ | Equivalent mass baseline in Al 6061-T6 |
| Solid panel ($1.6\text{ mm}$ walls) | $0.2863$ | $1542.86$ | $5388.5$ | $1.80\times$ | $1.062$ | $2.853$ | Heavier ($+71\%$) solid reference |
| Purpose-designed X-brace ($45^\circ$, equal mass) | $0.1672$ | $991.12$ | $5928.2$ | $1.15\times$ | $1.093$ | $1.778$ | Outperforms $\mathbf{x}^*$ by $+15.3\%$ in $f_1$ at equal mass |
| Open skeleton (no panels) | $0.1333$ | $2140.30$ | $16058.0$ | $2.49\times$ | $1.100$ | $1.797$ | Lightest/stiffest under rigid guides; no enclosure |

*Equivalent solid panel thickness matching $f_1(\mathbf{x}^*)$:* $t_{\text{eq}} = 0.830\text{ mm}$ ($m = 0.2126\text{ kg}$, $1.27\times m(\mathbf{x}^*)$) under `guided_rails`; $t_{\text{eq}} = 0.625\text{ mm}$ ($m = 0.1931\text{ kg}$, $1.16\times m(\mathbf{x}^*)$) under `clamped_feet`.

### Verification, Fatigue, and Surrogate Diagnostics at $\mathbf{x}^*$

| Metric | Value (FUV v3.0) | Source Key in `truth.json` | Remarks |
| :--- | :---: | :--- | :--- |
| **Cross-solver modal check (`scikit-fem` vs. `Code_Aster`)** | $859.326$ vs. $859.327\text{ Hz}$ | `x_star.code_aster_max_rel_diff_first12` | Max rel. diff. $7.17 \times 10^{-6}$ over first 12 modes (modal verification only; random PSD runs in `scikit-fem`) |
| **Chassis mesh convergence (`16×32` vs. `24×48`)** | $859.33$ vs. $853.15\text{ Hz}$ | `F1_chassis_C01_C08_C12.c12` | `16×32` TetP2 ($17{,}088$ tets); resolved vs. homogenized panel diff. $-6.20\%$ in $f_1$ (`F1_resolved_panel`) |
| **Local wall stress bound ($K_t/\rho_{\text{rel}} \cdot \sigma_{3\sigma}$, `guided_rails`)** | $23.52\text{ MPa}$ ($1.0\text{ kg}$) | `F1_C11_local_stress.governing` | RVE max $14.00\text{ MPa}$; $MS_{\text{wall,yield}} = +3.89$ ($FS_y = 1.25$) |
| **Local wall stress bound (`clamped_feet`, $2.00\text{ kg}$)** | $272.92\text{ MPa}$ | `F1_C11_local_stress.governing` | RVE max $200.46\text{ MPa}$; $MS_{\text{wall,yield}} = -0.58$; violates fatigue & Murakami |
| **Primary fatigue criterion ($MS_e$, *as-built* Marin $k_a = 0.610$)** | $+0.94$ (guided) / $-0.83$ (clamped) | `F1_fatigue_limit_sensitivity` | Against $\sigma_e = 45.7\text{ MPa}$ (machined $75.0\text{ MPa}$ $\times 0.610$, $FS = 1.0$) |
| **Spectral fatigue damage (macro rail, reference only)** | $D_{\text{Dirlik}} = 1.82 \times 10^{-15}$ | `stress_and_fatigue_x_star` | $D_{\text{TB}} = 1.63 \times 10^{-15}$, $D_{\text{Steinberg}} = 2.39 \times 10^{-15}$ (extrapolation artifact below $\sigma_e$; not primary gate) |
| **Helicoil M3 pullout (`15g` quasi-static)** | $6852\text{ N}$ vs. $147\text{ N}$ | `F1_C21_memorial.helicoil_m3` | $MS_{\text{pullout}} = +32.3$ ($FS_u = 1.40$); Euler wall buckling $110.9\text{ MPa}$ (vertical, $K=1$) |
| **Production ResNet surrogate ($N = 230$, $10$ seeds)** | $R^2_{f_1} = 0.904 \pm 0.065$ | `surrogate.test_mean` | Pooled $R^2_{f_1} = 0.898$; NRMSE $7.59\%$ (below $R^2 \ge 0.95$ target). Bias at $\mathbf{x}^*$: $-10.24\%$ |
| **Surrogate bias ablation ($K=5$ independent ensembles)** | $-10.03\text{ pp}$ ($p=4.0\times 10^{-4}$) | `F3_C16_replicates` | Monotonicity prior on invalid post-crossing analytical density causes the bias; without priors, bias drops to $-1.28\%$ |
| **Optimization BO vs. surrogate (`qLogNEHVI` on FEA)** | $0.535$ vs. $0.526$ $\text{HV}_{\text{norm}}$ | `F3_C18_fea_bo` | $10$ seeds, paired diff $+0.0091$ ($7/10$ better, Wilcoxon $p=0.064$) |
| **Serial FEA wall time (1 chassis + RVE $48$)** | $140.8 \pm 57.6\text{ s}$ | `fea_wall_time_C20` | 13th Gen Intel Core i5-13420H, 33.3 GB RAM, 1 process |

---

## Companion Manuscripts (In Preparation)

All peer-reviewed manuscripts derived from this codebase are **in preparation** (not yet submitted). Their LaTeX sources, exported macros, and local build artifacts are maintained outside the core solver package:

1. **Aerospace Science and Technology (AST — Elsevier)** *(in preparation)*  
   Structural, homogenization, Bloch–Floquet, boundary-condition, fatigue, and manufacturing-memorial analysis of the 1U CubeSat cellular chassis under NASA GSFC-STD-7000B.
2. **Engineering Applications of Artificial Intelligence (EAAI — Elsevier)** *(in preparation)*  
   Physics-guided surrogate modeling failure analysis (monotonicity prior bias across a geometric crossing transition), multi-objective optimization benchmark (`NSGA-II`, `NSGA-III`, `MOEA/D`, `qLogNEHVI`), and FEA-in-the-loop Bayesian optimization.

*Thesis monograph:* An undergraduate thesis (TCC) and a SpringerBriefs monograph draft accompany the research archive. Note that **no external funding or institutional financial support** was received for this research.

---

## Repository Architecture

```text
tcc-cubesats/
├── truth.json                    # Single Source of Truth (FUV v3.0) for all manuscripts and checks
├── Makefile                      # Canonical targets: exports, check, eaai-submission
├── configs/
│   ├── material_alsi10mg.yaml    # EOS AlSi10Mg as-manufactured vertical parameters
│   ├── gevs_specs.yaml           # NASA GEVS 14.1 G_rms PSD profile (0.026 / 0.16 / 0.026 g²/Hz)
│   └── optimization_bounds.yaml  # Design bounds (t >= 0.50 mm, overhang >= 45 deg, clearance >= 1.5 mm)
├── src/
│   ├── core/                     # Parametric geometry, crossing criterion, physical schemas
│   ├── analysis/
│   │   ├── scikit_fem_chassis_solver.py   # Primary 3D TetP2 modal & PSD random vibration solver
│   │   ├── bloch_floquet.py               # Periodic RVE homogenization & Bloch-FEM dispersion
│   │   ├── code_aster_runner.py           # Cross-verification modal runner (Code_Aster)
│   │   ├── spectral_fatigue_flife.py      # Dirlik, Tovo-Benasciutti, narrowband, Steinberg & Murakami
│   │   └── (legacy/proxy stubs)           # open_fea_kernel, calculix_runner, ansys_batch_runner (unused in FUV v3.0)
│   ├── neural/                   # Physics-guided ResNet surrogate & ensemble ablation
│   ├── optimization/             # Multi-objective evolutionary optimizers & BO wrappers
│   └── cad/                      # STEP/STL chassis export (x_star_chassis.step)
├── scripts/                      # FUV v3.0 reproduction, studies (F1/F3), and macro exporters
├── data/processed/               # Converged solver outputs feeding truth.json (x_star_fuv_v30.json, etc.)
├── docs/
│   ├── CANONICAL_PARAMETERS.md   # Human-readable mirror of truth.json (FUV v3.0)
│   ├── FIGURE_PROVENANCE.md      # Provenance matrix for all figures
│   ├── adr/                      # Architectural Decision Records (0001–0007 historical; 0008 current)
│   └── archive/                  # Archived pre-FUV v3.0 baseline logs
├── reports/                      # Defense presentation, UQ report (FUV v3.0), and pre-defense audit
└── tests/                        # Unit, property-based (hypothesis), and document-sync tests (227 collected)
```

> **Note on Legacy / Optional Modules:** `mcp_servers/`, `src/analysis/calculix_runner.py`, `src/analysis/ansys_batch_runner.py`, and `src/analysis/open_fea_kernel.py` are retained solely for backward compatibility and software integration experiments. **They are NOT used in any FUV v3.0 result**, and neither SolidWorks nor Ansys nor CalculiX nor OpenRadioss is required to reproduce `truth.json`.

---

## Reproducibility (FUV v3.0)

### 1. Environment Setup

```bash
git clone https://github.com/Marques-svnt/tcc-cubesats.git
cd tcc-cubesats
uv sync --extra test
```

### 2. Regenerate Macro Exports & Verify Document Sync (`truth.json` Gate)

```bash
# Regenerates LaTeX macro files from truth.json and runs sync verification tests
make check
```

To rebuild individual targets:

```bash
make exports           # Run export_fuv_macros, export_artigo_I_artifacts, export_eaai_artifacts, export_springer_brief_artifacts
make eaai-submission   # Build EAAI title page, anonymous manuscript, and highlights
```

### 3. Run Unit & Sync Tests

```bash
# Fast document-sync and FUV v3.0 consistency tests
.venv/bin/pytest tests/test_truth_json.py tests/test_fuv_macros.py \
    tests/test_artigo_I_artifacts.py tests/test_eaai_artifacts.py \
    tests/test_springer_brief_artifacts.py -q

# Full test suite (note: see tests/test_optimization.py runtime note if running without slow marker filtering)
.venv/bin/pytest -q
```

### 4. Rebuilding `truth.json` (Full Study Artifacts Required)

```bash
.venv/bin/python -m scripts.build_truth_json
```

*Requires the completed `F1`/`F3` study artifacts in `data/processed/` and `reports/surrogate_real_fea_metrics.json`. Individual solver wall time averages $140.8 \pm 57.6\text{ s}$ per chassis design in serial execution (`fea_wall_time_C20`).*

---

## Citation

See [`CITATION.cff`](CITATION.cff) for software citation metadata. A Zenodo DOI will be added upon archival release of tag `v3.0`.

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE).
