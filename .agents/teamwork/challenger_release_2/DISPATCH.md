# Dispatch Assignment — `challenger_release_2`

- **Role**: Empirical Gate Challenger 2 (Metadata Compliance, `.gitignore` & Git Ancestry Verification)
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/challenger_release_2`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)

## Objective
Adversarially test and empirically verify metadata, `.gitignore`, and Git branch/remote invariants (strictly read-only):
1. Write/run an inline `.venv/bin/python -c "..."` check (do NOT write scripts inside `.agents/teamwork/` or repo) validating `CITATION.cff` (YAML) and `.zenodo.json` (JSON): required fields, `MIT` license, Gabriel Marques de Andrade (`0009-0008-8868-5100`), Nila C. F. L. Medeiros, `State University of Santa Cruz (UESC)`, `https://github.com/Marques-svnt/tcc-cubesats`, `v3.0`/DOI placeholders, ZERO funding/AEB/FAPESP/CNPq/CAPES mentions, and ZERO banned legacy terms (`116.0`, `-12.6`, `GSFC-STD-7000A`, `Candidate 28`, `#28`).
2. Verify `git check-ignore -v models/f3_c16/ backups/` matches `.gitignore`, `git ls-files models/f3_c16` is empty, and `models/surrogate_ensemble/` + `models/physics_guided_surrogate.pt` are tracked.
3. Verify `git status --porcelain` contains ONLY `.agents/teamwork/` entries, `git merge-base --is-ancestor origin/main main` and `git merge-base --is-ancestor main fix/monografia-revisao` both exit `0`, `git rev-list --count origin/main..b069ce6` == 9 and `b069ce6..HEAD` == 5, and `git tag -l v3.0` + `git ls-remote origin refs/tags/v3.0` are empty.
4. Verify no committed file in `e1eb06a..c50be94` exceeds GitHub/pre-commit size limits (`>15MB`).
5. Write `progress.md` and `handoff.md` in your working directory with explicit verdict **`APPROVE`** or **`REJECT`**, and message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.


## 2026-12-06T13:27:39Z

You are challenger_release_2 (teamwork_preview_challenger). Read `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (entry `## 2026-12-06T12:54:40Z`) and `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/challenger_release_2/DISPATCH.md`. Working directory: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/challenger_release_2`. Empirically validate `CITATION.cff` (YAML) & `.zenodo.json` (JSON) fields/license/ORCID/repo/zero funding/AEB/banned terms, `git check-ignore -v models/f3_c16/ backups/`, `git ls-files models/f3_c16`, `git merge-base --is-ancestor`, `git status --porcelain` (only `.agents/teamwork/`), `git tag -l v3.0`, `git ls-remote origin refs/tags/v3.0`, and file sizes (<15MB) in `e1eb06a..c50be94`. Write `progress.md` and `handoff.md` with explicit verdict `APPROVE` or `REJECT`, and message `c56919a0-749a-493c-8526-8f127191932c` via `send_message`.
