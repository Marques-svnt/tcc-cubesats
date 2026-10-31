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

## Item C — limite de fadiga de 75 MPa (PENDENTE; nenhum texto alterado)

Origem no repositório: `configs/material_alsi10mg.yaml`, commit `94a7849` (2026-10-03, Gabriel Marques de Andrade, "setup … project architecture"), linha `fatigue_strength_limit_mpa: 75.0  # At 10^7 cycles, R = -1`. O cabeçalho do arquivo cita "MMPDS-14, Roberts (2018), Zhong et al. (2023)" para o arquivo inteiro, sem ligar nenhuma delas a este valor. `git log -S"75"` só acha esse commit; `docs/`, `.antigravity/`, ADRs e notas de commit não registram fonte. Origem do valor: **não documentada**.
Strauß & Löwisch (2024), DOI 10.1007/s40964-024-00577-1: texto completo **não acessado** (Springer redireciona ao login; Unpaywall só lista a mesma URL). Confirmado só pelo Crossref: título "Prediction of fatigue lifetime and fatigue limit of aluminum parts produced by PBF-LB/M using a statistical defect distribution", Progress in Additive Manufacturing 9(5):1299–1308, 2024, AlSi10Mg, PBF-LB/M. O resumo fala de modelo de Murakami/El Haddad e distribuição de tamanho de defeitos; **não** confirma ensaio axial a R = −1, corpos usinados, 115/136/44 MPa. Por isso a frase "valor de projeto conservador, abaixo de 115–136 MPa [Strauß & Löwisch]" não foi aplicada na monografia nem no TCC. Atenção: `submission_ast/main.tex` já traz essa frase e a referência (PENDENCIAS.md, item 2); não foi tocado.
`truth.json`: `F1_C21_memorial/fatigue_stress_ratio/limits_mpa/endurance_1e7_machined` = 75 (não alterado).

## Item D — Morris et al., SPIE 2024

Arquivos: `04-Monografia-SpringerBriefs/references.bib`, `02-Aerospace-Science-and-Technology-Elsevier/references.bib` (`submission_ast/references.bib` já estava certo).
`author = {Morris, Katherine and Atkins and Chahid, …}` → `{Morris, Katherine and Atkins, C. and Chahid, …}`. `pages = {1310057}` mantido, como pedido.
Crossref (10.1117/12.3020198, HTTP 200): primeiro autor "Katherine Morris"; "Atkins" só com sobrenome; sem número de artigo, apenas `page: 193`; sem volume. Página do SPIE abre (HTTP 200), mas o texto não pôde ser lido. O número de artigo 1310057 não pôde ser confirmado por mim.

## Item E — painel sólido equivalente (0,625 mm)

Origem: criado nesta sessão por `scripts/run_f1_equivalent_solid_panel.py` → `data/processed/f1_equivalent_solid_panel.json` → `truth.json["F1_equivalent_solid_panel"]` (não está em `F1_baselines`) → macros `sbEqSolid*` / `fuvEqSolid*`.
Critério: primeira frequência natural do chassi completo (malha 16×32, trilhos e frames inalterados, painéis de AlSi10Mg isotrópico maciço), igualada à de x* com o mesmo apoio; espessura achada por `brentq` em [0,2; 1,6] mm, xtol 1e-3, resolvendo o solver `solve_chassis` a cada passo. Pés engastados: alvo 644,099 Hz → t = 0,6254 mm, massa 0,19310 kg contra 0,16719 kg do x* = **+15,50%** (a macro arredondava para +16; agora é +15,5). Guias rígidas: alvo 859,326 Hz → t = 0,8295 mm, 0,21263 kg, +27,2%.
Não coincide com os cálculos do autor (0,73 mm engastado; ~0,85 mm guiado; 0,775 mm por rigidez de flexão): a diferença com f1 engastado (0,625 vs 0,73 mm) não foi resolvida. O valor aparece impresso na monografia (§4.8, Tab. 7.1) e só em macros do TCC; **não** está no Artigo 1 nem em `export_artigo_I_artifacts`.

## Item F — rodapé dos artigos

`\myfooter[L]{Manuscript in preparation}` após `\journal{…}` em `02-…-AST/main.tex`, `02-…-AST/submission_ast/main.tex` e `03-…-EAAI/main.tex` ("Preprint submitted to …" → "Manuscript in preparation"). `02-…-AST/references.bib`: nota da ref. do Artigo 2, "Submitted (companion paper)" → "In preparation (companion manuscript)".

## Item G — agradecimentos (PERGUNTA AO AUTOR; nada alterado)

"The authors acknowledge institutional support from … UESC … DEC": `02-…-AST/main.tex:360`, `submission_ast/main.tex:369`, `03-…-EAAI/main.tex:375`; monografia `frontmatter/acknowledgement.tex` ("gratefully acknowledges the institutional support of … UESC … DEC"). `submission_ast/main.tex` já traz a declaração "did not receive any specific grant". O TCC não inclui agradecimentos (`Main.tex:27` comentado).

## Item G — resolvido (autor: remover)

Removido "institutional support from UESC/DEC" e usada a declaração "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.":
- `04-Monografia-SpringerBriefs/frontmatter/acknowledgement.tex`: frase de apoio institucional trocada pela declaração; agradecimento à orientadora e aos softwares mantido.
- `02-…-AST/main.tex` e `03-…-EAAI/main.tex`: seção "Acknowledgments" → "Funding" com a declaração.
- `02-…-AST/submission_ast/main.tex`: seção "Acknowledgments" removida (a seção "Funding" com a declaração já existia).
- TCC: sem seção de agradecimentos incluída (`Main.tex:27`); nada a alterar.
