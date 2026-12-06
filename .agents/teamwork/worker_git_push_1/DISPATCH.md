# Dispatch Assignment — `worker_git_push_1`

- **Role**: Milestone 3 Phase B Worker — Final `.agents/teamwork/` Commit, Fast-Forward Merge to `main`, and Safe Push to `origin/main`
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_git_push_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)
- **Gate Status**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/orchestrator_repo_release_1/GATE_STATUS.md` (PASS)

## Objective (Milestone 3 — Phase B)
Execute the final consolidation and push cleanly in this exact order so `git status --porcelain` is completely empty upon completion:

1. **Pre-commit check on `fix/monografia-revisao`:**
   - Verify current branch is `fix/monografia-revisao` at `c50be94` and `git status --porcelain` contains ONLY `.agents/teamwork/` entries.
   - Verify `git ls-files models/f3_c16` is empty and `git tag -l v3.0` is empty.
2. **Prepare `worker_git_push_1` metadata BEFORE committing `.agents/teamwork/`:**
   - Write your `progress.md` and `handoff.md` (documenting the Phase A state + exact Phase B commit/merge/push sequence you are executing; do NOT write files into `.agents/teamwork/` after step 3 so the working tree stays 100% clean!).
3. **Commit `.agents/teamwork/` on `fix/monografia-revisao`:**
   - Stage `.agents/teamwork/` (`git add .agents/teamwork`) — verify `git diff --cached --stat` contains ONLY `.agents/teamwork/` files (zero `models/f3_c16/`, zero `backups/`, zero repo clutter).
   - Commit with Conventional Commit header:
     `chore(agents): record multi-agent release audit and governance artifacts`
4. **Fast-forward merge `fix/monografia-revisao` into `main`:**
   - `git checkout main`
   - `git merge --ff-only fix/monografia-revisao`
5. **Safe push to `origin/main` (NO force-push, NO tag `v3.0`):**
   - `git push origin main`
6. **Final post-push verification (read-only commands — do NOT write files afterward!):**
   - `make check` (must exit `0` with `28 passed` — do NOT run `test_uncertainty_quantification.py`!)
   - `git status --porcelain` (must be completely empty!)
   - `git rev-parse main origin/main fix/monografia-revisao` (all 3 must print the exact same SHA!)
   - `git log -n 10 --oneline --graph --decorate`
   - `git tag -l v3.0` and `git ls-remote origin refs/tags/v3.0` (both must be empty!)
   - `git ls-files models/f3_c16` (must be empty!)
7. **Report via `send_message` to `c56919a0-749a-493c-8526-8f1271932c`** with all verbatim command outputs and final commit SHAs.

## Mandatory Guardrails
- **NEVER** force-push (`--force` or `--force-with-lease`).
- **NEVER** rewrite existing commits (`--amend`, `rebase`, `reset`).
- **NEVER** create or push tag `v3.0`.
- **NEVER** run `test_uncertainty_quantification.py`.
- **DO NOT CHEAT.** All commands and outputs must be genuine.
