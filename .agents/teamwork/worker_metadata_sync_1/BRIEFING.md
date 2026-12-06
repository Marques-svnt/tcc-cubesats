# BRIEFING — 2026-12-06T13:22:30Z

## Mission
Execute Milestone 2 (R2): restore `make check` (28/28) by syncing `tab_uncertainty_quantification.tex`, update `.gitignore` for `models/f3_c16/` and `backups/`, create `CITATION.cff` and `.zenodo.json`, and run full verification checks.

## 🔒 My Identity
- Archetype: teamwork_preview_worker
- Roles: implementer, qa, specialist
- Working directory: /home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1
- Original parent: c56919a0-749a-493c-8526-8f1271932c
- Milestone: Milestone 2 — Sync Restoration, `.gitignore`, Zenodo/Citation Metadata, & Verification

## 🔒 Key Constraints
- Never permanently delete any file (`rm`).
- Never modify any manuscript prose or scientific numbers; only copy `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` -> `monografia/04-figuras/tab_uncertainty_quantification.tex`.
- Never run `git commit`, `git push`, or create tag `v3.0`.
- Zero mentions of funding, grants, AEB, FAPESP, CNPq, or CAPES, and zero legacy banned numbers (`116.0`, `-12.6`, `GSFC-STD-7000A`, `Candidate 28`, `#28`, etc.) in `CITATION.cff` and `.zenodo.json`.
- Keep `models/surrogate_ensemble/` and `models/physics_guided_surrogate.pt` tracked in Git.

## Current Parent
- Conversation ID: c56919a0-749a-493c-8526-8f1271932c
- Updated: 2026-12-06T13:22:30Z

## Task Summary
- **What to build**: Sync `tab_uncertainty_quantification.tex`, append `models/f3_c16/` and `backups/` to `.gitignore`, create `CITATION.cff` and `.zenodo.json` at repo root, and verify `make check`, YAML/JSON validation, `ruff`, and `pytest`.
- **Success criteria**: `make check` passes 28/28; `git check-ignore -v models/f3_c16/ backups/` matches `.gitignore`; `git ls-files models/f3_c16` is empty; `CITATION.cff` and `.zenodo.json` valid and compliant; CI pre-flight checks documented.
- **Interface contracts**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (`## 2026-12-06T12:54:40Z`)
- **Code layout**: `/home/marques/Área de trabalho/2026.2/TCC`

## Key Decisions Made
- Copied `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` -> `monografia/04-figuras/tab_uncertainty_quantification.tex` (SHA-256 verified identical; zero manuscript prose/numbers altered).
- Appended `models/f3_c16/` and `backups/` to `.gitignore`; production models (`models/surrogate_ensemble/` and `models/physics_guided_surrogate.pt`) remain tracked.
- Created `CITATION.cff` and `.zenodo.json` with `license: MIT`, `v3.0` / DOI placeholders, Gabriel Marques de Andrade (`0009-0008-8868-5100`) & Nila C. F. L. Medeiros (UESC), `https://github.com/Marques-svnt/tcc-cubesats`, and zero funding/AEB/banned-term mentions.
- Documented read-only CI pre-flight results (`ruff` via `/home/marques/.local/bin/ruff`, and `pytest` per-file after full-suite run stalled at `test_optimization.py::test_multi_seed_moo_benchmark_hv_igdplus_wilcoxon`).

## Change Tracker
- **Files modified**: `monografia/04-figuras/tab_uncertainty_quantification.tex` (gitignored sync copy), `.gitignore`, `CITATION.cff` (new), `.zenodo.json` (new)
- **Build status**: `make check` passed (`28 passed in 4.10s`, exit code `0`)
- **Pending issues**: None for M2 (handoff ready for M3 Git release; pre-existing `ruff` lint/format issues and `test_optimization.py` stall noted in `handoff.md`).

## Quality Status
- **Build/test result**: `make check` 28/28 passed; 29/30 pytest files passed cleanly; `tests/test_optimization.py` passed 6/9 before stalling on `test_multi_seed_moo_benchmark_hv_igdplus_wilcoxon` (in full-suite run) and timing out at 30s on `test_short_evolutionary_optimization_run`.
- **Lint status**: `/home/marques/.local/bin/ruff check src tests` -> 444 errors (`.venv/bin/ruff` absent); `ruff format --check src tests` -> 57 files would be reformatted, 19 already formatted.
- **Tests added/modified**: None (metadata/sync milestone).

## Artifact Index
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1/DISPATCH.md` — Assignment
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1/progress.md` — Liveness heartbeat
- `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1/handoff.md` — Final Hard Handoff report
