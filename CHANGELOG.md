# CHANGELOG — revisão da monografia e dos artigos

Branch `fix/monografia-revisao`. `Entregas-finais/` está no `.gitignore` e os scripts de F1–F3 não estão versionados:
os commits desta branch carregam só este arquivo; as mudanças em si estão na árvore de trabalho. Base: `truth.json` (FUV v3.0, commit `6d7f0b7`).

## Item A — submissões inexistentes (monografia)

Arquivos em `Entregas-finais/04-Monografia-SpringerBriefs/`. Chave do `truth.json`: n/a (texto).

| Arquivo / seção | Antes | Depois |
|---|---|---|
| `frontmatter/ethics.tex`, "Competing Interests and Use of Prior Work" | "one in preparation for *Aerospace Science and Technology* \cite{andrade2026ast} and one for *Engineering Applications of Artificial Intelligence* \cite{andrade2026eaai}" (antes desta rodada: "one submitted to … and one to …") | "Two companion journal manuscripts in preparation report parts of the same study and are co-authored with the supervisor." (sem `\cite`) |
| `frontmatter/ethics.tex`, "Relation to the Companion Manuscripts" | "are reported in the companion manuscripts … the companion manuscripts are cited wherever their results are used" | "will be reported in the two manuscripts in preparation … The manuscripts are unpublished, so they are not cited; …" |
| `frontmatter/preface.tex`, "Note on Related Journal Publications" | "reported in two companion journal manuscripts … The first \cite{andrade2026ast} covers … The second \cite{andrade2026eaai} covers …" | "being prepared for two companion journal manuscripts … (unpublished results, not cited here) … The first covers … The second covers …"; divisão de escopo preservada |
| `references.bib` | entradas `andrade2026ast` e `andrade2026eaai` ("Submitted (companion paper)") | removidas (124 → 122 entradas); a numeração do BibTeX se ajusta pela ordem de aparição |

Varredura por `[1]`, `[2]`, `companion`, `submitted`, `submetid`, `andrade2026`: nenhuma citação órfã.

## Item B — f1 antigo (monografia)

`sbClusterMin/Max` (macros 859.33 / 859.47) e a Fig. 5.3 já foram corrigidos na rodada anterior (chaves `F1_chassis_C01_C08_C12/c01/cases/rve96_jitter_eps1e-05/frequencies_hz`, `x_star`). Varredura em `.tex`, `.bib`, figuras (texto dos PDFs) e macros por `866`, `868.7`, `0.16%`, `v21`, `v2_history`:
sobra apenas `868.8 Hz` na Tab. 5.3 (rodada de otimização "230 samples, 16x32, ensemble of 10", FEA no seu próprio projeto selecionado: valor histórico legítimo, rotulado, chave `surrogate_bias_rounds`) e as macros não impressas `fuvXsFoneVtwo`/`fuvBiasDFea`.
