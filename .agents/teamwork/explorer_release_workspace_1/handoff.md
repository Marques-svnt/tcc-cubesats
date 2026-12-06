# Handoff Report — Workspace & Archive Inventory (`explorer_release_workspace_1`)

**Summary:** All 14 R1 archive targets in `/home/marques/Área de trabalho/2026.2/TCC` exist locally, total **248,904,457 bytes (237.37 MiB)**, and have **zero tracked Git files** (`git ls-files` empty on all of them), so moving them into the currently non-existent `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` (`backups_antigos/`, `pdfs_legados/`, `notas_revisao/`) is non-destructive and safe for Git history and `make check`.

---

## 1. Observation

### 1.1 Target Archive Destination Status
- Command: `ls -la "/home/marques/Área de trabalho/2026.2/_arquivo_TCC"`
- Result: `ls: não foi possível acessar '/home/marques/Área de trabalho/2026.2/_arquivo_TCC': Arquivo ou diretório inexistente`
- Listing `/home/marques/Área de trabalho/2026.2` returned 7 subdirectories: `BioEng`, `BioEng_v2`, `Disciplinas`, `Estágio`, `IC`, `TCC`, `_arquivo_IC`.

### 1.2 Inventory, Sizes, and Git Status of R1 Archive Targets

| Target Bucket in `_arquivo_TCC/` | Source Path (relative to `TCC/`) | Size (`du -sh` / exact bytes) | Item Count / Contents | `git ls-files` | `git status --short` / Ignore Rule |
|---|---|---:|---|---|---|
| `backups_antigos/` | `backups/` | `160M` / `167,513,721 B` (`159.75 MiB`) | 17 files across root + `F7_T01_pre/` (`96K`), `F7_T02_pre/` (`64K`), `F7_T03_pre/` (`9.2M`, incl. `f3_models_runs.tar.gz`) | Empty | Ignored via `.git/info/exclude:18:backups/` (not in `.gitignore`) |
| `backups_antigos/` | `monografia/.backup_pre_sync_2026-10-18.tgz` | `29M` / `29,525,296 B` (`28.16 MiB`) | 1 archive file | Empty | Ignored via `.gitignore:115:monografia/` |
| `backups_antigos/` | `Entregas-finais/02-Artigos-Cientificos/03-EAAI_backup_pre_F3.1_20261019-0502.tar.gz` | `12M` / `12,159,965 B` (`11.60 MiB`) | 1 archive file | Empty | Ignored via `.gitignore:114:Entregas-finais/` & `:81:*.tar.gz` |
| `backups_antigos/` | `Entregas-finais/02-Artigos-Cientificos/arxiv_package_aerospace_science_tech.tar.gz` | `9.7M` / `10,146,085 B` (`9.68 MiB`) | 1 archive file | Empty | Ignored via `.gitignore:114:Entregas-finais/` & `:81:*.tar.gz` |
| `backups_antigos/` | `Entregas-finais/02-Artigos-Cientificos/arxiv_package_engineering_app_ai.tar.gz` | `9.7M` / `10,144,113 B` (`9.67 MiB`) | 1 archive file | Empty | Ignored via `.gitignore:114:Entregas-finais/` & `:81:*.tar.gz` |
| `backups_antigos/` | `Entregas-finais/02-Artigos-Cientificos/arxiv_package_materials_and_design.tar.gz` | `9.7M` / `10,144,589 B` (`9.67 MiB`) | 1 archive file (note: `01-Materials-and-Design-Elsevier/` was already removed per `PENDENCIAS_FECHAMENTO.md:145`) | Empty | Ignored via `.gitignore:114:Entregas-finais/` & `:81:*.tar.gz` |
| `pdfs_legados/` | `monografia_tcc_final.pdf` | `2.4M` / `2,495,571 B` (`2.38 MiB`) | 1 PDF | Empty | Ignored via `.gitignore:112:monografia_tcc_final.pdf` |
| `pdfs_legados/` | `monografia_tcc_v8.pdf` | `6.5M` / `6,709,287 B` (`6.40 MiB`) | 1 PDF | Empty | Ignored via `.gitignore:113:monografia_tcc_v8.pdf` |
| `notas_revisao/` | `CONFERENCIA_CITACOES_AST.md` | `16K` / `13,510 B` | 1 markdown file | Empty | `??` Untracked |
| `notas_revisao/` | `CONFERENCIA_CITACOES_AST_resultado.md` | `8.0K` / `7,541 B` | 1 markdown file | Empty | `??` Untracked |
| `notas_revisao/` | `CONFERENCIA_PENDENTE.md` | `16K` / `14,730 B` | 1 markdown file | Empty | `??` Untracked |
| `notas_revisao/` | `PENDENCIAS_FECHAMENTO.md` | `12K` / `10,865 B` | 1 markdown file | Empty | `??` Untracked |
| `notas_revisao/` | `RELATORIO_NOITE.md` | `8.0K` / `7,870 B` | 1 markdown file | Empty | `??` Untracked |
| `notas_revisao/` | `RELATORIO_RODADA2.md` | `12K` / `11,314 B` | 1 markdown file | Empty | `??` Untracked |

Subtotal by destination bucket:
- `backups_antigos/`: `239,633,769 B` (`228.53 MiB`)
- `pdfs_legados/`: `9,204,858 B` (`8.78 MiB`)
- `notas_revisao/`: `65,830 B` (`0.06 MiB`)
- **Grand Total (all R1 items):** `248,904,457 B` (`237.37 MiB`)

Deep `find Entregas-finais monografia \( -name '*.tar.gz' -o -name '*.tgz' -o -name '*.zip' -o -name '*.bak' -o -name '*backup*' \)` confirmed no other backup/archive files exist inside `Entregas-finais/` or `monografia/`.

Inside `backups/`, the observed entries are:
- `artigo_I_pre_F4_20261019_1917.tar.gz` (`25M`)
- `eaai_pre_F3_Revision_20261019_1821.tar.gz` (`12M`)
- `F7_T01_pre/` (`96K`: 4 CSV/JSON files)
- `F7_T02_pre/` (`64K`: 4 JSON files)
- `F7_T03_pre/` (`9.2M`: `f3_c18_fea_bo_single_run_pre_f7.json`, `f3_models_runs.tar.gz`)
- `F7_T04_pre_artigo_I_psd_curves_fuv_v21.json` (`744K`)
- `F7_T04_pre_springer_brief.tar.gz` (`14M`)
- `F8_T01_pre_tcc.tar.gz` (`67M`)
- `springer_brief_pre_F6_20261019_2041.tar.gz` (`17M`)
- `tcc_uesc_pre_F2_20261018_2209.tar.gz` (`19M`)

### 1.3 Other Notable Local Items / Potential Clutter Surveyed (Outside R1 Move List)
- `docs/referencias/Referencial-20260928T000215Z-1-001.zip`: `149M` (`155,520,426 B`), plus `REVISAO_LITERATURA_2025_2026.md` (`20,034 B`). Ignored via `.gitignore:85:docs/referencias/`, `git ls-files` empty.
- `models/f3_c16/`: `7.4M` (120 files: 60 `.pt` + 60 `.json`), currently untracked (`?? models/f3_c16/`). Per R2, must stay locally for Zenodo zip and be added to `.gitignore`.
- `.scratch/`: `36K`; `git ls-files .scratch` shows 6 **tracked** files under `.scratch/stack-elevation/issues/01-*.md` through `06-*.md`. Note `.gitignore:88` ignores `scratch/` (without leading dot), not `.scratch/`.
- `.antigravity/`: contains 3 tracked files (`BLOCKER_T02-T04.md`, `SPEC.md`, `TICKETS.md`) and 5 untracked phase reports (`?? .antigravity/F1_REPORT.md`, `F2_REPORT.md`, `F3_REPORT.md`, `F6_REPORT.md`, `F7_REPORT.md`).
- `reports/`: contains tracked reports/metrics plus `?? reports/scan_legacy_F0_baseline.txt` (`48K`) and gitignored local logs/aux files (`pytest_final_B.log`, `pytest_final_C.log`, `pytest_noite.log`, `pytest_rodada2.log`, `apresentacao_banca_tcc.aux`, `.log`, `.out`).
- `Entregas-finais/monografia/`: empty directory (`total 8`, only `.` and `..`).

### 1.4 Sibling Layout (`IC/` and `_arquivo_IC/`)
- `/home/marques/Área de trabalho/2026.2/_arquivo_IC/` (`394M` total) has 4 thematic subdirectories:
  - `artigo1_intermediarios/` (drafts, cover letters, diffs, response docs)
  - `biblioteca_refs/` (`Biblioteca/` literature PDFs + `Plano de Projeto.pdf` + `README.md`)
  - `pastas_antigas/` (`IC - Extra/`, `IC (Elilton)/`)
  - `rascunhos_e_pareceres/` (`Parecer-Claude/`, `review/`, `Claude outputs/`, `archive/legacy_drafts/`, `WAVE7_PAPER2_CCE.md`)
- `/home/marques/Área de trabalho/2026.2/IC/` clean root contains:
  - Tracked/config/metadata: `.gitignore` (`1251 B`), `.zenodo.json` (`1071 B`), `CITATION.cff` (`932 B`), `CLAUDE.md` (`1383 B`), `Makefile` (`3534 B`), `README.md` (`15351 B`), `REPORT.md` (`46463 B`), `pyproject.toml` (`2092 B`), `requirements.txt` (`388 B`), plus `docs/`, `experiments/`, `papers/`, `results/`, `scripts/`, `src/`, `tests/`.
  - Local hidden/ignored dirs: `.antigravity/`, `.git/`, `.hypothesis/`, `.pytest_cache/`, `.ruff_cache/`, `.venv/`.
- Compared to `IC/`:
  - `TCC/` root currently holds `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `GLOSSARY.md`, `LICENSE` (MIT License, Copyright 2026 Gabriel Marques de Andrade), `Makefile`, `README.md`, `pyproject.toml`, `requirements.txt`, `run_pipeline.py`, `truth.json`, `uv.lock` — plus the 6 untracked `CONFERENCIA_*.md`/`PENDENCIAS_FECHAMENTO.md`/`RELATORIO_*.md` and 2 legacy PDFs (`monografia_tcc_final.pdf`, `monografia_tcc_v8.pdf`) slated for archival.
  - `TCC/.gitignore` (119 lines) currently lacks `backups/` (which is only in `.git/info/exclude:18`) and lacks `models/f3_c16/`. Also `TCC/` lacks `CITATION.cff` and `.zenodo.json`.

### 1.5 Dependency Check on `Makefile` and Tests
- `Makefile` (`lines 1-17`): `make check` runs `export_fuv_macros`, `export_artigo_I_artifacts`, `export_eaai_artifacts`, `export_springer_brief_artifacts`, and pytest on `tests/test_truth_json.py`, `tests/test_fuv_macros.py`, `tests/test_artigo_I_artifacts.py`, `tests/test_eaai_artifacts.py`, `tests/test_springer_brief_artifacts.py`.
- `grep_search` for `monografia_tcc_`, `arxiv_package_`, and `RELATORIO_NOITE` confirms zero runtime script/test dependencies on the R1 archival files. Specifically, `tests/test_monograph_and_synthesis.py:122-130` looks for `monografia_v5 / "monografia_tcc_final.pdf"` (and skips if `monografia_v5` does not exist), not the root `monografia_tcc_final.pdf`.

---

## 2. Logic Chain

1. **Non-destructive archival safety:** Since `git ls-files` returned empty across all 14 R1 target paths (Observation 1.2) and `Makefile`/`tests` do not consume any of them (Observation 1.5), moving them to `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` removes ~237.37 MiB of local clutter and all 6 root `??` markdown files without altering Git index/history or breaking `make check`.
2. **Destination layout alignment:** `_arquivo_TCC/` does not yet exist (Observation 1.1), so creating `backups_antigos/`, `pdfs_legados/`, and `notas_revisao/` inside `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` directly parallels `_arquivo_IC/`'s thematic separation (`artigo1_intermediarios`, `biblioteca_refs`, `pastas_antigas`, `rascunhos_e_pareceres`) while preserving `Entregas-finais/` and `monografia/` in `TCC/`.
3. **Why `.gitignore` needs `backups/`:** Currently `backups/` is only excluded locally in `.git/info/exclude:18` (Observation 1.2), so any future clone or empty `backups/` re-creation would expose it unless `backups/` is added to `.gitignore` alongside `models/f3_c16/`.
4. **Distinguishing tracked vs. untracked scratch/report artifacts:** `.scratch/stack-elevation/issues/*.md` are tracked in Git (Observation 1.3), whereas the 6 root audit `.md` files and `.antigravity/F*_REPORT.md` / `reports/scan_legacy_F0_baseline.txt` are untracked. Only the 6 root `.md` files are in R1 `notas_revisao/`; `.scratch/` must remain untouched in Git.

---

## 3. Caveats

- **Large gitignored reference bundle (`docs/referencias/Referencial-20260928T000215Z-1-001.zip`, 149M):** Not part of the R1 move list in `ORIGINAL_REQUEST.md`; already ignored via `.gitignore:85` (`docs/referencias/`). Left in place unless the orchestrator/user decides to also archive reference zips (analogous to `_arquivo_IC/biblioteca_refs/`).
- **Untracked `.antigravity/F*_REPORT.md` (5 files) and `reports/scan_legacy_F0_baseline.txt`:** Currently appear as `??` in `git status --short`. They were not listed in R1 `notas_revisao/`, so downstream Git release planning (`explorer_release_git_3` / implementation) must decide whether to commit, ignore, or archive them so `git status --porcelain` becomes empty.
- **This survey was strictly read-only:** No files were moved, created outside `explorer_release_workspace_1/`, or modified, and `make check` was not executed by this explorer.

---

## 4. Conclusion

1. Create `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/{backups_antigos,pdfs_legados,notas_revisao}` and `mv` the 14 R1 items (`248,904,457 B` / `237.37 MiB` total):
   - `backups_antigos/` ← `backups/`, `monografia/.backup_pre_sync_2026-10-18.tgz`, and the 4 `*.tar.gz` files in `Entregas-finais/02-Artigos-Cientificos/` (`03-EAAI_backup_pre_F3.1_20261019-0502.tar.gz`, `arxiv_package_aerospace_science_tech.tar.gz`, `arxiv_package_engineering_app_ai.tar.gz`, `arxiv_package_materials_and_design.tar.gz`).
   - `pdfs_legados/` ← `monografia_tcc_final.pdf`, `monografia_tcc_v8.pdf`.
   - `notas_revisao/` ← `CONFERENCIA_CITACOES_AST.md`, `CONFERENCIA_CITACOES_AST_resultado.md`, `CONFERENCIA_PENDENTE.md`, `PENDENCIAS_FECHAMENTO.md`, `RELATORIO_NOITE.md`, `RELATORIO_RODADA2.md`.
2. Keep `Entregas-finais/`, `monografia/`, `models/f3_c16/`, `docs/referencias/`, and `.scratch/` in place locally (adding `models/f3_c16/` and `backups/` to `.gitignore` in R2).
3. Coordinate with the Git release plan regarding the remaining untracked report files (`.antigravity/F*_REPORT.md` and `reports/scan_legacy_F0_baseline.txt`).

---

## 5. Verification Method

After archiving is performed, verify independently with:
1. `ls -la "/home/marques/Área de trabalho/2026.2/_arquivo_TCC/"{,backups_antigos,pdfs_legados,notas_revisao}` — confirms all 14 items arrived intact (6 entries in `backups_antigos/`, 2 PDFs in `pdfs_legados/`, 6 `.md` files in `notas_revisao/`).
2. `du -sb "/home/marques/Área de trabalho/2026.2/_arquivo_TCC"` — confirms total archived payload is `>= 248,904,457` bytes (plus directory entries).
3. `ls -la "/home/marques/Área de trabalho/2026.2/TCC/"{,backups,monografia/.backup_pre_sync_2026-10-18.tgz}` and `find Entregas-finais/02-Artigos-Cientificos -maxdepth 2 -name '*.tar.gz'` — confirms none of the 14 archived items remain in `TCC/`, while `Entregas-finais/` and `monografia/` remain in place.
4. `git status --short` — confirms zero missing/deleted tracked files (`D` status) after the moves.
5. `make check` — confirms all 4 export scripts and 28 sync tests pass cleanly after workspace cleanup.
