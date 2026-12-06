# Dispatch Assignment — Milestone 1 (`sub_orch_cleanup_1`)

- **Role**: Sub-orchestrator for Milestone 1 (Workspace Cleanup via Non-Destructive Archiving)
- **Parent Orchestrator**: `c56919a0-749a-493c-8526-8f1271932c` (`orchestrator_repo_release_1`)
- **Working Directory**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/sub_orch_cleanup_1`
- **Project Root**: `/home/marques/Área de trabalho/2026.2/TCC`
- **Authoritative Request**: `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (read entry `## 2026-12-06T12:54:40Z`!)
- **Input Artifacts**:
  - `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/orchestrator_repo_release_1/PROJECT_RELEASE.md`
  - `/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/explorer_release_workspace_1/handoff.md`

## Scope (Milestone 1)
Move all 14 R1 local clutter items (`248,904,457 B` / `237.37 MiB`, verified 0 tracked git files) out of `/home/marques/Área de trabalho/2026.2/TCC` into `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/`:
- `backups_antigos/`: `backups/`, `monografia/.backup_pre_sync_2026-10-18.tgz`, `Entregas-finais/02-Artigos-Cientificos/03-EAAI_backup_pre_F3.1_20261019-0502.tar.gz`, `Entregas-finais/02-Artigos-Cientificos/arxiv_package_aerospace_science_tech.tar.gz`, `Entregas-finais/02-Artigos-Cientificos/arxiv_package_engineering_app_ai.tar.gz`, `Entregas-finais/02-Artigos-Cientificos/arxiv_package_materials_and_design.tar.gz`.
- `pdfs_legados/`: `monografia_tcc_final.pdf`, `monografia_tcc_v8.pdf`.
- `notas_revisao/`: `CONFERENCIA_CITACOES_AST.md`, `CONFERENCIA_CITACOES_AST_resultado.md`, `CONFERENCIA_PENDENTE.md`, `PENDENCIAS_FECHAMENTO.md`, `RELATORIO_NOITE.md`, `RELATORIO_RODADA2.md`.

## Guardrails (Non-Negotiable)
1. **NEVER permanently delete (`rm`) any file** — move strictly via `mv` (or equivalent non-destructive rename).
2. Keep `Entregas-finais/`, `monografia/`, `models/f3_c16/`, `docs/referencias/`, `.scratch/`, `.antigravity/`, and `reports/scan_legacy_F0_baseline.txt` in place locally.
3. Do NOT modify any manuscript prose, scientific numbers, `.gitignore`, or git commits (handled in M2/M3).
4. `.agents/teamwork/` holds ONLY agent metadata; each subagent you spawn gets its own `.agents/teamwork/<dir>/`.
5. Run the full verification gate (Worker + Reviewer + Challenger + Forensic Auditor), record verdicts in `GATE_STATUS.md`, write `handoff.md` in your working directory, and report completion to `c56919a0-749a-493c-8526-8f1271932c` via `send_message`.
