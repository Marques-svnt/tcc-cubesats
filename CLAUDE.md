# CLAUDE.md — TCC (`cubesat-tcc-opt`)

## Project Overview
Multi-objective structural and dynamic optimization of a 1U CubeSat auxetic (re-entrant bow-tie) primary chassis in AlSi10Mg manufactured via L-PBF, qualified under NASA GEVS (GSFC-STD-7000A) random vibration and spectral fatigue criteria.

## Active Workflow
1. Read `.antigravity/SPEC.md` and `.antigravity/TICKETS.md` before making any edits.
2. Execute tickets sequentially:
   - **Phase F7 (SpringerBriefs Monograph Major Revision — FUV v3.0):** `F7-T01` → `F7-T02` → `F7-T03` → `F7-T04` (write report to `.antigravity/F7_REPORT.md`).
   - **Phase F8 (TCC UESC Cascade):** `F8-T01` (write report to `.antigravity/F8_REPORT.md`).
   - **Phase F9 (Elsevier Companion Articles Cascade):** `F9-T01` (AST) → `F9-T02` (EAAI) (write report to `.antigravity/F9_REPORT.md`).
3. Virtual environment: `/home/marques/Área de trabalho/2026.2/TCC/.venv/bin/python` and `/home/marques/Área de trabalho/2026.2/TCC/.venv/bin/pytest`.
4. Deliverables directory: `Entregas-finais/` (`02-Artigos-Cientificos/`, `03-TCC-Graduacao-UESC/`, `04-Monografia-SpringerBriefs/`) and root `monografia/`.
5. **Anti-Mocking Rule:** Never hardcode FEA/homogenization outputs or fake statistical benchmarks. All numbers in the LaTeX tables and prose must come directly from executing the Python solvers and exporting via `truth.json` macros.

