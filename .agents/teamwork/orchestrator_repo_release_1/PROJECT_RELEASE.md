# Project: tcc-cubesats-repo-release

## Architecture
Sequential release pipeline across three decoupled operational domains operating on `/home/marques/Área de trabalho/2026.2/TCC`:
1. **Workspace Archiving (`M1`)**: Non-destructive `mv` of local-only clutter (`237.37 MiB`, 14 items, 0 tracked files) to `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/{backups_antigos,pdfs_legados,notas_revisao}/`.
2. **Sync & Metadata (`M2`)**: Restore `monografia/04-figuras/tab_uncertainty_quantification.tex` from authoritative `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex`, update `.gitignore` (`models/f3_c16/`, `backups/`), author `CITATION.cff` and `.zenodo.json` (MIT, zero funding/AEB), and verify `make check` (28/28) plus CI checks (`ruff`, `pytest`).
3. **Git Consolidation & Release (`M3`)**: Create atomic Conventional Commits on `fix/monografia-revisao`, fast-forward merge `main` (`git merge --ff-only`), push `origin/main` without `--force` or commit rewrites, verify tag `v3.0` absent, and verify clean `git status --porcelain`.

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Archive `backups_antigos/` | Move `backups/`, `monografia/.backup_pre_sync_2026-10-18.tgz`, and 4 `*.tar.gz` under `Entregas-finais/02-Artigos-Cientificos/` to `../_arquivo_TCC/backups_antigos/` | M1 | ORIGINAL_REQUEST R1 / Survey 1 |
| 2 | Archive `pdfs_legados/` | Move `monografia_tcc_final.pdf` and `monografia_tcc_v8.pdf` to `../_arquivo_TCC/pdfs_legados/` | M1 | ORIGINAL_REQUEST R1 / Survey 1 |
| 3 | Archive `notas_revisao/` | Move 6 root audit `.md` files (`CONFERENCIA_*.md`, `PENDENCIAS_FECHAMENTO.md`, `RELATORIO_*.md`) to `../_arquivo_TCC/notas_revisao/` | M1 | ORIGINAL_REQUEST R1 / Survey 1 |
| 4 | Preserve local deliverables | Keep `Entregas-finais/`, `monografia/`, `models/f3_c16/`, `docs/referencias/`, `.scratch/` intact locally | M1 | ORIGINAL_REQUEST R1 / Survey 1 |
| 5 | Restore `make check` 28/28 | Sync `monografia/04-figuras/tab_uncertainty_quantification.tex` from `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` without modifying prose/numbers | M2 | ORIGINAL_REQUEST R2 / Survey 2 |
| 6 | Update `.gitignore` | Append `models/f3_c16/` and `backups/`; keep `models/surrogate_ensemble/` and `models/physics_guided_surrogate.pt` tracked | M2 | ORIGINAL_REQUEST R2 / Survey 2 |
| 7 | Create `CITATION.cff` & `.zenodo.json` | Valid YAML/JSON following `../IC/` templates for `Marques-svnt/tcc-cubesats`, MIT license, Gabriel (`0009-0008-8868-5100`) & Nila C. F. L. Medeiros (UESC), `v3.0`/DOI placeholders, zero funding/AEB mentions | M2 | ORIGINAL_REQUEST R2 / Survey 2 |
| 8 | CI pre-flight check | Verify `make check` (28/28) and inspect `ruff check src tests` / `ruff format --check src tests` / `pytest tests/` status | M2 | Survey 2 & 3 |
| 9 | Atomic Conventional Commits | Stage and commit pending changes on `fix/monografia-revisao` in logical domain commits (`feat(core,analysis,cad)`, `feat(scripts)`, `data(processed,fea)`, `chore(models)`, `docs(repo)`, `chore(agents)`) | M3 | ORIGINAL_REQUEST R3 / Survey 3 |
| 10 | Fast-forward merge & push | `git checkout main && git merge --ff-only fix/monografia-revisao && git push origin main` (no force-push, no commit rewrites, no `v3.0` tag, empty `git status --porcelain`) | M3 | ORIGINAL_REQUEST R3 / Survey 3 |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Workspace Cleanup | Archive 14 R1 items (`237.37 MiB`) to `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` | Survey | DONE (`248,904,457` B archived, 0 deletions) |
| M2 | Sync Fix, `.gitignore`, Metadata & Verification | Fix `tab_uncertainty_quantification.tex` sync, update `.gitignore`, create `CITATION.cff` & `.zenodo.json`, pass `make check` 28/28 | M1 | DONE (`make check` 28/28, YAML/JSON valid, 0 funding/AEB) |
| M3 | Atomic Conventional Commits & GitHub Release | Commit domain groups on `fix/monografia-revisao`, ff-merge to `main`, push `origin/main`, verify clean tree & no `v3.0` tag | M2 | IN_PROGRESS (Gate PASS -> Phase B ff-merge & push) |

## Interface Contracts
- **M1 → M2**: All 14 R1 targets moved to `../_arquivo_TCC/{backups_antigos,pdfs_legados,notas_revisao}/`; `Entregas-finais/` and `monografia/` intact; zero tracked files modified or deleted.
- **M2 → M3**: `make check` exits `0` (`28 passed`); `models/f3_c16/` and `backups/` ignored by `.gitignore`; `CITATION.cff` (valid YAML) and `.zenodo.json` (valid JSON) present at repo root with zero funding/AEB mentions; no manuscript prose/numbers altered.
- **M3 → Sentinel**: `git rev-parse main == git rev-parse origin/main == git rev-parse fix/monografia-revisao` via `--ff-only`; `git tag -l v3.0` empty; `git ls-files models/f3_c16` empty; `git status --porcelain` empty at push completion.
