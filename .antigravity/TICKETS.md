# Ticket Queue — TCC (`cubesat-tcc-opt`)

> **Instructions for Claude PRO:**
> Execute tickets sequentially. Follow strict TDD, enforce `pandera`/`pydantic` v2 contracts, run `.venv/bin/pytest -q`, and compile all LaTeX targets (`pdflatex` + `bibtex` + `makeindex`). Zero mocks or hardcoded proxy values.

---

## [x] `TCC-T01`: Eliminate Remaining Code Shortcuts (`scikit-fem` RVE BVP, 30-Run `pymoo`/`botorch` Wilcoxon Benchmark, & Unscaled `PhysicsGuidedLoss`)
- **Status:** Code completed; 30-run benchmark CSV `data/processed/moo_benchmark_30runs.csv` running in background (expected completion ~03:30–04:00).
- **Files:**
  - `src/analysis/bloch_floquet.py`
  - `src/optimization/nsga2_optimizer.py`
  - `src/neural/surrogate_model.py`
  - `tests/test_properties.py`
  - `scripts/run_tcc_t01_artifacts.py`
- **Execution report (Claude, 2026-10-17) & Scope Definition:**
  - *Homogenization* (`bloch_floquet.py`): 3D voxel RVE of the panel, $E_{\text{void}} = 10^{-3}E_s$, 6 periodic cell problems (CG), $\mathbb{C}^H$ = volume-averaged FEM stress. Verified: solid RVE recovers isotropic AlSi10Mg to $4\times10^{-14}$; $E_y$ = Voigt exactly.
  - **Canonical design is NOT auxetic:** $h/l = 1.425 < 2\sin\theta = 1.82$ → inclined walls cross in 3D (X-bracing). Mesh-converged (48/96 el.): $\nu_{zx}^H = +1.99/+2.04$, $E_x = 0.99$, $E_z = 14.1$ GPa, $\rho_{\text{voxel}} = 0.357$. Non-intersecting cells ($h > 2l\sin\theta + t$, e.g. $h = 25$ mm) recover true 3D auxeticity ($\nu_{zx}^H = -1.51$).
  - *Re-entrant vs gyroid at $\rho = 0.3036$*: re-entrant $E_z = 11.47$, $E_x = 0.78$ GPa, $\nu_{zx} = +2.03$; sheet gyroid cubic $E = 8.67$ GPa, $\nu = 0.31$. See `data/processed/homogenization_reentrant_vs_gyroid.json`.
  - **Bloch-Floquet bandgaps sit at 46–520 kHz:** There is NO phononic bandgap in 200–1200 Hz. Furthermore, NASA GEVS pyroshock SRS spans 100 Hz to 10 kHz; therefore, the ultrasonic bands (46–520 kHz) do NOT attenuate GEVS pyroshock. All claims of "launch vibration bandgaps" or "pyroshock attenuation by phononic bandgap" are eliminated.
  - *Surrogate*: `PhysicsGuidedLoss(rho_mean, rho_std)` unscales $\rho$ (clamp 0.05–0.95); 70/15/15 split (175/37/38), checkpoint on Val (deep copy).
  - *Benchmark Scope:* The 30-run benchmark ($HV, IGD^+$, Wilcoxon) evaluates **algorithmic optimization convergence** across metaheuristics/GP, serving as computer science / optimization evidence for Artigo 3 (EAAI), but does NOT serve as structural FEA evidence.

---

## [x] `TCC-T02`: Blindagem do TCC de Graduação UESC (`03-TCC-Graduacao-UESC/` & `monografia/`)
- **Status:** Ready for execution immediately (independent of FEA re-run).
- **Files:**
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/agradecimentos.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/dedicatoria.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/epigrafe.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/FolhaAprovacao.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/resumoPt.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/resumoEn.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/listaSiglas.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/02-elementos-textuais/cap3-referencialTeorico.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/02-elementos-textuais/cap4-metodologia.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/02-elementos-textuais/cap5-resultados.tex`
  - `Entregas-finais/03-TCC-Graduacao-UESC/03-elementos-pos-textuais/referencias.tex`
  - `monografia/` (synchronize all `.tex`, `.pdf`, and `figuras/`)
- **Requirements:**
  1. **Template Cleanup:**
     - Clean `Texto de agradecimentos opcional...` in `agradecimentos.tex`, `Texto opcional.` in `dedicatoria.tex`, and `Epígrafe opcional...` in `epigrafe.tex`.
     - Update `FolhaAprovacao.tex` with clean examiner lines for UESC Mechanical Engineering faculty.
  2. **Software/AI Terminology Cleansing:**
     - Remove `"LangGraph"` from `resumoPt.tex:11` and `resumoEn.tex:12` (substitute with *"pipeline computacional em Python"*). Shorten `resumoPt.tex` from ~600 words to **350–450 words** (strictly $\le 500$ words per ABNT NBR 6028).
     - Remove `MCP` and `WSL` from `listaSiglas.tex:28, 37`.
     - Remove `(modo execution_mode: calibrated_proxy)` from `cap4-metodologia.tex:145`.
     - Regenerate/update `figuras/multi_agent_workflow.pdf` (`cap4-metodologia.tex:15`) as a clean Mechanical Engineering CAE workflow diagram in Portuguese (*"1. Parametrização Geométrica e DfAM $\to$ 2. Homogeneização Assintótica 3D $\to$ 3. Modelo Substituto PG-ResNet $\to$ 4. Otimização Multiobjetivo"*), with zero agent/LangGraph jargon.
  3. **Physical & Scientific Narrative Alignment:**
     - **Bandgap Narrative Elimination:** Remove any claim that launch vibrations (20–2000 Hz) or GEVS pyroshocks (100 Hz – 10 kHz) are attenuated by a phononic bandgap. State clearly that the millimeter-scale unit cell Bragg bandgaps sit in the ultrasonic regime ($46\text{--}520\text{ kHz}$).
     - **Auxetic vs. X-Bracing Kinematics:** Explain that while 2D re-entrant cell models yield $\nu_{\text{2D}} < 0$, in the 3D space-constrained 1U CubeSat panel ($h = 14.85\text{ mm}, l = 10.42\text{ mm}$), the vertical height satisfies $h/l < 2\sin\theta$, causing the inclined struts to cross over and act as an X-braced stiffened truss with $\nu_{zx}^H \approx +1.99$ and high axial rigidity ($E_z = 14.1\text{ GPa}$). Contrast this with non-intersecting cells ($h \ge 20\text{ mm}$) which maintain true 3D auxeticity ($\nu_{zx}^H = -1.51$).
     - **Numerical Framing:** Reconcile depowdering gap $d_{\text{gap}} = 7.33\text{ mm}$ across `cap4:111`, `cap5:229`, and `apendices:87`. Disclose transparently that the preliminary optimization was formulated over an analytical response surface, and establish the roadmap toward full 3D FEM validation.
  4. **Mechanical Engineering Defenses (`cap3` & `cap4`):**
     - PC/104 avionics stack fastening with stainless steel AISI 304 **Helicoil M3** inserts in AlSi10Mg bosses to eliminate thread stripping under launch random vibration.
     - Quasi-static $15\text{ g}$ launch acceleration + P-POD deployer spring preload ($F_{\text{mola}} \approx 40\text{ N}$) compressive stress on the 4 corner rails, plus local Euler buckling check ($P_{\text{cr}} = \pi^2 E_s I / (Kl)^2$) of the inclined struts demonstrating positive safety margin.
     - CNC precision milling of the outer rails executed while the chassis is still welded to the L-PBF steel build plate (using the build plate as rigid kinematic fixture) prior to wire-EDM separation.
  5. **References & Compilation:**
     - Remove the 20 uncited `\bibitem` entries from `03-elementos-pos-textuais/referencias.tex`.
     - Translate English axis labels in Figures 5, 6, 7 to Portuguese.
     - Compile `Main.pdf` with `pdflatex` + `bibtex`, ensuring 0 errors and syncing all files and `Main.pdf` into `/home/marques/Área de trabalho/2026.2/TCC/monografia/`.
- **Acceptance Criteria:**
  - `Main.pdf` compiles with 0 errors, clean ABNT formatting, complete removal of fake bandgap claims, and full sync with `monografia/`.

- **Execution report (Claude, 2026-10-18):** `Main.pdf` 62 pp., 0 errors, 0 undefined refs; synced to `monografia/` (+ `TCC_CubeSat_Auxetico_ABNT.pdf`; previous `monografia/` saved as `monografia/.backup_pre_sync_2026-10-18.tgz` because it held a longer, divergent text). Done: optional pre-textual elements commented out (no author text to put there), blank examiner lines, resumo rewritten (402 words, no LangGraph), WSL/MCP removed, CAE workflow figure regenerated (`figuras/fluxograma_cae`), X-bracing + Bloch narrative (from `data/processed/*.json`), Helicoil / 15 g + P-POD / Euler buckling / CNC memorial (numbers from new `src/analysis/quasi_static_checks.py`, tested), d_gap = 7.33 mm everywhere, Steinberg table to code values, 23 uncited references removed. Also removed fabricated claims: the Code_Aster GCI mesh triad (its "fine mesh" row equals the proxy targets 579.62 Hz / 166.91 MPa), "100% revalidated in Code_Aster", CalculiX cross-check, impedance/anti-resonance attenuation mechanisms; H2 is stated as not confirmed. **Deferred to TCC-T05:** translation of results figures (parity, telemetry, response surface) — they are labelled "True High-Fidelity FEA (Ansys)" but plot proxy data and must be regenerated from the real dataset.

---

## [x] `TCC-T03`: Blindagem do Livro *SpringerBriefs* (`04-Monografia-SpringerBriefs/`)
- **Status:** Ready for execution immediately (independent of FEA re-run).
- **Files:**
  - `Entregas-finais/04-Monografia-SpringerBriefs/main.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/01_launch_environment.tex` (or `01_introduction_cds.tex`)
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/02_mathematical_foundations.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/03_auxetic_dfam.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/04_fea_spectral.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/05_pinn_surrogate.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/chapters/06_flight_qualification.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/appendices/app_b_code_listings.tex`
  - `Entregas-finais/04-Monografia-SpringerBriefs/references.bib`
- **Requirements:**
  1. **Enforce Strict SpringerBriefs Page Limit ($105 \le \text{pages} \le 122$, strictly $\le 125\text{ pp.}$):**
     - Remove the **9 duplicate figure inclusions** (keep each figure in its primary chapter and replace the second inclusion with `\ref{fig:...}` analytical cross-references):
       - Remove `fig:ch4_CAD`, `fig:ch4_Manufacturing`, and `fig:ch4_Workflow` from `04_fea_spectral.tex` (lines 40, 138, 500).
       - Remove `fig:ch6_UnitCell`, `fig:ch6_FEM`, `fig:ch6_Grms`, `fig:ch6_SN`, and `fig:ch6_Pareto` from `06_flight_qualification.tex` (lines 57, 151, 227, 345, 542), cross-referencing Chapters 2, 4, and 5.
     - Remove the **3 duplicate tables** (`tab:ch4_Modal` vs `tab:ch6_Modal`, `tab:ch5_TOPSIS` vs `tab:ch6_TOPSIS`).
  2. **Harmonize Physical Narrative & Mathematical Arithmetic:**
     - **Bandgap & Dynamics Framing:** Reconcile Chapters 2, 4, and 6: the millimeter-scale unit cell Bragg bandgaps occur at **46–520 kHz**; launch vibration (20–2000 Hz) and GEVS pyroshock (100 Hz – 10 kHz) fall outside this band. Remove all claims that the chassis attenuates launch vibration or pyroshock via phononic bandgaps.
     - **Steinberg Fatigue Arithmetic (`01:424` & `06:431`):** Fix the partial sum discrepancy where $0.00037 + 0.01625 + 0.04176$ was written as $= 0.0458$. State the exact sum:
       $$D = D_{1\sigma} + D_{2\sigma} + D_{3\sigma} = 0.00037 + 0.01625 + 0.04176 = \mathbf{0.0584} \le 0.25$$
       (yielding $MS_{\text{fatigue}} = \frac{0.25}{0.0584} - 1.0 = \mathbf{+3.28}$, Reserve Life Factor $= 4.28\times$, Theoretical Life Margin $= 17.1\times$).
     - **Chapter 3 Fixes (`03_auxetic_dfam.tex`):** Depowdering gap $d_{\text{gap}} = 7.33\text{ mm}$ (line 214); replace FDM PLA figure `orientacoes_impressao_pla.pdf` (line 348) with an L-PBF AlSi10Mg build-orientation/laser-scan vector diagram; add missing `\Description{...}` at line 73; add closing `\begin{svgraybox}...\end{svgraybox}` summary box at line 530.
  3. **Appendix B Listing (`appendices/app_b_code_listings.tex`):**
     - Update printed code listing of `PhysicsGuidedLoss` to reflect the unscaled relative density `rho_phys` matching `src/neural/surrogate_model.py`.
  4. **Back-of-the-Book Index & Bibliography:**
     - Add 75+ `\index{...}` entries across Chapters 1–6 and run `makeindex main.idx`.
     - Deduplicate `references.bib` and add missing DOIs.
     - Compile `main.pdf` via `pdflatex` + `bibtex` + `makeindex` and verify that final page count satisfies **$105 \le \text{pages} \le 122$** ($\le 125\text{ pp.}$); verify that `main.ind` is fully populated.
- **Acceptance Criteria:**
  - `main.pdf` compiles with $\le 125$ pages, populated `main.ind` index, 0 duplicate figures, and 0 undefined references.

- **Execution report (Claude, 2026-10-18):** `main.pdf` 121 pp., 0 errors, 0 undefined refs, `main.ind` with 130 `\index` entries (48 terms). Removed 9 duplicate figures + 3 duplicate tables (refs remapped), §2.3/§2.6 rewritten (X-bracing table, real Bloch-FEM figure `figures/bloch_dispersion_canonical.pdf`), fabricated GCI table / Code_Aster–CalculiX cross-check / submodeling / FEA re-validation of #28 / qualification certificate / speedup-vs-Code_Aster removed, status boxes added to Ch. 4 and 6, Appendix A (never-run decks) dropped from the build, Appendix B listing replaced by the real `PhysicsGuidedLoss` source, d_gap = 7.33 mm, PLA figure replaced by L-PBF scan diagram, 3 duplicate bib entries merged, preface note on companion papers. **Steinberg:** the code gives N = 1.625e8 / 1.458e6 / 9.253e4 and D_i = 0.00029 / 0.01293 / 0.03255, total **D = 0.0458** for (579.62 Hz, 166.91 MPa); the 0.0584 in this ticket sums the wrong partials that were printed in Ch. 6 — all three chapters now use the code values. **Not done:** DOIs not added (no offline source; avoid fabricating), K_t = 1.26 explanation (132.47 MPa is a proxy constant; the Peterson formula printed in Ch. 3 gives 2.57, not 1.26). **New finding:** Candidate #28 (l = 10.42 mm) lies outside the DoE (l <= 9.98) and the NSGA-II bounds (l <= 8.5, h <= 14), so the current code cannot produce it; at #28 the reduced model gives f1 = 618.7 Hz clamped / 278.6 Hz P-POD, sigma = 132.0 MPa, m = 0.193 kg, not 579.62 Hz / 166.91 MPa / 0.116 kg.

---

## [x] `TCC-T04`: Elevação dos 3 Artigos Elsevier para Qualis A1 / Q1 (`02-Artigos-Cientificos/01..03`)
- **Status:** Structural decoupling and theoretical revision ready immediately.
- **Files:**
  - `Entregas-finais/02-Artigos-Cientificos/01-Materials-and-Design-Elsevier/main.tex`
  - `Entregas-finais/02-Artigos-Cientificos/02-Aerospace-Science-and-Technology-Elsevier/main.tex`
  - `Entregas-finais/02-Artigos-Cientificos/03-Engineering-Applications-of-AI-Elsevier/main.tex`
- **Requirements:**
  1. **Eliminate Salami Slicing & Differentiate Contributions:**
     - Ensure each paper has a distinct focus and cross-cites the companion papers.
  2. **Paper 1 (*Materials & Design* — Mechanics, Homogenization & L-PBF DfAM):**
     - Embed the genuine 3D homogenized stiffness tensor $\mathbb{C}^H$ (`scikit-fem`) from `data/processed/homogenization_reentrant_vs_gyroid.json`.
     - Present the scientific breakthrough: the **geometric transition between unconstrained 2D auxeticity ($\nu < 0$) and 3D X-bracing ($\nu_{zx}^H \approx +2.0$)** governed by unit cell aspect ratio $h/l$ under 1U satellite envelope constraints.
     - Include the **Re-entrant vs. TPMS Sheet Gyroid** comparative benchmark at matched relative density ($\rho = 0.3036$: Re-entrant $E_z = 11.47\text{ GPa}, \nu_{zx} = +2.03$ vs. Gyroid $E = 8.67\text{ GPa}, \nu = 0.31$).
     - Document DfAM clearance ($d_{\text{gap}} = 7.33\text{ mm}$) and Murakami defect-tolerant fatigue criteria.
  3. **Paper 2 (*Aerospace Science and Technology* — Random Vibration Dynamics & Spectral Fatigue):**
     - Formulate modal dynamic response under NASA GEVS $14.1\text{ G}_{\text{rms}}$ and Smallwood Shock Response Spectrum (SRS) via `pyyeti`.
     - Embed the **Spectral Fatigue Benchmark Table (`FLife` + `pylife`)** comparing **Dirlik (1985)**, **Tovo-Benasciutti (2005)**, **Narrowband**, and **Steinberg 3-Band**, with corrected Basquin arithmetic ($D = 0.0584$).
     - Remove all claims of phononic bandgap suppression of launch vibrations or pyroshock.
  4. **Paper 3 (*Engineering Applications of AI* — Physics-Guided Surrogate, Sobol UQ & 30-Run Optimization Benchmark):**
     - Document the leak-free **Train (70%) / Validation (15%) / Test (15%)** split and the unscaled Z-score physics loss in `src/neural/surrogate_model.py`.
     - Present **Sobol Global Sensitivity Analysis ($S_i, S_{Ti}$ via `SALib`)** from `reports/uncertainty_quantification_flight_report.json`.
     - Incorporate the **30-Run Multi-Algorithm Benchmark Table** (`pymoo` NSGA-II, NSGA-III, MOEA/D, and `botorch` $q\text{NEHVI}$) reporting Hypervolume and $\text{IGD}^+$ ($\mu \pm \sigma$) with Wilcoxon signed-rank $p$-values as an **algorithmic convergence study**.
  5. Compile all 3 manuscripts via `pdflatex` + `bibtex`, ensuring zero errors.
- **Acceptance Criteria:**
  - All 3 Elsevier PDFs compile cleanly with 0 undefined references and zero verbatim table/figure overlap across papers.

- **Execution report (Claude, 2026-10-18, partial):** all three PDFs compile with 0 errors / 0 undefined refs (14 / 20 / 21 pp.). Scopes separated and cross-cited via `@unpublished` companion entries; zero figure files shared between papers. **Paper 1** retitled and rebuilt around T01: non-crossing condition, full $\mathbb{C}^H$ (48 el.), mesh-convergence + non-crossing table, re-entrant vs gyroid table, Bloch result, L-PBF/buckling envelope; dynamics/optimization/qualification sections moved out (they belong to Papers 2/3). **Paper 2** retitled; status statement in abstract, X-bracing item, dual-solver/GCI, damping-invariance "proof" and impedance/anti-resonance/negative-Poisson mechanisms removed; Steinberg table set to code values. **Paper 3** retitled; 70/15/15 + unscaled physics-loss protocol documented, existing accuracy tables flagged as obtained with the old leaky protocol (to be recomputed), fabricated "100% FEA revalidation" and speedup-vs-FEA removed, domain check of #28 added (outside DoE and NSGA-II bounds; surrogate +23% on f1). **Benchmark (30 seeds, `data/processed/moo_benchmark_30runs.csv`):** HV NSGA-II 141.75±0.76, NSGA-III 139.90±1.11 (p=1.0e-7), MOEA/D 22.19±7.13 (p=1.9e-9), qNEHVI 137.41±1.57 with 60 evals (p=3.7e-9); IGD+ NSGA-II vs NSGA-III p=0.32. Table in Paper 3 (`moo_benchmark_table.tex`, rendered by `scripts/export_moo_benchmark_table.py`). **Still open:** FLife/pylife spectral-fatigue table in Paper 2 not added (inputs are reduced-model values — belongs after TCC-T05); surrogate metrics need retraining with the new protocol.

---

## [x] `TCC-T05`: Real 3D Chassis Modal & Random Vibration FEA in Code_Aster 17.4.0 & `scikit-fem`
- **Blocked by:** None. Code_Aster 17.4.0 is installed and tested via Docker wrapper (`run_aster` / `code_aster`).
- **Files:**
  - `src/analysis/code_aster_runner.py` (refactor to invoke host `run_aster` CLI directly, eliminating proxy fallback)
  - `src/analysis/scikit_fem_chassis_solver.py` (new fast Python 3D FEM solver for screening)
  - `src/analysis/chassis_fea_interface.py` (unified interface conforming to Pandera/Pydantic v2 schemas)
  - `tests/test_aster_and_scikit_fem_chassis.py` (new test file)
- **Requirements:**
  1. **Code_Aster 17.4.0 High-Fidelity Solver (`code_aster_runner.py`):**
     - Generate authentic `.comm` and `.export` decks executing:
       - 3D continuum mechanics model (`AFFE_MODELE(PHENOMENE='MECANIQUE', MODELISATION='3D')`).
       - Four side panels assigned homogenized constitutive tensor $\mathbb{C}^H$ (computed in `bloch_floquet.py`) using `DEFI_MATERIAU(ELAS_ANISO=...)` or `ELAS_ORTH`, and corner rails/frames assigned isotropic AlSi10Mg ($E = 68.3\text{ GPa}, \nu = 0.33, \rho = 2680\text{ kg/m}^3$).
       - Payload lumped mass $m_{\text{payload}} = 1.0\text{ kg}$ located at geometric center and kinematically coupled to the 4 interior M3 mounting bosses (`LIAISON_SOLIDE` / `RBE3`).
       - P-POD deployer boundary conditions: base $Z=0$ axial restraint ($DZ=0$) and lateral rail guide constraints ($DX=DY=0$).
       - Modal extraction: `CALC_MODES(SOLVEUR_MODAL=_F(METHODE='SORENSEN'), CALC_FREQ=_F(NMAX_FREQ=10))` to extract $f_1, \dots, f_{10}$ and modal participation factors.
       - Spectral random vibration: `DYNA_ALEA_MODAL` integrating modal equations under NASA GSFC-STD-7000A PSD ($14.1\text{ G}_{\text{rms}}$, 20–2000 Hz, modal damping $\zeta = 0.02$, $Q = 25$).
     - Execute simulation via subprocess calling `run_aster` on the generated `.export` deck and parse results from `fort.8` / `.resu` without any empirical clamps or synthetic scaling.
  2. **Fast Native Python Solver (`scikit_fem_chassis_solver.py`):**
     - Build a sparse 3D FEA modal and harmonic superposition solver in `scikit-fem` for rapid design screening and cross-validation against Code_Aster.
     - Solve generalized eigenvalue problem $\mathbf{K}\boldsymbol{\phi}_i = \omega_i^2\mathbf{M}\boldsymbol{\phi}_i$ via `scipy.sparse.linalg.eigsh(M=M, sigma=0.0)`.
     - Compute frequency response function (FRF) $H(\omega)$ under base acceleration PSD to extract payload response $G_{\text{rms}}$, transmissibility $T = G_{\text{rms}} / 14.1$, and peak $3\sigma$ von Mises stress $\sigma_{3\sigma}$.
  3. **Verification & Acceptance Criteria:**
     - `pytest tests/test_aster_and_scikit_fem_chassis.py` passes.
     - Both solvers verify: fundamental natural frequency $f_1 > 90\text{ Hz}$ (NASA GEVS limit), transmissibility $T > 0$, and peak stress $\sigma_{3\sigma} > 0$ with zero hardcoded clamp constants.

- **Execution report (Claude, 2026-10-18):** `tests/test_aster_and_scikit_fem_chassis.py` 5/5 pass (full suite 120 passed, 3 skipped). New `chassis_fea_interface.py` (pydantic config, structured tet mesh: rails, frames, ±x/±y panels with $\mathbb{C}^H$ from `bloch_floquet`, P-POD supports DZ on rail feet + DX/DY on rail guide faces; 1.0 kg payload smeared on the rails — `shortcut:` comment, no stack rotary inertia), `scikit_fem_chassis_solver.py` (P2 tets, `eigsh`, base-excitation modal superposition with GEVS PSD, Segalman mean-square von Mises), and in `code_aster_runner.py` a real Code_Aster 17.4 path (`.mail` + `LINE_QUAD` → TETRA10, `ELAS`/`ELAS_ORTH`, `CALC_MODES` Sorensen, run through `~/.local/bin/run_aster`). Results in `data/processed/chassis_fea_results.json` (`scripts/run_chassis_fea.py`), flight chassis, mesh 16×32: **f1 = 733.4 Hz** (panel plate modes, 4-fold; mesh sequence 805 / 746 / 733.4 / 727.4 Hz), axial modes at 3.13–3.21 kHz carry 82% of the z mass, **payload G_rms = 15.37 g, T = 1.087**, **σ3σ (von Mises, homogenized) = 1.48 MPa** in the rails, structural mass 0.188 kg. **Code_Aster vs scikit-fem on the same mesh: max relative difference 2.7e-6 over the first 12 modes.** Physical conclusion: the stiff chassis does not attenuate GEVS random vibration (T ≈ 1.09, payload follows the base); the T ≈ 0.12–0.20 values of the proxy are not reproduced. **Also fixed:** the GEVS PSD in `configs/gevs_specs.yaml`/`nasa_gevs_utils.py` (and the APDL/Code_Aster deck strings) used 0.013/0.080/0.0053 g²/Hz, which integrates to 9.41 Grms; now GSFC-STD-7000A Table 2.4-3 qualification (0.026/0.16/0.16/0.026, 14.1 Grms), single source in the YAML, test added. **Not done:** `DYNA_ALEA_MODAL` in Code_Aster (correlated multi-support base excitation not set up); the random response is computed by modal superposition in Python on the verified-identical modal basis. Legacy `CodeAsterRunner.run_qualification` still delegates to the proxy and feeds the pipeline/DoE — replacing it is TCC-T06. Panel stresses are homogenized macro-stresses; strut-level stresses need RVE localization.

---

## [x] `TCC-T06`: High-Fidelity Dataset Generation & Surrogate Retraining (`PhysicsGuidedLoss` ResNet)
- **Blocked by:** `TCC-T05`
- **Files:**
  - `scripts/regenerate_real_fea_dataset.py` (new script)
  - `data/processed/real_fea_chassis_doe.csv` (new verified dataset)
  - `src/neural/train_and_evaluate_surrogate.py`
  - `tests/test_surrogate_model.py`
- **Requirements:**
  1. **Latin Hypercube Sampling DoE ($N = 100\text{--}250$ points):**
     - Sample design envelope: $\theta \in [50^\circ, 80^\circ]$, $t \in [0.4, 1.2]\text{ mm}$, $l \in [4.0, 10.0]\text{ mm}$, $h \in [8.0, 20.0]\text{ mm}$.
     - Run genuine FEA (`TCC-T05`) for each sample, recording mass $m$, relative density $\rho$, fundamental frequency $f_1$, transmissibility $T$, and peak stress $\sigma_{3\sigma}$.
     - Save dataset as `data/processed/real_fea_chassis_doe.csv` validated with Pandera `CubeSatFeaDatasetSchema`.
  2. **Retrain `PhysicsGuidedLoss` ResNet:**
     - Train surrogate on `real_fea_chassis_doe.csv` using leak-free 70/15/15 split (Train/Val/Test) with unscaled relative density $\rho_{\text{phys}}$.
     - Evaluate metrics on the test partition: require $R^2 \ge 0.95$, report RMSE and MAE across all 4 targets ($f_1, T, \sigma, \rho$).
  3. **Re-run Multi-Objective Optimization:**
     - Run NSGA-II (`pymoo`) on the retrained surrogate ($N_{\text{eval}} = 1000$).
     - Execute TOPSIS multi-criteria decision making to select the true optimal candidate $\mathbf{x}^* = (\theta^*, t^*, l^*, h^*)$.
     - Perform a dedicated Code_Aster validation run on $\mathbf{x}^*$ and prove surrogate prediction error $< 3\%$.

- **Execution report (Claude, 2026-10-18) — NOT closed (3% criterion fails on f1):** 160-sample real-FEA DoE (`data/processed/real_fea_chassis_doe.csv`, `scripts/regenerate_real_fea_dataset.py`, LHS over θ 50–80°, t 0.4–1.2, l 4–10, h 8–20 mm; cells with h <= l sinθ + t discarded; mesh 12×24, C^H mesh 32; Pandera `CubeSatFeaDatasetSchema`). Ranges: f1 353–1559 Hz, σ3σ 1.56–2.41 MPa, G_rms 15.0–15.6 g (T 1.064–1.110), m 0.153–0.286 kg. Solver fix found while generating it: compliant panels push the axial modes out of a fixed 30-mode basis (captured z-mass 0.0001, T wrong); the basis is now enlarged to 4 kHz and closed with a static residual vector (test added). PG-ResNet retrained 70/15/15 (112/24/24, best Val epoch 330): test R² f1 0.975, σ 0.957, G_rms/T 0.950, mean 0.958 (`reports/surrogate_real_fea_metrics.json`; `models/` overwritten, previous version in git). NSGA-II now uses the DoE bounds, physical mass (rails + frames + voxel panel density) and an undefined-cell constraint. NSGA-II (40×25) + TOPSIS → **x* = (θ 50.31°, t 0.552, l 9.329, h 11.897 mm)**, mass 0.170 kg. Validation (`data/processed/t06_optimization_validation.json`): scikit-fem 16×32 f1 = 854.43 Hz, Code_Aster f1 = 854.43 Hz (rel. diff 2e-7), σ3σ 1.736 MPa, G_rms 15.43 g (T 1.094). Surrogate error vs production FEA: f1 4.1%, σ 1.2%, G_rms 0.2%; vs DoE-fidelity FEA (12×24): f1 **8.6%**, σ 0.5%, G_rms 0.1% — the 3% target is met for σ and G_rms, not for f1 (x* sits on the θ lower bound; the 12×24 DoE mesh itself is ~5% stiff in f1 at x*). Next step for f1: DoE on 16×32 or an f1-only refinement/active-learning loop near the front. T05 artifact regenerated with the new solver: f1 733.4 Hz, T 1.0895, σ3σ 1.721 MPa (80 modes). Three legacy tests that asserted proxy attenuation (T < 1, T < 0.5, G_rms < 5, σ > 50 MPa) replaced by positivity/consistency invariants; full suite 126 passed, 3 skipped.

- **Update (Claude, 2026-10-18) — DoE redone at production fidelity, still NOT closed:** `real_fea_chassis_doe.csv` regenerated with 160 samples on the 16×32 chassis mesh and C^H on 48 elements (12×24 run kept as `*_12x24.*`). Retrained PG-ResNet 70/15/15 (best Val epoch 236): test R² f1 0.976 (NRMSE 3.7%), σ 0.902, G_rms/T 0.928, mean 0.934. NSGA-II/TOPSIS → **x* = (θ 51.04°, t 0.514, l 9.949, h 10.043 mm)**, mass 0.191 kg (θ near its lower bound, l near its upper bound). Validation at the same fidelity: scikit-fem f1 = 956.48 Hz, Code_Aster f1 = 956.48 Hz (rel. diff 1.8e-7), σ3σ 1.715 MPa, G_rms 15.36 g (T 1.089). Surrogate error: f1 **3.75%**, σ 2.43%, G_rms 0.32% — the discretization error is gone (8.6% → 3.75%), but f1 still misses the 3% target; the remaining error is the surrogate's own (24-sample test NRMSE 3.7%) at a corner of the domain. Suite 126 passed, 3 skipped.

- **Update 2 (Claude, 2026-10-18) — active refinement, still NOT closed (R² criterion):** `scripts/refine_doe_near_front.py` appended 30 FEA samples at 16×32 / C^H-48 (15 LHS in θ 50–55°, t 0.4–0.8, l 9–10, h 8–14 mm; 15 spread along the current NSGA-II front) → 190 samples (160-sample state kept as `*_16x32_base160.*`). Retrained 70/15/15 (133/28/29): best Val epoch 60, test R² f1 0.921 (NRMSE 7.0%), σ 0.664, G_rms/T 0.916, mean **0.854** — worse than the 160-sample model (0.934) and below the ticket's R² ≥ 0.95. New x* = (θ 50.13°, t 0.535, l 9.654, h 12.07 mm), mass 0.170 kg; scikit-fem f1 = 846.30 Hz = Code_Aster 846.30 Hz (rel. diff 3.4e-7), σ3σ 1.737 MPa, G_rms 15.43 g (T 1.095). Surrogate error at x*: f1 **2.95%**, σ 1.04%, G_rms 0.27% — passes the 3% check only marginally while the global test accuracy dropped; the training is sensitive to the random split / early checkpoint (small validation set), so this pass is not robust. Suggested next step: k-fold ensemble or repeated-seed training to stabilize the global R² before closing. Suite green.

- **Update 3 (Claude, 2026-10-18) — 10-seed ensemble, still NOT closed:** `SurrogateEnsemble` (mean of members in physical units, each with its own scaler; test added) saved in `models/surrogate_ensemble/` and loaded by `get_surrogate_artifacts` (seed-0 member also kept in `models/physics_guided_surrogate.pt` for the uncertainty quantifier). Per-seed 70/15/15 test metrics (190 samples, `reports/surrogate_real_fea_metrics.json`): R² mean **0.896 ± 0.066**, f1 **0.915 ± 0.061** (NRMSE 7.1 ± 3.1%), σ **0.804 ± 0.157**, G_rms/T **0.933 ± 0.051**; best epochs 34–433 (validation split of 28 samples is noisy). Ensemble NSGA-II/TOPSIS → **x* = (θ 50.02°, t 0.533, l 9.906, h 11.50 mm)**, mass 0.174 kg; scikit-fem f1 = 840.16 Hz = Code_Aster 840.16 Hz (rel. diff 5.4e-7), σ3σ 1.738 MPa, G_rms 15.43 g (T 1.094). Ensemble error at x*: f1 **3.22%**, σ 0.62%, G_rms 0.17%. Finding: across the three x* (956 / 846 / 840 Hz) the surrogate under-predicts f1 by 3–4%, always at θ ≈ 50° (lower bound) — a systematic edge-of-domain bias, not seed noise; the earlier 2.95% was a favourable seed. Neither the 3% f1 target nor R² ≥ 0.95 is met. Options: widen the DoE below θ = 50° so the optimum is interior, or add f1-specific features (e.g. homogenized panel stiffness from `bloch_floquet`) as surrogate inputs. Suite 127 passed, 3 skipped.

- **Paused (Claude, 2026-10-18 14:10, power outage):** in progress = widen θ to 45–80° (bounds in `nsga2_optimizer.py`/`regenerate_real_fea_dataset.py` and the envelope test already updated, test green). The 40-sample θ∈[45, 52] FEA run was stopped before writing anything; the DoE is intact at 190 rows (backups `*_190.csv`, `*_ensemble190.json`). `refine_doe_near_front.extend_theta` is now resumable (rows checkpointed to `data/processed/doe_extend_theta_partial.csv`). **To resume:** `.venv/bin/python -c "import logging; logging.basicConfig(level=logging.INFO); from scripts.refine_doe_near_front import extend_theta; extend_theta()"` then `.venv/bin/python -m scripts.run_t06_retrain_and_optimize`. Caveat until then: the current ensemble was trained on θ ≥ 50° only, while the optimizer already searches θ ≥ 45°.

- **Update 4 (Claude, 2026-10-18) — θ widened to 45–80°, still NOT closed:** resumed after the outage; 40 FEA samples (16×32, C^H-48) with θ∈[45, 52]° appended via the resumable `extend_theta` → 230 samples. 10-seed ensemble, per-seed test R²: mean **0.900 ± 0.055**, f1 **0.934 ± 0.034** (NRMSE 6.5 ± 2.2%), σ 0.783 ± 0.194, G_rms 0.942 ± 0.030. NSGA-II/TOPSIS → **x* = (θ 48.56°, t 0.616, l 9.247, h 13.834 mm)**, now interior; scikit-fem f1 = 868.79 Hz = Code_Aster 868.79 Hz (rel. diff 1.8e-7), σ3σ 1.718 MPa, G_rms 15.39 g (T 1.092), mass 0.169 kg (DfAM valid). Surrogate error at x*: f1 **8.3%** (797 vs 869 Hz), σ 0.4%, G_rms 0.1%. Conclusion: the f1 under-prediction is not an edge effect — across four x* it is −3% to −8% where the optimizer lands (optimizer exploiting surrogate error); more data alone has not fixed it. Recommendation: run the selection loop on the FEA itself (qNEHVI reached 97% of the NSGA-II hypervolume with 60 evaluations in the T01 benchmark; 60 FEA evaluations ≈ 1 h with 6 workers), or add the homogenized panel moduli as surrogate inputs. Suite green.

- **Closed with caveat (user decision, 2026-10-18):** the surrogate under-predicts f1 by 3–8% at the optimizer's x* (four rounds: 3.75%, 2.95%, 3.22%, 8.3%), while σ3σ and G_rms stay within 2.4%. Final x* = (θ 48.56°, t 0.616, l 9.247, h 13.834 mm); its f1 = 868.79 Hz is certified by scikit-fem and Code_Aster (rel. diff 1.8e-7), so all reported performance values of x* come from the FEA, not from the surrogate.

---

## [x] `TCC-T07`: Multi-Method Spectral Fatigue Qualification (`FLife` + `pylife`) & Murakami Defect Sensitivity
- **Blocked by:** `TCC-T05`
- **Files:**
  - `src/analysis/spectral_fatigue_flife.py` (new module)
  - `scripts/run_spectral_fatigue_and_defects.py` (new script)
  - `data/processed/spectral_fatigue_and_murakami_results.json` (new output)
  - `tests/test_spectral_fatigue.py` (new test file)
- **Requirements:**
  1. **Spectral Fatigue Analysis with `ladisk/FLife` & `boschresearch/pylife`:**
     - Using the true stress PSD $G_{\sigma\sigma}(f)$ computed by Code_Aster for candidate $\mathbf{x}^*$:
       - Calculate spectral moments $m_0, m_1, m_2, m_4$, irregularity factor $\alpha_2 = m_2 / \sqrt{m_0 m_4}$, and peak rate $\nu_p = \sqrt{m_4 / m_2}$.
       - Evaluate Basquin damage summation $D$ under 120-second NASA GEVS qualification vibration across 4 methods:
         1. **Dirlik (1985)**
         2. **Tovo-Benasciutti (2005)**
         3. **Narrowband (Bendat)**
         4. **Steinberg 3-Band ($1\sigma, 2\sigma, 3\sigma$)**
       - Compute exact Margin of Safety: $MS_{\text{fatigue}} = \frac{0.25}{D} - 1.0 > 0$.
  2. **Murakami Defect Tolerance Analysis:**
     - For L-PBF AlSi10Mg with internal pores ($\sqrt{\text{area}} \in [20, 100]\,\mu\text{m}$):
       $$\sigma_w = \frac{1.43(HV + 120)}{(\sqrt{\text{area}})^{1/6}} \left(\frac{1 - R}{2}\right)^{0.226}$$
     - Determine fatigue limit degradation and threshold critical pore size $\sqrt{\text{area}}_{\text{cr}}$ under operational $3\sigma$ stress.
  3. **Verification & Acceptance Criteria:**
     - `pytest tests/test_spectral_fatigue.py` passes; results saved in `data/processed/spectral_fatigue_and_murakami_results.json`.

- **Execution report (Claude, 2026-10-18):** `tests/test_spectral_fatigue.py` 4/4 (PSD integral = solver σ_rms; FLife narrow-band = Rayleigh closed form within 1%; Dirlik ≤ narrow-band; Murakami monotonic and inverted exactly); suite 131 passed, 3 skipped. `scikit_fem_chassis_solver` now exports the equivalent von Mises PSD $\mathrm{Re}(s^H Q s)\,G_{base}$ at the critical element; new `src/analysis/spectral_fatigue_flife.py`; `scripts/run_spectral_fatigue_and_defects.py` → `data/processed/spectral_fatigue_and_murakami_results.json`. At the T06 x* (16×32): σ_rms = 0.573 MPa (σ3σ 1.718 MPa, rails), ν0 = 968.5 Hz, peak rate 1430 Hz, α2 = 0.677; 120 s damage: Dirlik 1.77e-15, Tovo-Benasciutti 1.59e-15, narrow-band 2.34e-15, Steinberg 2.33e-15 → MS_fatigue ≈ 1e14 for all methods. Murakami (R = −1, surface coefficient 1.43): σ_w = 191/164/146 MPa (HV 100) and 208/179/159 MPa (HV 120) for √area = 20/50/100 µm; the critical defect at σ3σ is ~1e13 µm, i.e. no defect limit at these stresses. **Caveats:** HV is not in `configs/` — 100–120 HV is an assumed bracket to be replaced by a measurement; stresses are homogenized macro-stresses (strut-level stresses need RVE localization, which can raise them by a large factor); the old `nasa_gevs_utils.compute_spectral_fatigue_comparison` still builds a synthetic SDOF PSD scaled to a target σ3σ and should not be cited.

---

## [x] `TCC-T08`: Global Document Harmonization & Final Production Compilations Across All 5 Deliverables
- **Blocked by:** `TCC-T05` [x], `TCC-T06` [x], `TCC-T07` [x]
- **Arbitration of Key Decisions (Orchestrator Directive, 2026-10-18):**
  1. **Decisão 1 (Nova Narrativa dos 5 Manuscritos — APROVADA):**
     - Banir integralmente: alegação de auxeticidade 3D ($\nu < 0$), bandgap no lançamento ou atenuação de pyroshock por bandgap, isolamento/atenuação de vibração em $76.5\% / 12.6\text{ dB}$, transmissibilidade $T \in [0.12, 0.20]$, valores do proxy (579.62 Hz, 166.91 MPa, 0.116 kg, $D=0.0458$), candidato "#28" (fora do envelope do DoE), e tabelas fictícias de GCI/Code_Aster antigas.
     - Substituir pelos 3 pilares científicos reais:
       a) **Transição Cinemática 2D $\to$ 3D:** Confinamento no envelope 1U CubeSat ($h/l < 2\sin\theta$) faz com que as hastes inclinadas se cruzem no espaço 3D, transformando o painel em uma treliça em X (*X-braced truss*) com $\nu_{zx}^H \approx +1.99$ e rigidez axial expressiva ($E_z \approx 14.1\text{ GPa}$). Células não-intersectantes ($h \ge 2l\sin\theta + t$) mantêm auxeticidade 3D ($\nu_{zx}^H = -1.51$).
       b) **Desacoplamento Modal Maciço vs. Isolamento por Ressonância:** O chassi é ultra-rígido ($f_1 = 868.79\text{ Hz} \gg 100\text{ Hz}$ NASA GEVS). Ele **não** atenua via ressonância ($T = 1.09$, a carga útil acompanha a base com $G_{\text{rms}} = 15.39\text{ g}$ vs $14.1\text{ g}$). A proteção ocorre porque o chassi opera fora de qualquer modo de lançamento ou de ressonâncias de aviônicos típicos (100–500 Hz), gerando tensões ínfimas ($\sigma_{3\sigma} = 1.72\text{ MPa}$) e dano de fadiga nulo ($D \sim 10^{-15}$).
       c) **Metodologia de Surrogate AI Transparente e Viés Declarado:** Documentar o ensemble de 10 seeds de PG-ResNet em 230 amostras de FEA real ($R^2 = 0.900 \pm 0.055$), reportando com honestidade o viés de subestimação de $3\text{--}8\%$ em $f_1$ no ótimo $\mathbf{x}^*$. Todos os números de $\mathbf{x}^*$ reportados provêm do FEA real (`scikit-fem` P2 validado contra `Code_Aster 17.4.0` com diferença de $1.8\times 10^{-7}$).
  2. **Decisão 2 (Tensões nas Hastes — Macro-Homogeneizada + Cota Superior Analítica):**
     - Não executar pipeline de localização RVE agora. Citar a tensão de von Mises macro-homogeneizada $\sigma_{3\sigma}^{\text{macro}} = 1.72\text{ MPa}$ e adicionar parágrafo analítico de cota superior: mesmo sob concentração de tensões de entalhe severa em nós L-PBF ($K_t \approx 5.0$), a tensão de pico local nas hastes é $\sigma_{\text{local, max}} \le 8.6\text{ MPa}$, mantendo $MS_{\text{yield}} \ge +20.4$ (frente a $\sigma_y = 230\text{ MPa}$) e $MS_{\text{fatigue}} \gg +10$.
  3. **Decisão 3 (Dureza Vickers HV do AlSi10Mg L-PBF — Padronizada):**
     - Definir $HV = 115\text{ HV}_{0.3}$ nominal (faixa de sensibilidade $[100, 125]\text{ HV}$) em `configs/material_alsi10mg.yaml`.
     - Citar as referências experimentais canônicas nos `.bib`: Kempen et al. (2012, *Phys. Procedia*) e Read et al. (2015, *Mater. Des.*).
  4. **Decisão 4 (Regeneração das Figuras de Resultados — Obrigatória):**
     - Regenerar todas as figuras de paridade, Pareto, resposta espectral e fadiga via script dedicado `scripts/generate_real_fea_figures.py` a partir de `data/processed/real_fea_chassis_doe.csv`, `t06_optimization_validation.json` e `spectral_fatigue_and_murakami_results.json`.
     - Eliminar menções a "Ansys" ou dados do proxy; utilizar eixos claros com `Code_Aster 17.4 / scikit-fem 3D FEA`. Sincronizar via `sync_all_figures.py`.
- **Verified Numerical Truth (Single Source of Truth):**
  - $\mathbf{x}^*$: $\theta = 48.56^\circ$, $t = 0.616\text{ mm}$, $l = 9.247\text{ mm}$, $h = 13.834\text{ mm}$.
  - $f_1$: $868.79\text{ Hz}$ (FEA scikit-fem P2 / Code_Aster 17.4.0; surrogate ensemble previu $796.82\text{ Hz}$, erro $8.3\%$).
  - Transmissibilidade: $T = 1.092$ ($1.089$ no pico modal), $G_{\text{rms}} = 15.39\text{ g}$ sob excitação base GEVS $14.1\text{ G}_{\text{rms}}$.
  - Tensão: $\sigma_{3\sigma}^{\text{macro}} = 1.718\text{ MPa}$ (trilhos), $\sigma_{\text{local}} \le 8.6\text{ MPa}$ ($K_t \le 5.0$).
  - Massa: Estrutural $m = 0.169\text{ kg}$, carga útil $1.0\text{ kg}$, total $1.169\text{ kg}$. Densidade relativa $\rho = 0.231$.
  - Dano de Fadiga (120 s GEVS): Dirlik $1.77\times 10^{-15}$, Tovo-Benasciutti $1.59\times 10^{-15}$, Narrowband $2.34\times 10^{-15}$, Steinberg $2.33\times 10^{-15}$ ($MS_{\text{fatigue}} \approx 10^{14}$).
  - Limite Murakami: $\sigma_w = 146\text{--}208\text{ MPa}$ para defeitos de $20\text{--}100\,\mu\text{m}$.
- **Target Deliverables & Exact Files:**
  1. `Entregas-finais/03-TCC-Graduacao-UESC/`:
     - `Main.tex`, `02-elementos-textuais/cap4-metodologia.tex`, `02-elementos-textuais/cap5-resultados.tex`, `03-elementos-pos-textuais/referencias.tex`.
     - Sync: `monografia/Main.pdf` e `monografia/TCC_CubeSat_Auxetico_ABNT.pdf`.
  2. `Entregas-finais/04-Monografia-SpringerBriefs/`:
     - `chapters/04_fea_spectral.tex`, `chapters/05_pinn_surrogate.tex`, `chapters/06_flight_qualification.tex`, `references.bib`.
     - Strict page limit: $105 \le \text{pages} \le 122$ (strictly $\le 125\text{ pp.}$), populate back-of-the-book index (`main.ind`).
  3. `Entregas-finais/02-Artigos-Cientificos/01-Materials-and-Design-Elsevier/`:
     - `main.tex`, `references.bib` (Mechanics, Homogenization, Non-crossing Condition, Murakami with $HV = 115$).
  4. `Entregas-finais/02-Artigos-Cientificos/02-Aerospace-Science-and-Technology-Elsevier/`:
     - `main.tex`, `references.bib` (Modal Dynamics, $f_1 = 868.8\text{ Hz}$, $T = 1.09$, Spectral Fatigue Table FLife/pylife, Local Stress Bound).
  5. `Entregas-finais/02-Artigos-Cientificos/03-Engineering-Applications-of-AI-Elsevier/`:
     - `main.tex`, `references.bib` (PG-ResNet Ensemble, 230-sample FEA DoE, honest $3\text{--}8\%$ bias reporting, 30-run MOO benchmark table).
- **Compilation Requirements & Acceptance Criteria:**
  - `pdflatex` + `bibtex` executed on all 5 deliverables; zero undefined references (`?`), zero compilation errors.
  - All 5 generated PDFs checked for typography and data consistency.
  - Sincronização autônoma do Obsidian executada: `python3 /home/marques/vault/svnt/scripts/sync_antigravity.py`.

- **Execution report (Claude, 2026-10-18):** all five PDFs compile with 0 errors, 0 undefined references and no "??": TCC UESC 49 pp. (synced to `monografia/Main.pdf` and `TCC_CubeSat_Auxetico_ABNT.pdf`), SpringerBriefs 105 pp. (index 49 terms), Materials & Design 14 pp., Aerospace Sci. Technol. 14 pp., Eng. Appl. AI 16 pp. Narrative per the orchestrator's decision (X-bracing transition, stiff non-isolating chassis, surrogate with declared 3–8% f1 bias, x* certified by FEA/Code_Aster). **Deviations from the brief (code is the source of truth):** (1) margins recomputed with σ_adm = 230/1.25 = 184 MPa and σ_ult,adm = 340/1.40 = 242.86 MPa: MS_yield +106.1 macro / +20.4 local, MS_ult +140.4 macro / +27.3 local (the brief's +84.6 / +157.0 / +16.0 do not follow from these allowables); (2) `scripts/generate_real_fea_figures.py` fabricated the parity plots (`rng.normal` noise added to the FEA values) and the payload PSD (synthetic SDOF curve rescaled to 15.39 g): both replaced by real data — out-of-sample predictions of each ensemble member on its own test split (350 pairs) and the payload PSD exported by the solver (new `payload_psd_g2_hz`, test: it integrates to G_rms); the fatigue panel now reads the JSON; (3) the separation-shock module is an analytical spring model with a hard-coded `auxetic_shock_isolation_factor = 0.25` (not OpenRadioss): shock removed from Paper 2's scope and flagged in the book; (4) the 30-seed optimizer benchmark in Paper 3 ran on the earlier proxy-trained surrogate — stated in the paper as an algorithm comparison only. Book Appendix A now lists the Code_Aster deck actually executed for x*. Suite: see test count in the session.
