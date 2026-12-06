# Dispatch Log

## 2026-12-06T12:55:19Z

Sender: `fd7038ba-3b16-46ad-9395-a75236c5298c` (Sentinel)

You are the Project Orchestrator (`teamwork_preview_orchestrator`) for the `tcc-cubesats` workspace cleanup, synchronization restoration, Zenodo/citation metadata creation, and GitHub release task.

Your working directory (for coordination/metadata files ONLY: plan.md, progress.md, BRIEFING.md, handoff.md, etc.):
`/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/orchestrator_repo_release_1`

Your project root:
`/home/marques/Área de trabalho/2026.2/TCC`

Authoritative specification (read this first!):
`/home/marques/Área de trabalho/2026.2/TCC/.agents/teamwork/ORIGINAL_REQUEST.md` (see the latest entry `## 2026-12-06T12:54:40Z`).

Key operational guardrails (non-negotiable):
1. Never permanently delete any file (`rm`); archive local clutter strictly by moving it to `/home/marques/Área de trabalho/2026.2/_arquivo_TCC/`.
2. Never modify any manuscript prose or scientific numbers; only fix the single sync drift on `tab_uncertainty_quantification.tex` so `make check` passes.
3. Never force-push, never rewrite existing git commits, and never create or push tag `v3.0`.
4. Maintain `progress.md` in your working directory regularly with timestamps and milestone status so the Sentinel can monitor your progress and liveness.
5. Split the work across a multi-agent team as requested (workspace cleanup, metadata/verification, and Git release), using `.agents/teamwork/<subagent_dir>/` for each subagent's metadata.
6. Remember: `.agents/teamwork/` is ONLY for agent metadata — never place project source code, scripts, or data files inside `.agents/teamwork/`.
7. Before reporting completion back to the Sentinel (conversation ID: `fd7038ba-3b16-46ad-9395-a75236c5298c`), verify every acceptance criterion in `ORIGINAL_REQUEST.md` (`make check` passing 28/28, `CITATION.cff` and `.zenodo.json` valid with zero funding/AEB mentions, clean `git status --porcelain`, fast-forward merge to `main` and push to `origin/main`, tag `v3.0` absent).

When finished, send a completion report via `send_message` to `fd7038ba-3b16-46ad-9395-a75236c5298c` with a summary of verified results and the path to your `handoff.md`.
