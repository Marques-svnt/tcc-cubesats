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

## Item E — verificado (não é alucinação; critério e número reproduzidos)

Re-resolvi o chassi completo (mesmo `solve_chassis`, malha 16×32, painel maciço de AlSi10Mg) nas espessuras do autor, sem passar pelo `brentq`:

| Apoio | t (mm) | f1 (Hz) | alvo x* (Hz) | massa (kg) |
|---|---|---|---|---|
| engastado | 0,625 | 643,8 | 644,1 | 0,19307 (+15,5% sobre 0,16719) |
| engastado | 0,73 | 735,1 | 644,1 | 0,20311 |
| engastado | 0,775 | 771,8 | 644,1 | 0,20741 |
| guiado | 0,83 | 859,8 | 859,3 | 0,21267 |
| guiado | 0,85 | 878,9 | 859,3 | 0,21459 |

Os valores 0,73 mm (engastado) e ~0,85 mm (guiado) do autor dão f1 14% e 2% acima do alvo neste modelo; a diferença ficou sem explicação (cálculo do autor não disponível). A massa é linear na espessura (0,0956 kg/mm), coerente com o +15,5%. Teste: `tests/test_f1_calculations.py::test_equivalent_solid_panel_…`. Chave: `truth.json["F1_equivalent_solid_panel"]`. Nenhuma correção de número foi necessária.

## Item C — resolvido com o PDF (Strauß & Löwisch 2024, lido nas pp. 1–8)

Confirmado no texto: AlSi10Mg, PBF-LB/M (SLM 125), construção vertical, corpos usinados, tração-compressão a R = −1, runout 10⁷ ciclos, 35 Hz. Limite a R = −1 (Fig. 3): 115,1 MPa de amplitude nominal; tensão residual de +44 MPa na direção de construção atua como tensão média; limite equivalente sem tensão residual 136,3 MPa (Fig. 5–6, Tab. 3). Tratamento térmico: não consta na Tab. 1 nem nas pp. 1–8 (as pp. 9–10 não foram lidas).
Aplicado (75 MPa mantido; "valor de projeto do arquivo de dados do material, não medida do projeto, conservador frente a 115 MPa incl. +44 MPa de tensão residual e 136 MPa sem ela"):
- Monografia: `chapters/06_flight_qualification.tex` §6.5; `references.bib` (+`strauss2024`); tabela de material, coluna de fonte "literature" → "design value" (`export_springer_brief_artifacts.py`).
- TCC: `02-elementos-textuais/cap4-metodologia.tex` (citação autor-data, como no resto do TCC) e `referencias.tex`.
- Artigo 1 original: `main.tex` (§fadiga) e `references.bib`. `submission_ast` já tinha a frase; conferida contra o PDF, está correta.

Decisão do autor (item E): manter o resultado do FEA (0,625 mm engastado, +15,5%; 0,830 mm guiado, +27,2%). O cálculo próprio do autor (0,73 mm / ~0,85 mm) não será comparado; nenhuma alteração de texto.

## Rodada de fechamento (31/10/2026, ordens do autor)

Chaves novas do `truth.json`: `F1_fatigue_limit_sensitivity` (script `scripts/run_f1_fatigue_limit_sensitivity.py`, artefato `data/processed/f1_fatigue_limit_sensitivity.json`; mapeada em `scripts/build_truth_json.py`). O `truth.json` foi atualizado só nessa chave; os demais valores não mudaram. Valores de entrada (com `source` no JSON): EOS M 290 | 30 µm, status 01/2022 (limite inferior típico 110 MPa; σy 230; σu 310 T6 / 450 e 460 como fabricado) e Strauß & Löwisch 2024 (115, 116,9, 136,3 MPa; m = 0,4872; +44 MPa). A amplitude nominal de 10% (95,5 MPa) é calculada no script (Eq. 5, σm = 0). Base de 75 MPa, σu = 340 MPa e margens-base inalteradas.

| Arquivo / seção | Antes | Depois | Chave |
|---|---|---|---|
| Livro `chapters/06_flight_qualification.tex` §6.5 | "design value of the project's material data file … 115 / 136 MPa" | 75 MPa "assumed design value", abaixo de 110 MPa (EOS) e de 136/117 MPa equivalentes (Strauß), amplitudes nominais 115/95 MPa; sensibilidade com 95 MPa (margem guiada +1,63 → +2,34; engastado segue negativo) e com σu = 310/460 MPa; nota sobre o limite de Murakami a 129 µm (140 MPa) | `F1_fatigue_limit_sensitivity` |
| Livro `chapters/03_dfam_alsi10mg.tex`, `01`, `07`; tabela de material (`export_springer_brief_artifacts.py`) | "literature values" | σy: EOS, como fabricado, vertical; σu: representativo entre T6 e como fabricado; E, ν, ρ, HV, Basquin: valores assumidos; legenda sem "stress-relieved" | `material` |
| TCC `cap3`, `cap4`, `cap5`; `referencias.tex` | "valor da literatura", "arquivo de dados do material" | mesma redação; entrada `eos2022` (ABNT) | idem |
| AST `submission_ast/main.tex`; `references.bib` | "material data file of this study" | mesma redação; entrada `eos2022`; Basquin "assumed" | idem |
| Livro cap. 7 (limitações) | — | + Formulação B só no banco; sem sensibilidade global; rota surrogate do C18 usa a receita com prior; imprimibilidade dos quadros superiores não verificada | n/a |
| TCC `apendices.tex` | — | imprimibilidade dos quadros superiores não verificada | n/a |
| Livro cap. 5 e tabela do benchmark | "10 seeds (10 planned)" | "10 seeds" | `F3_C18_fea_bo` |
| EAAI `main.tex` | "(10 planned)", "so far", "seeds completed at the time of writing" | todas as 10 sementes; rota surrogate com a receita de produção | `F3_C18_fea_bo` |
| AST: pasta | duas versões (`main.tex` 3p com margens e `submission_ast/`) | `submission_ast/` é a oficial (11 pt, margens padrão, 34 p.); a outra foi movida para `_archived_3p_main/`; `export_artigo_I_artifacts.py` e `test_artigo_I_artifacts.py` apontam para ela | n/a |
| AST introdução, discussão, conclusões | — | cortes de redundância para ficar com 34 páginas (parágrafo de roteiro, três frases, parágrafo de contribuições da conclusão) | n/a |
| `references.bib` do livro | Read 2015: p. 746–752, autor Raja; 123 entradas | p. 417–424, autor Essa (Crossref); `morris2024` com `note = {Article 1310057}`; 9 entradas não citadas removidas (`roache1998`, `ishibuchi2015`, `shahriari2016`, `kuleshov2018`, `bastek2022`, `persia2025`, `ezemba2026`, `frey2025`, `zhang2025mipinn`) | n/a |
| TCC `referencias.tex` | Read 2015: p. 746–752 | p. 417–424 | n/a |
| AST `references.bib` | `morris2024` com `pages = {1310057}`; volumes `1--4`, `69--70` | `note = {Article 1310057}`; volumes com hífen simples. Read 2015 já estava correto (417–424) | n/a |
| EAAI `references.bib` | 104 entradas (43 não citadas, 10 com DOI/título incorretos) | 61 citadas | n/a |
| TCC `cap2-objetivos.tex` | Tabela 1 sozinha na página seguinte | `[!htb]` e `\footnotesize`: a tabela fica com a seção 2.3 (TCC 61 p.) | n/a |
| `Makefile` | — | `make check`: exportadores + testes de sincronização | n/a |
| `tests/test_springer_brief_artifacts.py` | exigia `\cite{andrade2026ast/eaai}` no prefácio | exige ausência dessas citações e de "submitted" | n/a |

### Bloch–Floquet: convergência de malha (1/11/2026)

Decisão tomada sem o autor (ele pediu para seguir automaticamente): regerar com a malha convergida, como a ordem recomendava. Para reverter, copie `data/processed/artigo_I_bloch_x0_mesh8.json` sobre `artigo_I_bloch_x0.json`, restaure `dispersion_canonical_mesh8` em `frente_a_engineering_checks.json` como `dispersion_canonical`, atualize `bloch_x0` no `truth.json` e rode `make check`.

Chave nova: `F1_bloch_mesh_convergence` (script `scripts/run_bloch_mesh_convergence.py`, aplicado por `scripts/apply_bloch_convergence.py`). Malha de 192 elementos não coube em 18 GB de RAM (encerrada pelo limite; sem limite, travou o notebook); a malha adotada é a de 128 elementos, comparada com 96. `bloch_x0` foi atualizado só nessa chave.

| Grandeza (x0) | Malha 8 (publicada) | Malha 48 | Malha 96 | Malha 128 (adotada) |
|---|---|---|---|---|
| 1.º ramo óptico, início (kHz) | 128 | 42,7 | 40,4 | 39,9 |
| topo do 6.º ramo (kHz) | 209 | 108,2 | 99,2 | 98,2 |
| topo dos ramos acústicos (kHz) | 139–152 | 49–74 | 48–71 | 47–71 |
| gaps completos | 0 | 0 | 0 | 0 |

Maior variação de qualquer borda de banda entre 96 e 128 elementos: 1,25 % (acima do 1 % pedido; a convergência não foi demonstrada com 192). A malha de 8 elementos superestimava o início do ramo óptico em um fator de cerca de 3.

| Arquivo / seção | Antes | Depois |
|---|---|---|
| Livro `chapters/02_auxetic_mechanics.tex` | bandas sem menção à malha | frase com malha adotada, variação 96→128 e valor da malha grossa; só a ausência de gap completo é robusta |
| TCC `cap5-resultados_discussao.tex` | idem | idem, em português |
| AST `main.tex` | "an order of magnitude above the shock-response range" | "4 times above the 10 kHz upper end" (macro `artIBlochRatioShock`); frase de convergência |
| AST `abstract.txt`, `highlights.txt` | "all above 128 kHz", "start at 128 kHz" | "optical branches starting at 40 kHz" |
| AST `cover_letter.md` | `[PENDING-USER: corresponding author, funding, AI declaration, data DOI]` | só o DOI dos dados segue pendente |
| `scripts/generate_real_dispersion_figure.py` | `ylim` fixo em 250 kHz | `ylim` = 1,3 × a maior borda |
| `scripts/export_artigo_I_artifacts.py` | recalculava o cache com malha 8 | malha 128 |

### Conferência das citações do AST (1/11/2026)

Arquivos: `02-…-AST/submission_ast/main.tex`. Nenhum número, tabela ou figura foi alterado nesta parte. Resultado por referência em `CONFERENCIA_CITACOES_AST_resultado.md`; pendências em `CONFERENCIA_PENDENTE.md`.

| Seção | Antes | Depois | Referência |
|---|---|---|---|
| Introdução | "…qualify a modular rail platform without cellular walls \cite{areda2025}, optimize … \cite{wang2024cjme,wang2025voxel,morris2024}, or test a payload … \cite{ruddenklau2025}; additively manufactured AlSi10Mg lattices and re-entrant honeycombs are characterized on coupons, mostly for fatigue or energy absorption \cite{soul2026,tahmasbi2025,bemani2025,engel2025,zhao2025,park2025}." | quatro grupos separados, cada um citando só o que o grupo é; texto completo no arquivo de resultado | `park2025` (contradita), `morris2024`, `zhao2025`, `tahmasbi2025`, `bemani2025` (retiradas até confirmação), `areda2025` |
| §2 (restrições da célula) | "the payload must not couple with the launch vehicle below 100 Hz" | "the first frequency of the CubeSat-dispenser system should stay above 100 Hz, below which the launch provider may require a CubeSat model for its coupled loads analysis" | `gsfc7000b` (Apêndice B, seção 2.4.1) |
| §fadiga (Murakami) | equação com expoente 0,226 | + "The full exponent is 0.226 + HV·10⁻⁴; at R = −1, (1−R)/2 = 1 and the exponent does not affect the result." | `murakami2019` |

O PDF oficial da GSFC-STD-7000B foi baixado (standards.nasa.gov, 8,5 MB, 337 p.) para uma pasta temporária e lido por texto; não está no repositório.

## Rodada 2 (1/11/2026)

| Arquivo / seção | Antes | Depois | Chave |
|---|---|---|---|
| Livro `chapters/02_auxetic_mechanics.tex`, TCC `cap5`, AST `main.tex` (Bloch) | "variação … é de X %" | "convergidas a cerca de 1,25 % (maior variação de qualquer borda de banda de 96 para 128 elementos); a malha de 192 elementos não coube na memória" (macro `sbBlMeshDelta` com 2 casas) | `F1_bloch_mesh_convergence` |
| Livro Fig. 5.1 e Fig. 6.1 (`export_springer_brief_artifacts.py`, `generate_real_fea_figures.py`) | rótulos "(a)/(b)" sobre os ticks; rótulos do eixo x e legenda sobrepostos | rótulos acima dos ticks; eixo x com rotação 30° e legenda 0,4 abaixo; conferido nas páginas renderizadas | n/a |
| AST `Figure_3.pdf` | cópia antiga (Bloch com malha de 8 elementos, bandas até ~200 kHz), desatualizada em relação ao texto | regenerada; `export_artigo_I_artifacts.py` agora copia `fig1…fig5` para `submission_ast/Figure_N.pdf` | `bloch_x0` |
| AST Fig. 3 e Fig. 5 | faixa de vibração aleatória só em cor; três linhas de tensão distinguíveis só pela cor | faixa hachurada; linhas com traços distintos (simulação de deuteranopia e protanopia feita com as matrizes de Machado et al. 2009, não com `colorspacious`, que não está instalado) | n/a |
| EAAI `main.tex` | sem CRediT nem declaração de IA generativa | as duas seções, com o texto do AST | n/a |
| TCC `referencias.tex` | `hussein2014`: "…and locally resonant metamaterials"; `gu2018`: "…data collection, and novel microstructure analysis" | títulos do registro Crossref (mesmos artigos, DOI e dados conferem) | n/a |
| AST `references.bib` | `gsfc7000b`, `nasa5001b`, `calpoly2022` sem URL | URL oficial que abriu em 1/11/2026 + data de acesso; `eos2022` com acesso em 1/11/2026 (livro e TCC idem) | n/a |
| AST `cover_letter.md` | `[PENDING-USER: corresponding author, funding, AI declaration, data DOI]` | só o DOI dos dados pendente | n/a |
| AST `abstract.txt`, `highlights.txt` | 128 kHz | 40 kHz (ver rodada anterior) | `bloch_x0` |

### Condição do material: "como fabricado" (B), decisão do autor em 1/11/2026

Referência: ficha EOS Aluminium AlSi10Mg, status 01/2022, EOS M 290 | 30 µm. σy = 230 MPa (inalterado, agora com fonte) e σu = 460 MPa (era 340 MPa assumido), vertical, como fabricado, sem tratamento térmico. ρ = 2680 kg/m³ nominal declarado; E, ν, HV, Basquin e os 75 MPa são valores assumidos. `truth.json` reconstruído (`build_truth_json`); só mudaram as chaves que dependem de σu (`material`, `margins_x_star`, `stress_and_fatigue_x_star`, `F1_C15_margins`, `F1_C21_memorial`, `F1_fatigue_limit_sensitivity`); o carimbo `git_commit` foi mantido (6d7f0b7) até o autor commitar. Backup do `truth.json` e da config anterior fora do repositório (pasta temporária).

| Arquivo | Antes | Depois | Chave |
|---|---|---|---|
| `configs/material_alsi10mg.yaml` | "Stress Relieved (300C / 2h)", σu = 340, HV "as-built/stress-relieved" | "As manufactured (no heat treatment), vertical build", σu = 460 com fonte, HV assumido; nota de que a rota alivia a peça | `material` |
| `src/core/settings.py`, `src/core/physics.py` | padrão σu = 340 | padrão 460 | n/a |
| `scripts/run_f1_fatigue_limit_sensitivity.py` | cenários σu 310/340/450/460 | σu do config (460), T6 310, como fabricado horizontal 450; cenário de alívio da EOS (σy 200, σu 310, 90 min a 270 °C) com margens de parede | `F1_fatigue_limit_sensitivity` |

Números que mudaram (antes → depois), sinais inalterados em todos os casos:

| Grandeza | Antes | Depois |
|---|---|---|
| k_a (Marin, σu) | 0,824 | 0,610 |
| Limite de fadiga as-built | 61,8 MPa | 45,7 MPa |
| Margem de fadiga, guias rígidas (1,0 kg) | +1,63 | +0,94 |
| Margem de fadiga, guias elásticas (1,0 / 2,0 kg) | +4,40 / +4,89 | +3,00 / +3,36 |
| Margem de fadiga, pés engastados (1,0 / 2,0 kg), cota K_t | −0,66 / −0,77 | −0,75 / −0,83 |
| Margem de fadiga com a tensão macro, pés engastados 2,0 kg | +0,07 | −0,21 (não governa) |
| Margem de ruptura (cota) de x*, fator de teste 1,25/1,40 (macro / local) | +139,9 / +27,2 | +189,7 / +37,1 |
| Helicoil, margem de arrancamento | +23,6 | +32,3 |
| Margens de parede (escoamento) | inalteradas (o escoamento governa) | inalteradas |

Redação: tabela de material (livro) com σy e σu "EOS, as manufactured, vertical"; legenda sem "stress-relieved"; frase de hipótese (a rota de processo alivia a peça; com os valores de alívio da EOS a margem de parede guiada seria +3,25 em vez de +3,89; a tensão residual superficial de +44 MPa não foi modelada) no livro (cap. 3 e limitações, prefácio), no TCC (cap. 1, cap. 6) e no AST (limitações); sensibilidade a σu (T6, 310 MPa: k_a 0,90, margem +1,88) no lugar da frase "valor representativo entre T6 e como fabricado"; nota de Murakami a 129 µm (140 MPa contra 146 MPa) no TCC e no AST. Ocorrências de "stress relief / alívio de tensões" mantidas: as que descrevem o processo (livro cap. 3 linhas 6, 15, 43, 45, 93, 162; TCC cap. 3 l. 192) e as frases novas sobre a hipótese.

## Respostas B1–B6 e adequação do Artigo 2 (EAAI) ao guia de autores (1/11/2026)

### Respostas às decisões

| Item | Antes | Depois |
|---|---|---|
| B1 `zheng2024` (TCC) | Adv. Mater. 36(15) 2308912, 2024, título trocado | Zheng, Zhang, Chen, Watanabe, Adv. Mater. 35(45) 2302530, 2023, DOI 10.1002/adma.202302530 (registro Crossref); citação "ZHENG et al., 2023" |
| B2 `dallago2018` (TCC) | referência e citação | removidas ("SUARD et al., 2014; DALLAGO et al., 2018" → "SUARD et al., 2015") |
| (achado) `suard2014` (TCC) | "Additively Manufactured Materials and Structures", 2014 | *Additive Manufacturing* 8, 124–131, 2015, DOI 10.1016/j.addma.2015.10.002 (mesmo artigo, mesmas páginas e título) |
| B3 alongamento | `elongation_percent: 5,5` | 6,3 (EOS, como fabricado, vertical); tabela do livro com fonte EOS |
| B4 frase de revisão do AST | sem `morris2024`, `zhao2025`, `tahmasbi2025`, `bemani2025` | com todas; `morris2024` com "to save mass at the required stiffness" (lido o PDF); "Atkins, Carolyn" nos `.bib` do AST e do livro |
| B6 Bloch | já explicado | mantido: "convergidas a cerca de 1,25 %; a malha de 192 não coube na memória" (livro, TCC, AST) |

### EAAI (pasta `03-Engineering-Applications-of-AI-Elsevier/`)

| Seção / arquivo | Antes | Depois | Chave |
|---|---|---|---|
| Resumo | ~338 palavras | 237 palavras (texto ordenado pelo autor); p "p < 10⁻³" (valores 4,0×10⁻⁴ e 6,0×10⁻⁶; teste novo `test_abstract_p_value_bound_holds_for_both_prior_pairs`) | `F3_C16_replicates` |
| `title_page.tex` / `manuscript_anonymous.tex` / `highlights.txt` | — | gerados de `main.tex` por `scripts/build_eaai_submission.py` (`make eaai-submission`); manuscrito anônimo sem autores, afiliação, e-mails, CRediT, conflito e funding, sem destaques e resumo gráfico; metadados do PDF sem autor | n/a |
| e-mails dos autores | gabriel.andrade@ / nila.medeiros@ | gmandrade.egm@uesc.br e ncflmedeiros@uesc.br (como no AST) | n/a |
| `submission_files/` | — | Figure_1…6, graphical_abstract (PDF e PNG, 1522 × 886 px, 8 pt a 13 cm), highlights, PDFs, `.docx` de interesses, perguntas de IA e modelos de referência de dados/software | n/a |
| Fig. 4 | título dentro da imagem, fonte pequena (7,09 in) | sem título, 5,2 in com texto de 8 pt; legenda diz que cada membro usa seu teste e que G_rms está em g = 9,80665 m/s² | n/a |
| Fim do texto | CRediT, Data availability, Conflito, IA, Funding (ordem antiga; "sob solicitação") | CRediT, Funding, Conflito, IA, Data availability, referências; Data availability com marcador `[PENDING-USER: Zenodo DOI]`, mesma redação do AST | n/a |
| §5.1 massa | "differs from the FEA mass by +0,0 % to +0,0 %" | "equals the mass of the finite element model to numerical precision (largest relative difference 4,4×10⁻¹⁴ %)" | `eaaiOwnMassBiasMaxAbs` |
| §5.1 título do parágrafo | "Do the objectives discriminate?." | "Discrimination between designs" | n/a |
| §6.5 | "231-sample training set" | "set of 231 samples (the 230 database designs plus x*)" | `eaaiRouteDoeFea`, `fuvSurN` |
| §2 métodos | "14.1 G_rms" | + "138 m/s²" (g = 9,80665); σy = 230 MPa da ficha EOS, ρ nominal acima do mínimo da ficha (2,67 g/cm³), E e ν assumidos | `eaaiGrmsBaseSI`, `eaaiMatSy`, `fuvMatRhoMin` |
| §5.1 e §6.6 | "σ_3σ ≤ 184 MPa", "yield margin of the 3-sigma stress" (105) | 184 = 230/1,25 por macro; "macroscopic von Mises stress of the homogenized chassis, not the cell-wall stress" (texto e legenda da tabela de tolerâncias) | `eaaiAllow` |
| Referências | GEVS "GSFC-STD-7000A, 2013" sem URL; CDS sem URL; Ba et al. sem DOI | GSFC-STD-7000B (2021) com URL oficial e acesso em 1/11/2026; CDS com URL; Ba et al. com DOI 10.48550/arXiv.1607.06450 (confirmado no DataCite); ficha EOS acrescentada | n/a |

### AST: tabelas de submissão

`submission_ast/tab_fatigue.tex` e `tab_manufacturing_memorial.tex` eram cópias congeladas e estavam defasadas (k_a antigo, Helicoil 5065 N, "+4,40" e "25,4" para guias elásticas, sem a nota † dos guias elásticos). Agora `scripts/build_ast_submission_tables.py` as regenera do exportador (chamado por `export_artigo_I_artifacts.py`). Para o AST continuar com 34 páginas cortei redundâncias (frase do preload da mola, janela de remoção de pó, massa de x* na malha, parágrafo de limitações encurtado).

### EAAI: Tabelas 5 e 6 fundidas (decisão do autor, 1/11/2026)

| Arquivo | Antes | Depois |
|---|---|---|
| `tab_c16_ablation.tex` e `tab_c16_domains.tex` (Tabelas 5 e 6) | duas tabelas com os mesmos 12 modelos; `\scriptsize` e `\small` dentro de `\resizebox` (texto reduzido) | uma tabela (`tab_c16_ablation.tex`, `tab:c16`, Tabela 5), texto editável, `table*` em `\scriptsize` sem `\resizebox`, 13 colunas, sem linhas verticais nem sombreado |
| colunas mantidas | — | modelo, λ_GA, λ_mono, R² de teste, R² externo (f₁ e σ), cobertura ±2σ bruta e conformal, viés de f₁ em x*, nas células de cruzamento e global, ângulo e viés no próprio ótimo |
| colunas retiradas da antiga Tabela 5 | — | f̂₁ (σ̂) em x*; "Replicates, %" (média e IC 95 % do viés em x*, que já está na Tabela 7 de réplicas); R² de teste sem o desvio-padrão; coluna "Regime" (agora "+ regime" no nome do modelo) |
| texto | `\cref{tab:c16domains}` (2×) e `\input{tab_c16_domains.tex}` | `\cref{tab:c16}`; a tabela de réplicas passa a ser a Tabela 6; carta de resposta atualizada |
| gerador | `scripts/export_eaai_artifacts.py` (tabela do livro reaproveitada) | uma função única; chaves de `truth.json`: `F3_C16_surrogate_ablation` (`variants`, `f1_bias_domains`, `calibration`, `external_domain_sizes`) |

### EAAI: declaração de IA (resposta do autor, 1/11/2026)

`03-Engineering-Applications-of-AI-Elsevier/main.tex` (e o manuscrito anônimo, gerado dele): "Claude Code (Anthropic) and Antigravity … review the source code and the numerical results … edit and format the text … Antigravity was also used to orchestrate the tasks …" → "Claude (Anthropic) and Gemini (Google) … review the source code and the numerical results of the study and … support the writing of the manuscript". Registro em `submission_files/AI_DECLARATION_PERGUNTAS.md`. O AST não foi alterado.

### EAAI: declaração de IA igual à do AST (1/11/2026)

`03-Engineering-Applications-of-AI-Elsevier/main.tex` e manuscrito anônimo: "Claude (Anthropic) and Gemini (Google) … support the writing" → texto idêntico ao do AST (Claude Code e Antigravity, revisão de código e resultados, edição e formatação do texto, orquestração das tarefas). Decisão do autor; substitui a alteração anterior do mesmo dia.

## Rodada Final Pré-Banca (Onda 2 — 25/12/2026)

Revisão e correção de código, lint, testes, CI, documentação pública e manuscritos (base `truth.json`, FUV v3.0):

### Código, Física, Lint e Ferramentas (`fixer-code-ci`)
- **`[CODE-01]` Timeout de otimização corrigido:** `src/optimization/nsga2_optimizer.py` recebeu `use_voxel_density: bool = False` (padrão rápido usando densidade analítica limitada a `[0, 1]` durante a busca; opção de densidade voxel exata RVE-96 via `use_voxel_density=True` no pós-processamento). `tests/test_optimization.py` deixou de sofrer timeout (>240 s) e passou integralmente (9/9).
- **`[TCC-01]` Denominador de `T` documentado sem alterar `truth.json`:** `src/analysis/scikit_fem_chassis_solver.py` explicita que `solve_chassis()` divide pela RMS integrada da PSD (`~14.1356 G_rms`, `T ≈ 1.0896` em `x*`, usado em `F1_baselines`), enquanto `evaluate_chassis_design()` divide pelo nível nominal `14.1 G_rms` (`T = 1.09235` em `x*` / `truth.json`).
- **Bugs reais, avisos legados e docstrings (`[CODE-06/07/08/09/10/11]`, `[TCC-07/09/11/16]`):**
  - `src/core/geometry.py`: corrigido `B023` em `unit()` (`axis: int = s_axis`), docstring `45 <= theta <= 89`, e log `warning` explícito quando `h/l <= 2*sin(theta)` (valor numérico preservado).
  - `src/neural/surrogate_model.py`: `epoch` → `_epoch` (`B007`).
  - `src/analysis/spectral_fatigue_flife.py`: guarda `stress_amplitude_mpa <= 0` e nota/log para valores não físicos (> `1e6 µm`) em `murakami_critical_defect_um`.
  - `src/cad/cadquery_engine.py`: `'Approved'` → `'Research Model - Not Flight Qualified'` no cabeçalho STEP.
  - `src/core/schemas.py`: `CanonicalFlightParameters` marcado como `DEPRECATED (pre-FUV v3.0 legacy Design #28)` (mantido para compatibilidade com `tests/test_properties.py`).
  - `src/analysis/open_fea_kernel.py`, `calculix_runner.py`, `ansys_batch_runner.py`: aviso `DEPRECATED (pre-FUV v3.0 proxy/stub)` no docstring.
  - `src/analysis/code_aster_runner.py`: `Lanczos` → `SORENSEN`, `7000A` → `7000B`.
  - `src/analysis/nasa_gevs_utils.py`: `NASA-STD-5020` / `f1 >= 500.0 Hz` → `NASA GSFC-STD-7000B` / `f1 >= 100.0 Hz`.
  - `src/core/physics.py`: `FoS = 2.0 on life` → `4.0 on life`; `NASA-STD-5020B` → `NASA-STD-5001B / GSFC-STD-7000B`.
  - `src/agents/orchestrator.py`: `AntigravitySkill` e `MissionPhase` migrados para `enum.StrEnum` (`UP042`).
  - `src/cad/cadquery_engine.py` e `src/mesh/gmsh_engine.py`: `importlib.util.find_spec` no lugar de imports não usados (`F401`).
  - `run_pipeline.py`: `3.14159` → `math.pi` e aviso explícito de que é demonstração analítica simplificada (não o solver `scikit-fem`).
  - `scripts/setup_linux_env.sh`: `uv sync --frozen --extra test`, `calculix-ccx` marcado como opcional e comando real de compilação LaTeX (removida referência a `./scripts/compile_monografia.sh`).
  - `tools/scan_legacy.py`: suporte a arquivos avulsos na CLI (`if root_path.is_file()`).
  - `scripts/export_springer_brief_artifacts.py`: removida a frase ociosa `"Margins above 100 are written as $> 100$."` de `tab_margins.tex` para sincronizar com a revisão da monografia (`[MS-12]`).
- **Testes, CI, Makefile e `pyproject.toml` (`[CODE-02/03/12/15/16]`):**
  - `tests/test_monograph_and_synthesis.py`: removidos os 3 testes sempre pulados (`monografia_v3..v5`) e substituída a validação do legado `reports/flight_design_comparison.json` / `reports/pareto_frontier.png` por validação de `truth.json` (FUV v3.0); título do Slide 20 atualizado para `Síntese Final e Arguição`.
  - `tests/test_eaai_artifacts.py`: asserção de `PENDING-USER` atualizada de `== 1` para `== 0` (após `[MS-01]`).
  - `ci/workflows/ci.yml`: `monograph-compilation` condicional (`if: hashFiles('monografia/Main.tex') != ''`) e smoke test validando `truth.json` + testes de sincronização (`make check`).
  - `.gitignore`: adicionado `.scratch/`. `.github/` permanece ignorado por política local (`.github/workflows/ci.yml` não foi alterado/versionado nesta rodada).
  - `Makefile`: adicionados alvos `lint` e `test`.
  - `pyproject.toml`: adicionado grupo `dev = ["ruff>=0.6.0", "mypy>=1.10.0"]` em `optional-dependencies`.
- **Verificações finais:**
  - `ruff check src tests` → `All checks passed!` (0 erros; eram 444).
  - `ruff format --check src tests` → `76 files already formatted`.
  - `make check` → `28 passed in 4.43s`.
  - `.venv/bin/pytest -q --tb=short` → `224 passed, 1 warning in 173.89s (0:02:53)` (0 falhas, 0 skips, 0 timeouts).

### Docs Públicos, Reports e Manuscritos (`fixer-docs-presentation`, `fixer-manuscripts`)
- Documentação pública (`README.md`, `AGENTS.md`, `GLOSSARY.md`, `CLAUDE.md`, `docs/CANONICAL_PARAMETERS.md`, `docs/FIGURE_PROVENANCE.md`), banners históricos em ADRs/specs/benchmarks/reports legados, limpeza de `reports/` (incl. `flight_design_comparison.json` e `pareto_frontier.png`), `reports/apresentacao_banca_tcc.md` (20 slides FUV v3.0) e `reports/uncertainty_quantification_flight_report.{md,json}`.
- PDFs recompilados e verificados sem erros/undefined: TCC UESC (62 pp.), SpringerBriefs (121 pp.), AST (35 pp.) e EAAI (26/23/1 pp.).
- Relatório consolidado: `reports/AUDITORIA_FINAL_PRE_BANCA.md`.
