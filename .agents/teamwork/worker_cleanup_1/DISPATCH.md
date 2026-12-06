# Dispatch Assignment — `worker_cleanup_1`

- **Role**: Milestone 1 Worker — Non-Destructive Workspace Archiving
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_cleanup_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z` first!)
- **Input Survey**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_workspace_1/handoff.md`

## Objective (Milestone 1 — R1)
Move all 14 local-only clutter items (`248,904,457` bytes / `237.37 MiB`) out of `/home/marques/Área de trabalho/2026.2/TCC` into `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` strictly via `mv` (NEVER `rm`):
1. Create directories:
   - `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/backups_antigos/`
   - `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/pdfs_legados/`
   - `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/notas_revisao/`
2. Move to `backups_antigos/`:
   - `backups` (the entire directory, `160M`, 17 files)
   - `monografia/.backup_pre_sync_2026-10-18.tgz`
   - `Entregas-finais/02-Artigos-Cientificos/03-EAAI_backup_pre_F3.1_20261019-0502.tar.gz`
   - `Entregas-finais/02-Artigos-Cientificos/arxiv_package_aerospace_science_tech.tar.gz`
   - `Entregas-finais/02-Artigos-Cientificos/arxiv_package_engineering_app_ai.tar.gz`
   - `Entregas-finais/02-Artigos-Cientificos/arxiv_package_materials_and_design.tar.gz`
   *(Note: for `monografia/.backup_pre_sync_2026-10-18.tgz`, if you rename or keep leading dot, make sure `ls -la` sees it and preserve filename `.backup_pre_sync_2026-10-18.tgz`.)*
3. Move to `pdfs_legados/`:
   - `monografia_tcc_final.pdf`
   - `monografia_tcc_v8.pdf`
4. Move to `notas_revisao/`:
   - `CONFERENCIA_CITACOES_AST.md`
   - `CONFERENCIA_CITACOES_AST_resultado.md`
   - `CONFERENCIA_PENDENTE.md`
   - `PENDENCIAS_FECHAMENTO.md`
   - `RELATORIO_NOITE.md`
   - `RELATORIO_RODADA2.md`

## Mandatory Guardrails
- **NEVER permanently delete any file (`rm`).** Use `mv` only.
- **DO NOT** move `Entregas-finais/` (except the 4 `.tar.gz` files above), `monografia/` (except `.backup_pre_sync_2026-10-18.tgz`), `models/f3_c16/`, `docs/referencias/`, `.scratch/`, `.antigravity/`, or `reports/scan_legacy_F0_baseline.txt`.
- **DO NOT** modify any manuscript prose, scientific numbers, `.gitignore`, or Git commits.
- **DO NOT CHEAT.** All operations and verifications must be genuine.

## Verification & Reporting
1. Verify all 14 items exist in `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/` with `du -sb >= 248904457`.
2. Verify none of the 14 items remain in `/home/marques/Área de trabalho/2026.2/TCC`.
3. Verify `Entregas-finais/` and `monografia/` remain intact locally.
4. Verify `git status --short` shows zero deleted (`D`) tracked files.
5. Update `progress.md` and write `handoff.md` in `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/worker_cleanup_1/`, then message `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.
