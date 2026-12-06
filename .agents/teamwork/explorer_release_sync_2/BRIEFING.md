# BRIEFING — 2026-12-06T12:58:00Z

## Mission
Read-only survey of `make check` / `tab_uncertainty_quantification.tex` sync drift, `.gitignore`, `LICENSE`, `models/`, and sibling `IC` metadata templates (`CITATION.cff`, `.zenodo.json`, `.gitignore`) to produce an actionable handoff report for release sync & metadata preparation.

## 🔒 My Identity
- Archetype: teamwork_preview_explorer
- Roles: Survey Explorer — Sync Drift, .gitignore, Models & Zenodo/Citation Templates
- Working directory: /home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2
- Original parent: c56919a0-749a-493c-8526-8f127191932c
- Milestone: tcc-cubesats release sync & Zenodo/citation preparation

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any project/repository files
- Never permanently delete any file (`rm`)
- Never modify any manuscript prose or scientific numbers
- Write only to `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/`

## Current Parent
- Conversation ID: c56919a0-749a-493c-8526-8f127191932c
- Updated: 2026-12-06T12:58:00Z

## Investigation State
- **Explored paths**:
  - `Makefile`, `scripts/export_fuv_macros.py`, `scripts/export_artigo_I_artifacts.py`, `scripts/export_eaai_artifacts.py`, `scripts/export_springer_brief_artifacts.py`, `scripts/run_uncertainty_analysis.py`
  - `tests/test_truth_json.py`, `tests/test_fuv_macros.py`, `tests/test_artigo_I_artifacts.py`, `tests/test_eaai_artifacts.py`, `tests/test_springer_brief_artifacts.py`
  - `monografia/04-figuras/tab_uncertainty_quantification.tex`, `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex`, `reports/uncertainty_quantification_flight_report.md`
  - `.gitignore`, `.git/info/exclude`, `LICENSE`, `pyproject.toml`, `README.md`, `CHANGELOG.md`
  - `models/` (`models/cad/`, `models/f3_c16/`, `models/surrogate_ensemble/`, `models/physics_guided_surrogate.pt`, `models/surrogate_scaler.json`)
  - `Entregas-finais/03-TCC-Graduacao-UESC/{Main.tex,01-elementos-pre-textuais/1-Inf.Capa-FolhaRosto.tex}`, `Entregas-finais/04-Monografia-SpringerBriefs/main.tex`, `Entregas-finais/02-Artigos-Cientificos/{02-Aerospace-Science-and-Technology-Elsevier/submission_ast/main.tex,03-Engineering-Applications-of-AI-Elsevier/main.tex}`
  - `/home/marques/Área de trabalho/2026.2/IC/{CITATION.cff,.zenodo.json,.gitignore}`
- **Key findings**:
  - `make check` exits 2 with 27 passed, 1 failed (`tests/test_fuv_macros.py::test_monografia_is_in_sync_with_the_tcc_deliverable`) solely on `04-figuras/tab_uncertainty_quantification.tex`.
  - `Entregas-finais/03-TCC-Graduacao-UESC/` is authoritative (`src` in test); `monografia/04-figuras/tab_uncertainty_quantification.tex` was overwritten on 2026-11-01 by `scripts/run_uncertainty_analysis.py`, whereas `tab_uncertainty_quantification.tex` is not `\input` anywhere in either TCC tree. Copying `src -> dst` fixes `make check` cleanly.
  - `models/f3_c16/` (180 files, 7.4 MB) is untracked and unignored; `backups/` (160 MB) is only in `.git/info/exclude`, not `.gitignore`. Production models (`surrogate_ensemble/` 884 KB, `physics_guided_surrogate.pt` 84 KB, `surrogate_scaler.json` 4 KB, `cad/` 19 MB) are already tracked.
  - `LICENSE` is MIT (2026 Gabriel Marques de Andrade). `IC/CITATION.cff` and `IC/.zenodo.json` provide exact templates for `TCC` adaptation.
- **Unexplored areas**: None within assigned scope.

## Key Decisions Made
- Recommend `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` as authoritative source to copy to `monografia/04-figuras/tab_uncertainty_quantification.tex`.
- Recommend adding `models/f3_c16/` and `backups/` to `.gitignore` and setting `license: MIT` in both `CITATION.cff` and `.zenodo.json`.

## Artifact Index
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/DISPATCH.md` — Dispatch assignment
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/BRIEFING.md` — Persistent working memory
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/progress.md` — Liveness heartbeat
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/handoff.md` — 5-component survey handoff report
