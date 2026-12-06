# Dispatch Assignment

- **Role**: Survey Explorer — Sync Drift, `.gitignore`, Models & Zenodo/Citation Templates
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f127191932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)

## Objective
Read-only survey of `make check`, sync drift, `.gitignore`, `models/`, `LICENSE`, and sibling `IC` metadata templates:
1. Run `make check` (read-only/check mode — do NOT edit any project files) and inspect the exact failure details on `tab_uncertainty_quantification.tex` (`monografia/04-figuras/tab_uncertainty_quantification.tex` vs `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex`), plus inspect `Makefile`, sync scripts, and the test asserting sync so we know which file is authoritative and how sync works without touching manuscript prose/numbers.
2. Inspect `/home/marques/Área de trabalho/2026.2/TCC/.gitignore`, `LICENSE`, `pyproject.toml`/`README.md`, and `models/` (`models/f3_c16/`, `models/surrogate_ensemble/`, `models/physics_guided_surrogate.pt`, etc. with file sizes and git tracking status).
3. Read `/home/marques/Área de trabalho/2026.2/IC/CITATION.cff`, `/home/marques/Área de trabalho/2026.2/IC/.zenodo.json`, and `/home/marques/Área de trabalho/2026.2/IC/.gitignore` in full.
4. Inspect `TCC` project metadata (title, abstract/description, keywords, version, license, existing README/citation info) to prepare exact fields for `CITATION.cff` and `.zenodo.json` (with zero funding/AEB mentions).
5. Write your structured report to `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/handoff.md` and notify parent via `send_message`.
