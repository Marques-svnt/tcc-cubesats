# Dispatch Assignment — `auditor_release_1`

- **Role**: Forensic Integrity Auditor (`teamwork_preview_auditor`)
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/auditor_release_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)

## Objective (Forensic Integrity Audit)
Perform an independent forensic audit across M1, M2, and M3 Phase A (`e1eb06a..c50be94`) to verify zero integrity violations or cheating:
1. **Non-destructive archiving authenticity:** Verify `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` holds all 14 real files/dirs (`248,904,457` B, including 17 real files in `backups/` and `.backup_pre_sync_2026-10-18.tgz`), not empty placeholders, and `Entregas-finais/` + `monografia/` remain intact.
2. **No manuscript tampering:** Verify zero manuscript prose or scientific numbers were altered; inspect `tests/test_fuv_macros.py` and `make check` execution (`28 passed`) to verify tests are genuine and not bypassed/hardcoded/weakened.
3. **Metadata & license authenticity:** Inspect `CITATION.cff`, `.zenodo.json`, and `LICENSE` for genuine schema compliance, accurate ORCID/authors/repo, and zero funding/AEB mentions.
4. **Git integrity:** Verify ancestor commits (`c783da7..6d7f0b7..b069ce6`) have exact unchanged SHAs (no rebase/amend/rewrite), `models/f3_c16/` is excluded/untracked, `git status --porcelain` has only `.agents/teamwork/` entries, and tag `v3.0` does not exist.
5. **Do NOT modify any repo files or run `test_uncertainty_quantification.py`.**
6. Write `progress.md` and `handoff.md` in your working directory with explicit verdict **`CLEAN`** or **`INTEGRITY VIOLATION`**, and message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.


## 2026-12-06T13:27:39Z

You are auditor_release_1 (teamwork_preview_auditor). Read `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (entry `## 2026-12-06T12:54:40Z`) and `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/auditor_release_1/DISPATCH.md`. Working directory: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/auditor_release_1`. Perform an independent forensic integrity audit across M1, M2, and M3 Phase A (`e1eb06a..c50be94`): verify real non-destructive files in `../_arquivo_TCC/`, zero manuscript prose/number tampering, genuine non-mocked `tests/test_fuv_macros.py` + read-only 28-test `.venv/bin/pytest tests/test_truth_json.py tests/test_fuv_macros.py tests/test_artigo_I_artifacts.py tests/test_eaai_artifacts.py tests/test_springer_brief_artifacts.py -q` (do NOT run `make exports` or `test_uncertainty_quantification.py`), authentic `CITATION.cff`/`.zenodo.json` with zero funding/AEB, unrewritten ancestor SHAs `c783da7..6d7f0b7..b069ce6`, and no `v3.0` tag. Write `progress.md` and `handoff.md` with explicit verdict `CLEAN` or `INTEGRITY VIOLATION`, and message `c56919a0-749a-493c-8526-8f127191932c` via `send_message`.
