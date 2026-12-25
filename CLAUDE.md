# CLAUDE.md — `tcc-cubesats` (FUV v3.0)

## Project Overview
Finite-element structural analysis, periodic homogenization, Bloch–Floquet dispersion, physics-guided surrogate modeling, and multi-objective optimization of a **1U CubeSat AlSi10Mg (L-PBF, as-manufactured vertical) cellular chassis** under **NASA GSFC-STD-7000B (GEVS)** random vibration ($14.1\text{ G}_{\text{rms}}$, $20$–$2000\text{ Hz}$, $0.026 / 0.16 / 0.026\text{ g}^2/\text{Hz}$).

**Critical physical facts (see [`truth.json`](truth.json), FUV v3.0):**
- Both $\mathbf{x}_0$ and $\mathbf{x}^*$ have crossed struts ($h/l \le 2\sin\theta + t/l$); they behave as 3D X-braced frames, **not** auxetic cores.
- No passive vibration isolation: $T = 1.092$ at $\mathbf{x}^*$ ($G_{\text{rms,pay}} = 15.40\text{ G}_{\text{rms}}$); first optical branch at $39.94\text{ kHz}$ with 0 complete bandgaps.
- Primary solver: `scikit-fem` (TetP2 `16×32`). `Code_Aster` is used strictly for independent modal cross-verification (max rel. diff. $7.17 \times 10^{-6}$ over 12 modes).
- Margins are positive only under `guided_rails` ($MS_{\text{wall}} = +3.89$, $MS_e = +0.94$); `clamped_feet` ($2.00\text{ kg}$) fails ($MS_{\text{wall}} = -0.58$, $MS_e = -0.83$).
- No external funding or institutional financial support was received. Never add acknowledgments or funding claims.

## Environment & Canonical Commands
- Python venv: `.venv/bin/python`, `.venv/bin/pytest` (managed via `uv sync --extra test`).
- Regenerate all manuscript macros and run document-sync checks: `make check`.
- Rebuild EAAI submission bundle: `make eaai-submission`.
- Rebuild `truth.json` (requires full F1/F3 artifacts in `data/processed/`): `.venv/bin/python -m scripts.build_truth_json`.

## Anti-Mocking & Single-Source-of-Truth Rule
1. Never hardcode FEA, homogenization, fatigue, or benchmark outputs in prose, docs, or LaTeX tables.
2. Always read canonical numbers from [`truth.json`](truth.json) (FUV v3.0) and verify via `make check`.
3. Treat `docs/adr/0001..0007.md`, `benchmarks/sota_assessment/*.md`, and `docs/archive/*` as **historical pre-FUV v3.0 records** only.
4. Active companion manuscripts (both **in preparation**, not yet submitted): AST and EAAI (plus UESC TCC and SpringerBriefs monograph).
