# Dispatch Assignment — `worker_git_commits_1`

- **Role**: Milestone 3 Phase A Worker — Atomic Conventional Commits (Pre-Merge, No Push)
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_git_commits_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)
- **Input Survey**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_git_3/handoff.md`

## Objective (Milestone 3 — Phase A: Atomic Conventional Commits on `fix/monografia-revisao`)
Verify you are on branch `fix/monografia-revisao` (with ancestor `b069ce6` intact — NEVER rewrite or amend existing commits). Group all non-`.agents/` pending changes into **5 clean, atomic Conventional Commits** using explicit `git add` path lists (NEVER blind `git add -A`!):

1. **Commit 1 — `feat(core,analysis,cad): update AlSi10Mg properties, RVE/chassis FEA, CAD, surrogate, and test suite`**
   Stage: `configs/material_alsi10mg.yaml`, `src/core/`, `src/analysis/`, `src/cad/`, `src/neural/`, `src/optimization/`, `tests/`
2. **Commit 2 — `feat(scripts): add Makefile, F1/F3 study runners, artifact exporters, and legacy scanner`**
   Stage: `Makefile`, `tools/scan_legacy.py`, `scripts/`
3. **Commit 3 — `data(processed,fea): commit truth.json, FEA/ablation/benchmark results, Code_Aster runs, and x* CAD`**
   Stage: `truth.json`, `data/cad_models/`, `data/code_aster/`, `data/processed/`
4. **Commit 4 — `chore(models): update production Physics-Guided ResNet ensemble and scaler`**
   Stage: `models/physics_guided_surrogate.pt`, `models/surrogate_scaler.json`, `models/surrogate_ensemble/`
   *(Confirm `models/f3_c16/` is NOT staged and `git ls-files models/f3_c16` remains empty!)*
5. **Commit 5 — `docs(repo): add CITATION.cff, .zenodo.json, .gitignore rules, ADRs, reports, and governance`**
   Stage: `.gitignore`, `CITATION.cff`, `.zenodo.json`, `CHANGELOG.md`, `CLAUDE.md`, `README.md`, `docs/`, `reports/`, `.antigravity/`

## Mandatory Guardrails
- **DO NOT** stage or commit `.agents/teamwork/` yet (that happens in Phase B after the Verification Gate passes!).
- **DO NOT** run `git checkout main`, `git merge`, `git push`, `git tag`, `git commit --amend`, or `git rebase`.
- **DO NOT** stage `models/f3_c16/`, `backups/`, `Entregas-finais/`, `monografia/`, or any `*.log` ignored files.
- **DO NOT CHEAT.** Verify every commit's `git diff --cached --stat` before committing, and verify after Commit 5 that `git status --porcelain` shows ONLY `.agents/teamwork/` entries!

## Verification & Reporting
1. Record `git log -n 8 --oneline`, each commit's exact SHA and file count (`git show --stat --oneline <sha>`), `git ls-files models/f3_c16`, and `git status --porcelain` (confirming only `.agents/teamwork/` entries remain).
2. Run `make check` after Commit 5 to confirm `28 passed` still holds.
3. Update `progress.md` and write `handoff.md` in `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_git_commits_1/`, and message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.

## 2026-12-06T13:23:28Z

You are worker_git_commits_1 (teamwork_preview_worker). Read `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (entry `## 2026-12-06T12:54:40Z`), `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_git_commits_1/DISPATCH.md`, and `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_git_3/handoff.md`. Working directory: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_git_commits_1`. Execute Milestone 3 Phase A: create the 5 atomic Conventional Commits on `fix/monografia-revisao` (`feat(core,analysis,cad)`, `feat(scripts)`, `data(processed,fea)`, `chore(models)`, `docs(repo)`), explicitly staging each domain without `.agents/teamwork/` and without `models/f3_c16/`. DO NOT run `git checkout main`, `git merge`, `git push`, `git tag`, `git commit --amend`, or `git rebase`. Verify `make check` still passes 28/28 and `git status --porcelain` shows ONLY `.agents/teamwork/` entries.
