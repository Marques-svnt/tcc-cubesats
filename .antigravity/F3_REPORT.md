# Relatório F3 — Artigo 3 (EAAI): cálculos C16, C17, C18 (plano mestre §7, §8.2)

**Executor:** Claude Code · **Data:** 2026-10-19 · **Base:** commit `6d7f0b7` + F0/F1/F2 (nada commitado)
**Escopo:** só cálculos; manuscritos **não** editados. Números copiados dos artefatos abaixo (gerados pelo código; nada digitado à mão no código).
**Base de dados declarada:** o DoE de 230 amostras, o conjunto externo e todo FEA de C16/C18 usam a malha de produção (chassi 16×32) e o **C^H de produção** (RVE 48, grade regular, que superestima ρ de x\* em +4,2%). O viés em x\* é dado contra o FEA da mesma base (868,79 Hz) e contra a FUV v2.1 (C^H convergido, 866,43 Hz).

| Artefato | Script |
|---|---|
| `data/processed/f3_external_test_fea.csv` (40 FEA novos, LHS seed 2026) | `scripts/run_f3_external_test_fea.py` |
| `data/processed/f3_c16_surrogate_ablation.json` (+ `f3_c16_runs/`, `models/f3_c16/`) | `scripts/run_f3_c16_ablation.py` |
| `data/processed/f3_c17_benchmark.json`, `f3_c17_benchmark_30runs.csv` (+ `f3_c17_runs/`) | `scripts/run_f3_c17_benchmark.py` |
| `data/processed/f3_c18_fea_bo.json`, `f3_c18_bo_evaluations.csv`, `f3_c18_surrogate_route.csv` | `scripts/run_f3_c18_fea_bo.py` |

Código novo: `src/neural/baselines.py` (GP/RF/PRS com hiperparâmetros escolhidos na validação; feature h/l − 2 sin θ; cobertura ±kσ), `src/optimization/benchmark_stats.py` (HV normalizado, HV *anytime*, Holm, A₁₂ de Vargha–Delaney, filtro geométrico g0–g3). `src/neural/surrogate_model.py`: `PhysicsGuidedLoss(ga_weight)` e `train_surrogate_model(lambda_phys, ga_weight, lambda_mono, architecture)`; os padrões reproduzem a produção (λ_GA efetivo = 0,15 × 0,05 = **0,0075**, λ_mono = 0,10). Testes: `tests/test_f3_calculations.py` (17), `tests/test_truth_json.py` (+1).

---

## C16 — Ablação do surrogate + baselines

**Protocolo.** Seed s = 0…9 fixa o split 70/15/15 (161/34/35) **igual para todas as variantes** (testado); checkpoint da rede e hiperparâmetros dos baselines escolhidos **só na validação**; teste avaliado uma vez por seed; ensemble = média das 10 seeds. Receita da rede = a da produção (600 épocas, lote 16, lr 2e−3). Incerteza do ensemble: σ² = média(σᵢ²) + var(μᵢ) (só a dispersão entre seeds para as redes; posterior do GP; dispersão das árvores na RF). Conjunto externo: 40 FEA novos, mesmo domínio e filtro do DoE.

| Variante (λ_GA ef. / λ_mono) | R² teste f₁ (10 seeds) | R² ext. f₁ / σ / G_rms (ensemble) | Cobertura ext. f₁ ±1σ / ±2σ | f₁ prevista em x\* (σ) | Viés em x\* | Ótimo próprio: θ / viés f₁ |
|---|---|---|---|---|---|---|
| ResNet 0 / 0 | 0,947 ± 0,029 | 0,977 / 0,955 / 0,972 | 0,57 / 0,93 | 873,2 (24,7) Hz | **+0,51%** | 45,27° / −0,56% |
| ResNet 0 / 0,1 | 0,924 ± 0,043 | 0,962 / 0,960 / 0,970 | 0,38 / 0,75 | 783,2 (45,3) | **−9,85%** | 45,92° / −8,78% |
| ResNet 0,0075 / 0 | 0,951 ± 0,023 | 0,976 / 0,956 / 0,973 | 0,75 / 0,90 | 852,0 (23,8) | −1,94% | 47,12° / −1,11% |
| **ResNet 0,0075 / 0,1 (receita de produção)** | 0,930 ± 0,035 | 0,959 / 0,958 / 0,973 | 0,33 / 0,60 | 765,7 (93,2) | **−11,86%** | 45,24° / −8,51% |
| ResNet 0,15 / 0 | 0,952 ± 0,025 | 0,973 / 0,953 / 0,974 | 0,40 / 0,75 | 855,0 (21,4) | −1,58% | 48,72° / −3,90% |
| ResNet 0,15 / 0,1 | 0,926 ± 0,039 | 0,961 / 0,957 / 0,973 | 0,28 / 0,57 | 782,4 (22,9) | −9,94% | 45,10° / −8,59% |
| ResNet 0 / 0 + feature de regime | 0,943 ± 0,035 | 0,976 / 0,947 / 0,973 | 0,70 / 0,93 | 862,6 (14,1) | −0,72% | 45,89° / −0,93% |
| ResNet 0,0075 / 0,1 + feature de regime | 0,934 ± 0,039 | 0,965 / 0,957 / 0,974 | 0,33 / 0,65 | 788,7 (25,0) | −9,22% | 45,41° / −9,46% |
| MLP 0 / 0 | 0,934 ± 0,037 | 0,981 / 0,954 / 0,976 | 0,65 / 0,88 | 832,1 (36,7) | −4,23% | 45,26° / −0,54% |
| GP (Matérn, ARD) | 0,897 ± 0,036 | 0,927 / 0,875 / 0,945 | 0,85 / 1,00 | 796,4 (81,5) | −8,34% | 45,39° / +1,03% |
| RF | 0,830 ± 0,048 | 0,915 / 0,557 / 0,919 | 0,93 / 1,00 | 777,8 (184,7) | −10,47% | 45,57° / −7,63% |
| PRS (grau 1–3 + ridge) | 0,772 ± 0,192 | 0,842 / 0,760 / 0,898 | 0,28 / 0,60 | 689,0 (38,8) | −20,69% | 46,07° / +14,58% |

Viés em x\* contra o FEA da mesma base (868,79 Hz). Contra a FUV v2.1 (866,43 Hz) os valores se deslocam ≈ +0,3 pp (ex.: produção −11,62%, sem priors +0,79%). Ótimo próprio = NSGA-II 40×25 (seed 42) + TOPSIS 0,35/0,45/0,20 no ensemble da variante, validado por FEA (16×32, C^H de produção).

**Leituras (para o auditor):**
1. **O viés vem do termo de monotonicidade, não do prior de Gibson–Ashby.** Com λ_mono = 0,1 o viés em x\* é −9,2 a −11,9% e o do ótimo próprio, −8,5 a −9,5%, qualquer que seja λ_GA (0, 0,0075 ou 0,15). Com λ_mono = 0 cai para +0,5 a −1,9% (x\*) e −0,6 a −3,9% (ótimo próprio). O λ_GA, inclusive no valor "declarado" 0,15, quase não muda o viés.
   - Hipótese mecanística (não testada): o termo ordena as amostras pela ρ **analítica** (coluna de entrada, que chega a 5,39 no DoE porque a fórmula não é limitada a 1) e penaliza f₁ que cai quando ρ sobe. A monotonicidade f₁(ρ) não é física aqui: a massa sobe junto com a rigidez.
2. **A feature h/l − 2 sin θ não remove o viés** (com λ_mono = 0,1 continua em −9,2%). Sem priors, ela reduz σ do ensemble em x\* (24,7 → 14,1 Hz) e eleva o R² de σ₃σ no teste por seed (0,805 → 0,866).
3. **Dados perto de x\*:** 61/230 amostras com θ ≤ 52° (26,5%, contra 20% para amostragem uniforme), ou seja, **não há escassez em θ ∈ [45°, 52°]**. Mas há só 18 amostras com |h/l − 2 sin θ| < 0,05, e x\* fica a −0,0031 da fronteira de cruzamento. Nenhuma amostra cai numa caixa de ±5% da faixa em torno de x\*.
4. **Retreino muda o ótimo.** A mesma receita de produção, retreinada em CPU, dá R² f₁ 0,930 (o registro de produção diz 0,934 ± 0,034) e escolhe θ = 45,24°, não os 48,56° de x\*. A dispersão das seeds em x\* chega a 494–830 Hz. **Quase todas as variantes escolhem θ ≈ 45–46°** (no limite g1 de 45°), mas o FEA desses ótimos dá f₁ 867–945 Hz, m 0,161–0,183 kg e T 1,091–1,094: frentes vizinhas da de x\*.
5. **Calibração:** os ensembles de rede são **sobreconfiantes** em f₁ no conjunto externo (cobertura ±2σ de 0,57 a 0,93; nominal 0,954). A variante de produção fica em 0,60. GP e RF são conservadores (±2σ = 1,00). σ/|erro| médio em f₁: 0,6–1,1 nas redes, 1,7 (GP) e 2,1 (RF).
6. **Baselines:** nenhuma é melhor que a rede sem priors. GP: R² teste f₁ 0,897 ± 0,036; RF: 0,830; PRS: 0,772 ± 0,192. MLP sem priors: 0,934 no teste por seed, mas a melhor no externo (0,981).

---

## C17 — Benchmark de 30 seeds sobre o surrogate ATUAL

**Configuração:**
- Surrogate: `models/surrogate_ensemble` (10 seeds, PG-ResNet). Objetivos: minimizar [m, T, −f₁]. Restrições: as de `NSGA2Optimizer.evaluate_population`.
- Todas as avaliações vão para um arquivo em ordem, e os indicadores são calculados sobre o **arquivo viável no mesmo orçamento**.
- **HV normalizado:** f → (f − ideal)/(ref − ideal), com **ref = (0,30 kg; T = 1,12; f₁ = 100 Hz)** (acima de todo o DoE: T_máx 1,110, m_máx 0,286 kg; 100 Hz = g4) e ideal = união das frentes de todas as rodadas (frente de referência de 562 pontos, nenhum fora da caixa).
- NSGA-II e NSGA-III (pymoo): 1000 avaliações, pop 40.
- **MOEA/D:** sem suporte nativo a restrições no pymoo. Busca sobre objetivos normalizados pelas faixas do DoE + penalidade estática 100 × CV; o arquivo guarda objetivos brutos e CV verdadeiro, então só pontos de fato viáveis contam.
- qLogNEHVI (BoTorch): 20 Sobol + 40 × q = 2 = 100 avaliações, com a restrição modelada como saída do GP.

| Algoritmo | Avaliações | HV norm. em 100 avaliações | HV norm. final | IGD+ final | Fração viável |
|---|---|---|---|---|---|
| NSGA-II | 1000 | 0,339 ± 0,017 | **0,453 ± 0,012** | 0,019 ± 0,004 | 0,889 |
| NSGA-III | 1000 | 0,332 ± 0,025 | 0,442 ± 0,011 | 0,023 ± 0,005 | 0,904 |
| MOEA/D | 1000 | 0,334 ± 0,031 | 0,434 ± 0,012 | 0,021 ± 0,005 | 0,940 |
| qLogNEHVI | 100 | **0,400 ± 0,015** | 0,400 ± 0,015 | 0,040 ± 0,008 | 0,610 |

Curvas *anytime* (média de 30 seeds; orçamentos 20/40/60/80/100/200/…/1000):
- NSGA-II: 0,245 / 0,290 / 0,307 / 0,320 / 0,339 / 0,378 / 0,400 / … / 0,453.
- qLogNEHVI: 0,248 / 0,350 / 0,379 / 0,392 / 0,400.
- **O qLogNEHVI atinge em 100 avaliações um HV que a média do NSGA-II só supera em 400 avaliações** (com 300 ela fica em 0,400, logo abaixo de 0,4004).

Testes (Wilcoxon pareado bilateral, Holm sobre as 6 comparações; A₁₂ = P[HV_NSGA-II > HV_outro]):

| Comparação | p | p Holm | A₁₂ |
|---|---|---|---|
| 100 aval.: NSGA-II × NSGA-III | 0,253 | 0,507 | 0,556 |
| 100 aval.: NSGA-II × MOEA/D | 0,529 | 0,529 | 0,519 |
| 100 aval.: NSGA-II × qLogNEHVI | 1,9e−9 | **1,1e−8** | **0,004** |
| 1000 aval.: NSGA-II × NSGA-III | 0,0035 | **0,010** | 0,754 |
| 1000 aval.: NSGA-II × MOEA/D | 1,1e−5 | **4,2e−5** | 0,877 |
| NSGA-II (1000) × qLogNEHVI (100) | 1,9e−9 | **1,1e−8** | 0,994 |

Com objetivos normalizados e o arquivo filtrado pela viabilidade real, o MOEA/D fica perto dos demais (0,434). No benchmark antigo ele tinha HV 22,19 contra 141,75 do NSGA-II, em outra escala.

---

## C18 — qLogNEHVI direto no FEA × NSGA-II no surrogate, mesmo custo de FEA

**Configuração** (uma rodada por rota; sem repetição de seeds por causa do custo):
- **Base FEA declarada:** chassi 16×32, C^H de produção (RVE 48, grade regular), a mesma do DoE, para que as duas rotas e o DoE sejam medidos pelo mesmo solver. Não usei o C^H convergido.
- Objetivos do FEA: [m, T, −f₁]. As restrições geométricas g0–g3 são impostas **antes** do FEA: candidatos inviáveis nunca são avaliados. g4–g6 foram checadas depois, todas satisfeitas.
- HV real: mesma normalização do C17 (ref 0,30 kg / 1,12 / 100 Hz), com ideal comum às três rotas (m 0,1495 kg, T 1,0644, f₁ 1542,9 Hz).
- **qLogNEHVI no FEA:** 12 Sobol + 22 iterações × q = 4 = **100 FEA**, 4 em paralelo. GP em [−m, −T, f₁]; aquisição maximizada sobre 3058 pontos Sobol viáveis (de 4096), com `optimize_acqf_discrete`.
- **Rota surrogate, mesmo custo:** 80 linhas do DoE (sorteio, seed 0) → ensemble PG-ResNet de 10 seeds (receita de produção, split 80/15) → NSGA-II 40×25 → 20 projetos do front espalhados em massa → 20 FEA. A rota é medida nas 100 avaliações.

| Rota | FEA | Viáveis | Não dominados | **HV real normalizado** | Melhor projeto por TOPSIS (θ, t, l, h → m, T, f₁) |
|---|---|---|---|---|---|
| qLogNEHVI direto no FEA | 100 | 100 | 44 | **0,537** | 45,44°, 0,507, 8,161, 10,374 mm → 0,1668 kg, 1,0939, 897,9 Hz |
| NSGA-II no surrogate (80 DoE + 20 validações) | 100 | 92 | 29 | **0,539** | 48,92°, 0,531, 8,754, 12,776 mm → 0,1639 kg, 1,0930, 879,0 Hz (**linha do DoE**, não um projeto proposto pelo surrogate) |
| Referência: DoE completo + x\* | 231 | 190 | 32 | 0,534 | o mesmo projeto do DoE acima |

- **HV anytime do qLogNEHVI no FEA:** 0,310 (12 FEA) → 0,503 (24) → 0,522 (44) → 0,534 (72; o valor do DoE de 231, 0,5342, só é superado com 76) → 0,537 (100).
- **Front da rota surrogate:** viés de f₁ entre −12,6% e +62,3% (média +3,2%). Os piores casos ficam na ponta de massa baixa (m ≈ 0,156 kg, f₁ ≈ 400 Hz, longe da fronteira de cruzamento), onde o surrogate treinado com 80 amostras erra muito.

**Leitura:**
- Com o mesmo custo de FEA, as duas rotas dão HV real equivalente (0,537 × 0,539; uma rodada, sem intervalo de confiança).
- O qLogNEHVI supera o HV do DoE completo (231 FEA) com **76 FEA** e só avalia projetos viáveis.
- Na rota surrogate, quase todo o HV vem das 80 amostras do DoE. O melhor projeto por TOPSIS é uma amostra do DoE, e as 20 validações acrescentam pouco.
- O highlight "FEA-in-the-loop qNEHVI matches surrogate-assisted NSGA-II at a fraction of the FE cost" se confirma na forma "**iguala com o mesmo custo** e supera o DoE de 231 com 33% dele (76 FEA)". Não se confirma como "fração do custo" frente à rota surrogate de mesmo orçamento.

---

## Divergências frente ao plano

- **Hipótese do plano (L3-M3) parcialmente refutada:** o "prior físico mal especificado" que enviesa o ótimo é o termo de **monotonicidade**, não o de Gibson–Ashby. O λ_GA efetivo (0 / 0,0075 / 0,15) muda pouco o viés; o λ_mono = 0,1 explica −8 a −12 pp. A "baixa densidade em θ ∈ [45°, 52°]" não se confirma (26,5% das amostras); a escassez é perto da fronteira de cruzamento.
- **Highlight "under-predicts f₁ by 3–8% over four rounds":** com a receita de produção retreinada, o viés em x\* é −11,9% e o do ótimo próprio, −8,5%. O intervalo citado depende do retreino.
- **x\* não é reproduzido** pelo retreino da mesma receita (o ótimo vai para θ ≈ 45,2°). O x\* da FUV é um entre vários ótimos quase equivalentes; isso reforça a recomendação C19 (x\* validado como não dominado no FEA).
- **C17:** "qNEHVI ≈ NSGA-II" do benchmark antigo foi substituído por uma comparação no mesmo orçamento. O qLogNEHVI vence com 100 avaliações; o NSGA-II vence com 10× mais avaliações.
- **C18 em uma rodada só** (custo ~4,5 h de máquina com contenção): sem seeds, sem teste estatístico; base C^H de produção (não a convergida).
- **Ponto de referência:** ref T = 1,12 (> 1,11, como pedido). O ideal sai dos dados (união das frentes) e não foi fixado à mão.

---

## F3.1 — Reescrita do Artigo 3 (§8.2), 2026-10-19

- `main.tex` reescrito com o título do §8.2. Todo número de resultado vem de macro gerada a partir do `truth.json` (`scripts/export_eaai_artifacts.py` → `eaai-numbers.tex`, 4 tabelas geradas, figura *anytime*). `tests/test_eaai_artifacts.py` garante a sincronia.
- Compilação: 14 páginas, 0 erros, 0 referências indefinidas.
- Checklist do §8.2 e requisitos 1–5 do ticket F3.1 cobertos, exceto o DOI do Zenodo (placeholder no texto) e a troca das citações companheiras pelo "Artigo I", que depende da F4.
- Backup da versão anterior: `Entregas-finais/02-Artigos-Cientificos/03-EAAI_backup_pre_F3.1_20261019-0502.tar.gz` (a pasta não é versionada).
- Correções feitas nesta etapa: o BO supera o HV do DoE completo com **76** FEA (33%), não 72; a média do NSGA-II supera o HV do qLogNEHVI@100 só em **400** avaliações.
- Pendências para o autor:
  - conferir os DOIs das 13 referências novas (dados escritos de memória);
  - `RESPONSE_TO_REVIEWERS.md` e o antigo `moo_benchmark_table.tex` estão desatualizados e não são usados pelo `main.tex`;
  - o texto diz que a receita de treino "não foi ajustada nos splits de teste" (mesma receita em todas as rodadas, segundo os scripts); confirmar que não houve busca de hiperparâmetros fora do repositório.

---

## F3-Revision — Artigo 3 (EAAI) pós-parecer, 2026-10-19

**Cálculos novos**
- **Tolerâncias L-PBF em x\*** (21 FEA, base C^H de produção):
  - f₁ fica em 856,2–881,9 Hz (−1,4% a +1,5%); T em 1,0914–1,0934; margem de escoamento mínima +105,4.
  - 8 designs caem do lado não cruzado, sem salto de resposta na fronteira.
  - **Ressalva:** f₁ sobe tanto com paredes mais finas quanto mais grossas. Isso é aliasing de voxel do C^H de produção; as variações estão no nível da resolução do modelo, e o texto apresenta um limite, não derivadas.
- **Réplicas da ablação** (5 × 10 seeds):
  - Viés em x\*: produção −10,00% [−11,76; −8,23]; sem λ_mono −0,62% [−2,98; 1,75]; sem priors +0,03%.
  - Teste t pareado entre ensembles: p = 4,8e−4 — **não chega a 1e−4**, como o ticket pedia (com n = 5, o Wilcoxon exato não passa de 0,0625).
  - Wilcoxon por membro (50 pares): p = 5,9e−14.
- **Evidência nos próprios dados:** 23% dos pares do DoE com ρ\* maior têm f₁ menor.

**Artigo**
- Novas figuras: célula em x\* + esquema do chassi (é esquema, não CAD); fluxograma; frente massa–f₁ sem título interno.
- 17 referências novas (DOIs a conferir).
- Texto autocontido, sem citar manuscritos não publicados.
- Nova seção sobre o papel da densidade (d ln f₁ / d ln ρ).
- Comparação no FEA reenquadrada como ensaio preliminar com N = 100.
- PDF: 21 páginas = 2 páginas do elsarticle (resumo gráfico e highlights) + 19 de artigo. 0 erros e 0 referências indefinidas.

**Divergências frente ao ticket**
- p < 1e−4 só no nível de membro, não no de ensemble.
- A "Figura 1 CAD cotada" é um esquema gerado do código (a célula é exata; o chassi é esquemático).
- O limite "> 840 Hz" se confirma (mínimo 856,2 Hz); "90 Hz" não aparece no problema, que usa a restrição g4 de 100 Hz.
- Os 18–20 páginas valem para o artigo (19); o PDF tem 21 por causa das duas páginas avulsas.

### Conferência de DOIs do Artigo 3 (2026-10-19)
- **Método:** as 49 referências citadas foram checadas no Crossref (por DOI; sem DOI, por busca) e no OpenAlex.
- **Resultado:** 34 batem com o DOI; 6 são normas e livros sem DOI; os anais de NeurIPS/ICML, o arXiv e Holm 1979 foram confirmados no OpenAlex.
- **Corrigidas:**
  - **puigsuari2002:** o DOI apontava para outro artigo ("IPSE…"). A entrada agora é a de 2001: IEEE Aerospace Conf., vol. 1, pp. 1/347–1/353, DOI 10.1109/AERO.2001.931726.
  - **ament2023:** páginas 20577–20612 e DOI 10.52202/075280-0904.
  - **zheng2024** (corrigida antes): Adv. Mater. 35(45), 2302530.
- **Pendências sem correção:**
  - Holm 1979 não tem DOI registrado (o 10.2307/4615733 indicado pelo OpenAlex não resolve).
  - Para PyTorch, o OpenAlex dá pp. 8026–8037 contra 8024–8035 no `.bib`; mantido o valor do `.bib`, que é o mais citado.
  - As páginas de Daulton 2021, Krishnapriyan 2021 e Lakshminarayanan 2017 não puderam ser confirmadas: o OpenAlex não lista páginas para esses anais.
