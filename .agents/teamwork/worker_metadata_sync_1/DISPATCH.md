# Dispatch Assignment — `worker_metadata_sync_1`

- **Role**: Milestone 2 Worker — Sync Restoration, `.gitignore`, Zenodo/Citation Metadata, & Verification
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)
- **Input Survey**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_sync_2/handoff.md`
- **Reference Templates**: `/home/marques/Área de trabalho/2026.2/IC/CITATION.cff`, `/home/marques/Área de trabalho/2026.2/IC/.zenodo.json`, `/home/marques/Área de trabalho/2026.2/IC/.gitignore`

## Objective (Milestone 2 — R2)
1. **Sync drift fix (strictly zero manuscript prose/number changes):**
   - Copy `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` to `monografia/04-figuras/tab_uncertainty_quantification.tex` (`cp` only — do NOT modify any other `.tex`, `.cls`, `.bib`, or prose/numbers).
2. **`.gitignore` hygiene:**
   - Append `models/f3_c16/` and `backups/` to `.gitignore`.
   - Confirm `git check-ignore -v models/f3_c16/ backups/` matches `.gitignore` and `git ls-files models/f3_c16` returns empty.
   - Confirm `models/surrogate_ensemble/` and `models/physics_guided_surrogate.pt` remain tracked in Git.
3. **Create `CITATION.cff` and `.zenodo.json` at repository root:**
   - Read `/home/marques/Área de trabalho/2026.2/IC/CITATION.cff`, `/home/marques/Área de trabalho/2026.2/IC/.zenodo.json`, `/home/marques/Área de trabalho/2026.2/TCC/LICENSE`, and `explorer_release_sync_2/handoff.md`.
   - Include: `license: MIT`, `version: "v3.0"` placeholder, `date-released: "2026-XX-XX"` placeholder, `doi: "10.5281/zenodo.XXXXXXX"` placeholder, `repository-code: "https://github.com/Marques-svnt/tcc-cubesats"`, authors `Gabriel Marques de Andrade` (ORCID `0009-0008-8868-5100`) and `Nila C. F. L. Medeiros`, affiliation `State University of Santa Cruz (UESC)`.
   - **CRITICAL**: ZERO mentions of funding, grants, AEB, FAPESP, CNPq, or CAPES; ZERO legacy banned numbers (`116.0`, `-12.6`, `GSFC-STD-7000A`, `Candidate 28`, `#28`, etc.).
4. **Verification:**
   - Run `make check` -> verify exit status `0` and `28 passed`.
   - Validate `CITATION.cff` (YAML) and `.zenodo.json` (JSON) programmatically, checking all required fields and zero funding/AEB mentions.
   - Run CI pre-flight checks (read-only): `.venv/bin/ruff check src tests`, `.venv/bin/ruff format --check src tests`, and `.venv/bin/pytest tests/ -q` and record exact outputs.

## Mandatory Guardrails
- **DO NOT** modify any manuscript prose or scientific numbers.
- **DO NOT** delete any file (`rm`), touch `git commit`/`git push`, or create tag `v3.0`.
- **DO NOT CHEAT.** Run every command authentically and report exact verbatim outputs.

## Reporting
Write `progress.md` and `handoff.md` in `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_metadata_sync_1/` and message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.
