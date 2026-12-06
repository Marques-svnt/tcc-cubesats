# Dispatch Assignment

- **Role**: Survey Explorer — Workspace & Archive Inventory
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f127191932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_workspace_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)

## Objective
Read-only survey of the workspace clutter to be archived to `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` and the sibling layout `/home/marques/Área de trabalho/2026.2/_arquivo_IC/`.
1. Inspect `/home/marques/Área de trabalho/2026.2/TCC` root and subdirectories (`backups/`, `monografia/.backup_pre_sync_2026-10-18.tgz`, `Entregas-finais/02-Artigos-Cientificos/**/*.tar.gz`, `monografia_tcc_final.pdf`, `monografia_tcc_v8.pdf`, the 6 root audit/session `.md` files, and any other local clutter or large archives).
2. Inspect `/home/marques/Área de trabalho/2026.2/_arquivo_IC/` and `/home/marques/Área de trabalho/2026.2/IC/` directory structure.
3. Check if `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` already exists and check disk sizes (`du -sh`) of each item to be moved.
4. Check if any tracked files in git overlap with the items to be archived (`git ls-files` on those paths).
5. Write your structured report to `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_workspace_1/handoff.md` and notify parent via `send_message`.
