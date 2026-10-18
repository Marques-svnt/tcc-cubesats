# CLAUDE.md — TCC (`cubesat-tcc-opt`)

## Project Overview
Multi-objective structural and dynamic optimization of a 1U CubeSat auxetic (re-entrant bow-tie) primary chassis in AlSi10Mg manufactured via L-PBF, qualified under NASA GEVS (GSFC-STD-7000A) random vibration and spectral fatigue criteria.

## Active Workflow
1. Read `.antigravity/SPEC.md` and `.antigravity/TICKETS.md` before making any edits.
2. Execute tickets sequentially (`TCC-T01` through `TCC-T04`).
3. Virtual environment: `/home/marques/Área de trabalho/2026.2/TCC/.venv/bin/python` and `/home/marques/Área de trabalho/2026.2/TCC/.venv/bin/pytest`.
4. Deliverables directory: `Entregas-finais/` (`02-Artigos-Cientificos/`, `03-TCC-Graduacao-UESC/`, `04-Monografia-SpringerBriefs/`) and root `monografia/`.
5. **Anti-Mocking Rule:** Never hardcode FEA/homogenization outputs or fake statistical benchmarks. All numbers in the LaTeX tables must come directly from executing the Python solvers.
