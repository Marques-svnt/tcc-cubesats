# Dispatch Assignment — `reviewer_release_1`

- **Role**: Independent Gate Reviewer 1 (Workspace Cleanup, Sync Restoration & Citation/Zenodo Metadata)
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/reviewer_release_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)
- **Worker Handoffs to Review**:
  - `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_cleanup_1/handoff.md`
  - `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1/handoff.md`
- **Reference Templates**: `/home/marques/Área de trabalho/2026.2/IC/CITATION.cff`, `/home/marques/Área de trabalho/2026.2/IC/.zenodo.json`

## Objective
Independently verify Milestones 1 & 2 against every acceptance criterion in `ORIGINAL_REQUEST.md`:
1. Confirm `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/{backups_antigos,pdfs_legados,notas_revisao}/` contains all 14 moved items (`>= 248,904,457` B), none remain in `TCC/`, and `Entregas-finais/` + `monografia/` remain intact locally.
2. Confirm `tab_uncertainty_quantification.tex` matches between `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/` and `monografia/04-figuras/`, and zero manuscript prose or scientific numbers were modified anywhere.
3. Review `.gitignore`, `CITATION.cff`, and `.zenodo.json` in full against `../IC/` templates, `LICENSE` (`MIT`), `Marques-svnt/tcc-cubesats`, authors Gabriel Marques de Andrade (`0009-0008-8868-5100`) & Nila C. F. L. Medeiros (UESC), `v3.0`/DOI placeholders, ZERO funding/AEB mentions, and ZERO banned legacy numbers (`116.0`, `-12.6`, `GSFC-STD-7000A`, `Candidate 28`, `#28`, etc.).
4. Run `make check` (do NOT run `test_uncertainty_quantification.py`, as it mutates `reports/uncertainty_quantification_flight_report.*` and clobbers `monografia/04-figuras/tab_uncertainty_quantification.tex`).
5. **Do NOT modify any repository source/manuscript/metadata files** (read-only review + running `make check`).
6. Write `progress.md` and `handoff.md` in your working directory with explicit verdict **`APPROVE`** or **`REQUEST_CHANGES`**, and message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.

## 2026-12-06T13:27:39Z

You are reviewer_release_1 (teamwork_preview_reviewer). Read `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (entry `## 2026-12-06T12:54:40Z`), `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/reviewer_release_1/DISPATCH.md`, `worker_cleanup_1/handoff.md`, and `worker_metadata_sync_1/handoff.md`. Working directory: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/reviewer_release_1`. Independently review M1 & M2 (archive completeness, zero deletions, `Entregas-finais/` & `monografia/` intact, `tab_uncertainty_quantification.tex` sync, zero prose/number edits, `.gitignore`, `CITATION.cff` & `.zenodo.json` schema/MIT/authors/zero funding or AEB). To avoid parallel `make exports` write races with challenger_release_1, run the read-only 28-test check `.venv/bin/pytest tests/test_truth_json.py tests/test_fuv_macros.py tests/test_artigo_I_artifacts.py tests/test_eaai_artifacts.py tests/test_springer_brief_artifacts.py -q` (and do NOT run `test_uncertainty_quantification.py`). Write `progress.md` and `handoff.md` with explicit verdict `APPROVE` or `REQUEST_CHANGES`, and message `c56919a0-749a-493c-8526-8f127191932c` via `send_message`.
