# Relatório F7 — Revisão Maior da Monografia SpringerBriefs (FUV v3.0)

## F7-T01 — Solver RVE direto, RVE convergido e regeneração do banco FEA (G3, M3)

**Executor:** Claude Code · **Data:** 2026-10-29 · **Base:** working tree sobre `6d7f0b7` (nada commitado)
**Backup dos dados substituídos:** `backups/F7_T01_pre/` (`real_fea_chassis_doe.csv`, `f3_external_test_fea.csv`, `f3_xstar_tolerance_runs.csv`, `f3_xstar_tolerance_sensitivity.json`)

### Resultado

| Critério | Estado |
|---|---|
| `real_fea_chassis_doe.csv` com 230 linhas e tensor convergido | sim: as mesmas 230 geometrias, reavaliadas em 16×32 / RVE 96 / jitter 0 / ε = 1e-5 |
| `f3_external_test_fea.csv` com 40 linhas | sim (mesmo LHS seed 2026, geometria idêntica à anterior) |
| `f3_xstar_tolerance_sensitivity.json` regenerado | sim, 35 designs (21 anteriores + 14 novos) |
| A fronteira $c = h - 2l\sin\theta - t = 0$ é cruzada, com $c$ de valores negativos até > +0,20 mm | sim: $c \in [-1{,}14;\ +0{,}38]$ mm; varredura dedicada de −0,40 a +0,30 mm |
| $f_1(t)$ estritamente monótona | **parcial**: estrita no ramo de parede livre; no ramo cruzado de x* há um degrau de −0,20 Hz (ver abaixo) |
| `pytest tests/test_f1_calculations.py tests/test_aster_and_scikit_fem_chassis.py -q` | **27 passed** (com `test_f3_calculations.py`: 49 passed) |
| Suíte completa | 194 passed, 3 skipped, 1 falha a jusante esperada (macros do livro, F7-T04) |

### Mudanças de código

- `src/analysis/bloch_floquet.py`: `_solve_cell_problems` agora faz uma única fatoração, `splu(k_red.tocsc()).solve(rhs)`, para as 6 cargas. Ficou com a ordenação default COLAMD: na célula de x*, `MMD_AT_PLUS_A` levou 16,2 s e COLAMD 1,3 s, apesar de mais preenchimento (18,1 M contra 11,4 M não nulos). Novos defaults: `E_VOID_RATIO = 1e-5`, `mesh_subdivisions = 96` e `jitter_seed = 0` em `build_voxel_rve`, `build_reentrant_rve` e `compute_orthotropic_homogenized_tensor`. `scripts/run_f1_rve_studies.py` continua passando malha, ε e semente explicitamente.
- `src/analysis/chassis_fea_interface.py`: `ChassisModelConfig.homogenization_mesh = 96`; novos campos `homogenization_void_ratio = 1e-5` e `homogenization_jitter_seed = 0`, repassados em `chassis_materials`.
- `src/analysis/scikit_fem_chassis_solver.py`: `_invariant_part` (`lru_cache(maxsize=1)`) guarda a malha, a base P2 global, as bases por região, o K de trilho+quadro e as matrizes de massa de trilho e quadro em densidade unitária. A chave são os 10 campos que definem esse conteúdo (geometria, discretização, $E_s$, $\nu_s$). A densidade fica fora da chave porque a massa é escalada por $\rho$ em cada chamada, inclusive a massa do payload espalhada nos trilhos, que varia entre designs. A ordem das somas de K é a mesma da montagem antiga. `evaluate_chassis_design(homogenization_mesh=96)`.
- `scripts/regenerate_real_fea_dataset.py`: default `hom_mesh = 96`; novo modo `reevaluate`, retomável por linha e com checagem de que a geometria bate linha a linha antes de sobrescrever. `run_f3_external_test_fea.py` e `refine_doe_near_front.py` passam a usar `(16, 32, 96)`.
- `scripts/run_f3_xstar_tolerance_sensitivity.py`: novos `crossing_clearance_mm` e 14 designs, a saber:
  - $\Delta t = \pm 0{,}02, \pm 0{,}06$ mm (varredura de 9 pontos em x*);
  - $\Delta h$ que leva $c$ a −0,40, −0,20, −0,05, +0,05, +0,20 e +0,30 mm;
  - $\Delta t = \pm 0{,}04, \pm 0{,}08$ mm no ponto $c = +0{,}30$.

  Saídas novas: `f1_vs_thickness`, `finite_wall_boundary_sweep` e `f1_strictly_increasing_in_t`.

### Testes novos ou atualizados

- `test_direct_cell_solve_matches_preconditioned_cg`: com ε = 1e-3 e malha 16, o $\mathbb{C}^H$ do `splu` coincide com o do CG Jacobi (rtol 1e-13) dentro de $10^{-9}\max|C|$.
- `test_chassis_invariant_cache_is_exact`:
  - solve com cache frio e solve com cache quente, este último aquecido por outro design com $\theta$, $t$, $l$, $h$ e massa de payload diferentes; frequências, $G_{rms}$, $T$, picos por região e massa coincidem a 1e-11 (relativo), e o cache registra ≥ 1 hit;
  - K e M coincidem com a montagem região a região, com $\rho$ dentro do integrando, a 1e-11 (relativo).
- `test_tolerance_grid_covers_the_l_pbf_tolerances_around_x_star`: passou de 21 para 35 designs e ganhou asserções novas: a fronteira é cruzada, $c_{\max} > 0{,}20$ mm, o ramo `noncrossing_t` tem $c > 0{,}20$ mm e a varredura em $t$ tem 9 pontos.

### Custo

| Etapa | Tempo (6 workers, 1 thread BLAS cada) |
|---|---|
| RVE 96, x* | 9,0 s, 0,64 GB (63 438 GDL) |
| RVE 96, pior célula do DoE (θ = 79,27°, l = 4,40 mm; razão de aspecto 23) | 128,9 s, 5,85 GB (925 962 GDL) |
| Banco de 230 | 3 h 16 min |
| Conjunto externo de 40 | 31 min |
| Tolerâncias, 35 designs | 23 min |

### Números (todos de `data/processed/`)

**Banco DoE, 230 linhas, comparado ao banco de RVE 48 / sub-grade regular / ε = 1e-3:**

| | $\Delta f_1$ mediana | faixa | $f_1$ novo |
|---|---|---|---|
| todas | −5,67 % | −48,56 % … 0,00 % | 258,7–1542,9 Hz |
| cruzadas ($c \le 0$, 111) | −2,75 % | −48,56 % … 0,00 % | 622,2–1542,9 Hz |
| abertas ($c > 0$, 119) | −8,77 % | −27,79 % … −0,66 % | 258,7–990,6 Hz |

- 51/230 linhas mudaram $f_1$ em mais de 10 %.
- $\rho_{\text{voxel}}$: mediana +0,05 % (−4,89 % … +6,53 %).
- $\sigma_{3\sigma}$: mediana +2,63 %, máximo +153,6 %.
- $G_{rms}$ e massa: |Δ| ≤ 1,9 %.
- Isso é o viés G3 apontado no parecer: com ε = 1e-3 a fase vazia endurecia as células abertas, que são dominadas por flexão.

**Conjunto externo (40):**
- $\Delta f_1$ mediana −4,84 % (−42,64 % … 0,00 %); 8/40 linhas com |Δ| > 10 %;
- $f_1$ entre 284,2 e 1542,9 Hz.

**Tolerâncias de x*:**
- $f_1$ nominal: 859,33 Hz (antes 868,79 Hz; o `truth.json` FUV v2.1, com RVE 192 e ε = 1e-3, tem 866,43 Hz);
- $f_1$ nas 35 variantes: 299,88–865,73 Hz;
- $T$: 1,0915–1,0985;
- massa: 0,1607–0,1731 kg;
- MS de escoamento mínima: +50,98 (antes +105,43).
- Inclinações locais (diferenças centrais): $\partial f_1/\partial\theta$ = +0,42 Hz/°, $\partial f_1/\partial t$ = +20,51 Hz/mm, $\partial f_1/\partial l$ = +60,20 Hz/mm, $\partial f_1/\partial h$ = −39,27 Hz/mm.

**Fronteira de parede finita** ($\Delta h$ em x*):

| $c$ (mm) | −0,645 (x*) | −0,40 | −0,20 | −0,05 | +0,05 | +0,20 | +0,30 |
|---|---|---|---|---|---|---|---|
| $f_1$ (Hz) | 859,33 | 844,97 | 827,82 | 809,52 | 785,36 | 305,57 | 305,60 |

O colapso de 785 para 306 Hz é a passagem de paredes cruzadas (contraventamento em X, regime de alongamento) para paredes separadas (re-entrante, regime de flexão). Em $c = +0{,}05$ mm a folga é menor que o voxel (0,1275 mm), de modo que voxels parcialmente sólidos ainda ligam as paredes. O modelo localiza a fronteira com resolução de ±1 voxel; ele não a resolve exatamente.

**$f_1(t)$:**
- ramo de parede livre ($c = +0{,}30$ mm): $t$ = 0,536 → 0,696 mm leva $f_1$ de 299,88 a 303,32, 305,60, 307,89 e 310,04 Hz, **estritamente crescente**;
- ramo cruzado (x*, 9 pontos com passo de 0,02 mm): $f_1$ = 857,80; 858,53; 858,90; **859,53; 859,33**; 859,50; 860,03; 860,60; 861,08 Hz. **Não é estritamente crescente:** há um degrau de −0,20 Hz (−0,023 %) entre $t$ = 0,596 e 0,616 mm.
  - Antes, com a sub-grade regular, os 5 pontos de ±0,04/±0,08 mm oscilavam entre 868,8 e 880,9 Hz (±6 Hz). Agora o ruído é de ±0,3 Hz em torno de uma inclinação de 20,5 Hz/mm.
  - Causa diagnosticada: $\rho_{\text{voxel}}$ e massa são estritamente crescentes nos 9 pontos. No regime cruzado, porém, $f_1$ quase não depende de $t$ (+0,4 % em toda a faixa), porque rigidez e massa crescem juntas. Assim, o incremento de densidade de 0,00695 nesse passo, maior que os vizinhos (0,0065–0,0068), pesa mais na massa que na rigidez e inverte o sinal.
  - O passo de 0,02 mm é menor que o espaçamento das subamostras ($h_{\text{voxel}}/3 \approx 0{,}042$ mm). O degrau é quantização residual do voxel, não aliasing coerente.
  - Não alterei o modelo para forçar a monotonicidade.

### Divergências e pendências

1. **Monotonicidade parcial** (item 4 do ticket). Para eliminar o degrau seria preciso aumentar `subsamples` (3 → 5 ou mais) ou a malha do RVE. O custo cresce: $\propto s^3$ no voxelizador e, com malha maior, na fatoração (o pior caso já usa 5,9 GB). **Decisão (usuário, 2026-10-30): degrau residual aceito; sem refino de subamostras.**
2. **Banco reavaliado, não reamostrado.** Os 30 pontos de refino vieram do NSGA-II do surrogate antigo, e reexecutar `refine_doe_near_front.py` exigiria retreinar o surrogate (F9). Por isso mantive as geometrias.
3. **Falha a jusante esperada:** `test_book_tex_files_are_in_sync_with_truth`. As macros do livro ainda refletem o banco antigo (`…eFoneMin` 330 → 259); a propagação é o F7-T04. O `truth.json` não foi alterado.
4. **Defaults mudaram para chamadores sem argumentos explícitos:**
   - `nsga2_optimizer.py:182`: voxel-ρ agora usa jitter 0;
   - `run_tcc_t01_artifacts.py` e `export_frente_a_numbers.py`: usam os defaults do RVE;
   - `compute_dispersion_relation`: ε = 1e-5 e jitter 0 na malha 8;
   - `run_f3_c16_ablation.py`, `run_t06_retrain_and_optimize.py` e `measure_fea_walltime.py`: ainda passam `homogenization_mesh=48`, mas herdam ε = 1e-5 e jitter 0.

   Nenhum desses artefatos foi regenerado.
5. A chave do cache omite `solid_density_kg_m3`, listada no ticket, porque as massas são guardadas em densidade unitária. `maxsize=1` atende o DoE, que tem uma única geometria de chassi; scripts que alternam malhas apenas recalculam.

---

## F7-T02 — Apoio elástico e folga, payload unificado, linhas de base, painel resolvido, fadiga e flambagem (G2, G5, M1, M2, M5)

**Executor:** Claude Code · **Data:** 2026-10-30 · **Base:** F7-T01, com ℂᴴ(x*) = `f1_rve_studies.json` `x_star|96|1e-05` (RVE 96, jitter 0, ε = 1e-5), chassi 16×32 P2, ζ = 2 %. Nada commitado.
**Backup dos artefatos substituídos:** `backups/F7_T02_pre/` (`f1_chassis_studies`, `f1_c11_local_stress`, `f1_c15_margins`, `f1_c21_memorial`).

### Resultado

| Critério | Estado |
|---|---|
| `f1_chassis_studies.json` (C01, C12, C08 com 3 apoios, `guide`, `damping`, folga P-POD) | gerado (33 casos); o bloco Code_Aster do C01 foi preservado |
| `f1_c11_local_stress.json` (3 apoios × 2 massas × 3 eixos) | gerado (18 casos) |
| `f1_c15_margins.json` (região governante e MS de parede por combinação) | gerado |
| `f1_c21_memorial.json` (15 g × 3 apoios, flambagem da parede, fadiga por razão de tensões) | gerado |
| `f1_baselines.json` (x* + 5 linhas de base × 3 apoios × {x, z, 15 g estático}) | gerado (54 casos) |
| `f1_resolved_panel.json` (resolvido × homogêneo, N = 16, 32, 48) | gerado |
| Verificação por `tests/test_f1_calculations.py` | 15 testes novos (9 de artefato e cálculo, 6 de solver/RVE); 42 passed nos 3 arquivos de teste do F1/truth |
| Suíte completa | 205 passed, 3 skipped, 1 falha a jusante esperada (macros do livro, F7-T04) |

### Mudanças de código

- **`ChassisModelConfig`:** novo valor `support = "elastic_guides"` e novo campo `guide_stiffness_n_per_mm` (default 1e4). A rigidez total por eixo lateral é dividida igualmente entre os DOFs de vértice e de meio de aresta das faces de guia; isso está marcado como `shortcut:` no código. Os pés continuam presos só em DZ.
- **`solve_chassis`:**
  - nova saída `max_top_disp_3sigma_mm`: excursão 3σ relativa à base, no topo dos trilhos, ao longo do eixo de excitação;
  - a reação estática agora soma os DOFs fixos e as forças das molas; o teste confere que ela fecha a massa de corpo rígido nos 3 apoios.
- **`bloch_floquet.py`:**
  - `reentrant_wall_family`: família de parede mais próxima (vertical, inclinada superior, inclinada inferior). `reentrant_wall_indicator` agora usa as mesmas distâncias, com o mesmo mínimo;
  - `x_brace_indicator`: X-brace quadrado a 45°.
- **`strut_localization.family_axial_forms`:** tensão axial média por família, $w_k \cdot E$, com $w_k = \langle n_k^T C_s A_v n_k \rangle_{v \in k}$. É a força sobre área que alimenta Euler; a flexão se anula na média.
- **Scripts:**
  - `run_f1_chassis_studies.py`: tensor do F7-T01; o caso C01 `rve48_regular_production` fixa explicitamente RVE 48 / sem jitter / ε = 1e-3 e reproduz 868,79 Hz; novos estudos `guide` e `damping`; `clearance_check`;
  - `run_f1_c11_local_stress.py` e `run_f1_c15_margins.py`: reescritos por combinação. O C15 mantém `min_margin_design_case`, restrito a guias rígidas e elásticas, como antes;
  - `run_f1_c21_memorial.py`: `quasi_static_fea` agora roda nos 3 apoios; novas `wall_buckling` e `fatigue_stress_ratios`;
  - novos `run_f1_baselines.py` e `run_f1_resolved_panel.py`.

### G2 — apoio e folga

**Varredura de k_guide:**

| k_guide (N/mm) | 10² | 10³ | 10⁴ | 10⁵ | guia rígida |
|---|---|---|---|---|---|
| f₁ (Hz) | 46,6 | 147,3 | 464,1 | 838,6 | 859,3 |
| excursão lateral 3σ (mm) | 5,39 | 1,04 | 0,186 | 0,020 | 0 |
| T_x | 1,11 | 2,15 | 3,80 | 3,64 | 1,00 |

- Com os pés presos só em z, as guias macias produzem o modo de corpo rígido lateral do CubeSat sobre as molas, $f = \sqrt{k/m}/2\pi$ (verificado em teste). A expectativa original do teste, de que esse caso tenderia aos pés engastados, estava errada e foi corrigida.
- Pés engastados (cantiléver, sem guias): f₁ = 644,1 Hz; excursão lateral 3σ de 0,139 mm; σ₃σ = 37,8 MPa no trilho; T_x = 3,81.
- **Folga unilateral do P-POD:** usei o stack-up térmico do próprio código (`export_springer_brief_artifacts._thermal`), que dá **nominal 0,200 mm e fria 0,098 mm**. O 0,169 mm do ticket não sai de nenhum cálculo do repositório.
- **Regime de contato a 3σ:** há contato para k ≤ 10³ N/mm na folga nominal. A frio, também para k = 10⁴ N/mm e para os pés engastados.
- **Amortecimento** (guiado, eixo x): σ₃σ = 1,53 / 1,10 / 0,76 MPa para ζ = 1 / 2 / 5 %. No eixo z, T = 1,0924 → 1,0921, praticamente insensível.
- **Malha do chassi (C12, tensor novo):** f₁ = 926,9 / 871,5 / 859,3 / 853,2 Hz para 8×16 / 12×24 / 16×32 / 24×48. Richardson nos três mais finos dá 850,6 Hz, ordem 3,0 e GCI 0,4 %.

### G2/M1 — tensões na parede (3σ, MPa) e margens (C11/C15)

| Apoio \| massa | macro (região) | limitante K_t/ρ | RVE máx. | RVE p99 | MS mín. da parede |
|---|---|---|---|---|---|
| guiado \| 1,0 kg | 1,72 (trilho) | 23,52 | 14,00 | 7,88 | **+3,89** |
| guiado \| 2,00 kg | 3,28 (trilho) | 23,51 | 13,99 | 7,88 | +3,89 |
| elástico 10³ \| 1,0 kg | 3,04 (quadro) | 11,43 | 7,24 | 3,70 | +9,06 |
| elástico 10³ \| 2,00 kg | 3,96 (quadro) | 10,49 | 6,90 | 3,87 | +9,96 |
| engastado \| 1,0 kg | 37,76 (trilho) | 179,44 | 130,53 | 99,15 | **−0,36** |
| engastado \| 2,00 kg | 57,70 (trilho) | 272,92 | 200,46 | 150,74 | **−0,58** |

- A MS mínima é sempre governada pelo limitante K_t/ρ com o conjunto de FS sem ensaio (escoamento 2,0).
- O caso de 2,00 kg carrega exatamente 2,00 kg: massa estrutural de 0,1672 kg mais payload de 1,833 kg, conferido em teste.
- **Com pés engastados, a parede celular de x\* não fecha a margem.** As margens de projeto dependem de haver apoio lateral pelas guias.

### G5 — linhas de base (16×32; f₁ em Hz)

| Projeto | massa (kg) | guiado | elástico 10³ | engastado | σ₃σ engastado (MPa) |
|---|---|---|---|---|---|
| x* | 0,1672 | 859,3 | 147,3 | 644,1 | 37,76 |
| sólido 1,6 mm | 0,2863 | 1542,9 | 140,3 | 1133,5 | 15,30 |
| sólido de mesma massa (t = 0,354 mm) | 0,1672 | 385,3 | 147,2 | 383,6 | 41,92 |
| esqueleto sem painéis | 0,1333 | 2140,3 | 149,5 | 164,8 | 100,57 |
| 6061-T6 usinado (t = 0,354 mm) | 0,1684 | 386,4 | 147,1 | 384,7 | 41,81 |
| X-brace 45° (t = 1,020 mm, mesma ρ) | 0,1672 | **991,1** | 147,3 | **750,1** | 32,03 |

- **O f₁ de x\* com guias rígidas é um modo local de placa do painel:** sem painéis, o esqueleto chega a 2140 Hz, e o painel resolvido engastado isolado dá 946 Hz. Com guias rígidas, portanto, os painéis só adicionam massa e modos locais. A contribuição estrutural deles aparece sem guias, nos pés engastados: 165 → 644 Hz.
- **O X-brace a 45° na mesma densidade supera x\*** nos dois apoios rígidos: +15 % e +16 % em f₁, e −15 % em σ₃σ. A rigidez em z é bem menor (Q_zz = 301 contra 7734 MPa), mas o losango é rígido ao cisalhamento, que é o que governa aqui. Isso é um resultado negativo direto para a tese de que a célula re-entrante cruzada é a melhor escolha.
- **O painel sólido de mesma massa** tem rigidez de flexão (t_eq/1,6)³ = 0,011 do painel de 1,6 mm, contra 0,114 de x*. A 15 g com 2,00 kg, a flambagem de chapa fina simplesmente apoiada dá fator 4,7. O 6061 usinado praticamente empata com ele, porque o E é quase igual.
- **Guias elásticas a 10³ N/mm:** todos os projetos ficam com f₁ ≈ 140–150 Hz, o modo de corpo rígido sobre as guias. O apoio domina o painel.

### M2 — painel resolvido × placa homogênea (83,0 × 1,6 × 107,5 mm, ~6,8 × 7,8 células)

| N (voxels/célula) | GDL resolvido | f₁ resolvido (Hz) | f₁ placa ℂᴴ (Hz) | Δf₁ | Δ K cisalhamento | Δ K compressão | Δ σ parede p99 interior (cisalhamento / compressão) |
|---|---|---|---|---|---|---|---|
| 16 | 97 680 | 1061,3 | 932,0 | −12,2 % | +9,6 % | +6,4 % | +0,6 % / −22,9 % |
| 32 | 257 217 | 965,6 | 893,6 | −7,5 % | +8,3 % | +3,7 % | +8,1 % / −2,2 % |
| 48 | 505 746 | 946,2 | 887,5 | −6,2 % | +9,5 % | +5,1 % | +5,7 % / −2,5 % |

- A placa ℂᴴ usa malha Hex2 40×52×2; contra a 20×26×2 a diferença é < 0,3 %. A massa difere < 1 %. O ℂᴴ é sempre calculado no mesmo tamanho de voxel do modelo resolvido.
- **Leitura:** a homogeneização subestima f₁ em ~6 % na resolução de produção e superestima a rigidez no plano em 5–10 %. O efeito de borda das células cortadas pelos engastes e a separação de escalas modesta (~7 células) não somem com o refino.
- A tensão de parede pela localização RVE fica dentro de ±8 % no interior do painel. O valor máximo inclui as quinas da escada de voxels e as bordas, por isso também reporto o p99 interior.

### M5 — flambagem e fadiga com significado físico (C21)

**Flambagem:**
- Euler das paredes: $\sigma_{cr} = \pi^2 E t^2 / (12 (K L)^2)$, com L = h = 13,83 mm na parede vertical e L = 9,21 mm de comprimento livre nas inclinadas. Para K = 1, isso dá 110,9 e 250,2 MPa.
- A demanda é a tensão axial média da família, pela localização RVE.

| Demanda | Fator mínimo (K = 1) |
|---|---|
| 15 g, guiado ou elástico | ≥ 105 |
| 15 g, engastado lateral | 21,3 |
| 3σ, guiado | **13,5** (parede vertical), 35 (inclinadas) |
| 3σ, elástico | 25 |
| 3σ, engastado com 2 kg | **2,0** (governante) |
| trilho analítico (caso anterior) | 368–385 |

A faixa ~15–25 prevista no ticket aparece no guiado e no elástico. Com pés engastados, o fator cai para 2,0.

**Fadiga:**
- kₐ = 272·S_ut^−0,995 = 0,824 (Marin, curva "as-forged", usada como proxy da pele *as-built*; marcado como `shortcut:`). Daí σₑ = 61,8 MPa.
- MS = σₑ/σ₃σ − 1, com σ₃σ tomado como amplitude totalmente reversa: mínimo **+1,63** no guiado, +4,40 no elástico e **−0,77** no engastado (com o limitante K_t/ρ).
- Os limites de Murakami (HV 100–125, √área 20–100 µm) ficam entre 146 e 213 MPa, acima de σₑ, e não governam.
- O dano espectral fica como informação secundária. A margem equivalente $(0{,}25/D)^{1/m} - 1$ deixou de ser usada como margem.

### Divergências e pendências

1. **Folga fria de 0,098 mm, não 0,169 mm:** vem do stack-up térmico do código, cujas entradas estão marcadas como "ilustrativas" em `export_springer_brief_artifacts.py`. Se o 0,169 mm tiver fonte, as entradas do stack-up devem mudar lá.
2. **Interpretação de `machined_6061_frame`:** o chassi inteiro é em 6061, com painéis sólidos na espessura de mesma massa da AlSi10Mg (0,354 mm), o que dá massa +0,7 %. Não é usinável nessa espessura; serve como referência de material.
3. **O X-brace é um losango de duas famílias a ±45°,** sem parede vertical, como o ticket especifica. Ele é dominado por flexão em z; uma treliça triangulada seria outra linha de base.
4. **O caso C01 `rve192_jitter_eps0.001` foi restaurado do backup.** A rerrodada diferia 5e-16 (ARPACK), e o `test_truth_json` exige igualdade bit a bit com o `truth.json` (FUV v2.1). O bloco `code_aster_rve192` também foi restaurado, porque se refere ao mesmo tensor.
5. **O esquema de C11/C15/C21 mudou:** agora é por apoio e massa. `export_fuv_macros.py` (`c11["axes"]`, `c15["margins"]`, `c21["quasi_static_fea_15g"][eixo]`) e `export_artigo_I_artifacts.py` vão falhar até serem atualizados em F7-T04/F9. O `truth.json` não foi regenerado.
6. **A mola de guia não é unilateral:** é linear e bilateral. O regime de contato é inferido comparando a excursão 3σ com a folga, não simulado.

---

## F7-T03 — Reformulação do problema, ablação no banco convergido, calibração conformal e FEA-BO multi-semente (G1, G4, M6)

**Status em 2026-10-30, 17h:**
- Passos 0, 1, 2 e 4, e a metade C17 do passo 3, estão concluídos.
- **C18 (10 sementes) em execução, com término previsto para ~13:00 de 31/10.** O `truth.json` foi gerado sem o bloco `F3_C18_fea_bo`.
- O antigo `f3_c18_fea_bo.json` (1 semente, C^H anterior a F7) foi movido para `backups/F7_T03_pre/f3_c18_fea_bo_single_run_pre_f7.json`, para não entrar no SSoT como dado vigente.
- `pytest tests/test_f1_calculations.py tests/test_f3_calculations.py tests/test_truth_json.py`: **59 passaram, 1 falhou**. A falha é `test_truth_carries_the_f3_calculations` com `KeyError: 'F3_C18_fea_bo'`, como esperado enquanto o C18 não termina.
- `ruff` limpo nos arquivos tocados.

### Passo 0 — RVE 96 em todos os chamadores; registro do x* FUV v3.0
- `homogenization_mesh=96`, `jitter_seed=0` e ε = 1e-5 valem em `run_f3_c16_ablation._fea_job`, `run_t06_retrain_and_optimize`, `run_f3_c18_fea_bo`, `nsga2_optimizer` (`rho_panel`), `refine_doe_near_front` e `run_f3_external_test_fea`.
- Exceção: `measure_fea_walltime.py` continua com hom 48, porque é tempo histórico do C20.
- `data/processed/x_star_fuv_v30.json`, com a geometria de x* congelada (sem reotimização no t06):
  - f₁ (scikit-fem 16×32) = 859,33 Hz; Code_Aster = 859,327 Hz (diferença relativa máx. 7,2e-6);
  - surrogate retreinado: 771,32 Hz (**−10,24 %**);
  - R² f₁ do ensemble de produção = 0,9035.
  - O histórico v2.1 (RVE 192, ε 1e-3, 866,43 Hz) é preservado em `x_star_fuv_v21_history`.

### Passo 1 — C19: Formulação A × Formulação B (`f1_c19_nondominance_topsis.json`)

Base: 230 linhas do DoE, das quais 189 viáveis (g0–g3), mais x*, todas no C^H convergido (16×32).

| | Formulação A (min m, min T_guiado, max f₁ guiado) | Formulação B (min m, max f₁ engastado, min σ_parede,bound) |
|---|---|---|
| x* não dominado, todas as linhas | sim (0 dominadores) | **não (1 dominador, inviável)** |
| x* não dominado, só viáveis | sim | sim |
| tamanho da frente viável (com x*) | 41 | 26 |
| rank TOPSIS (pesos nominais) entre 190 | 18 | 54 |
| rank TOPSIS na frente | 4 / 41 | 16 / 26 |
| rank de joelho (1 − Σ normalizado) | 18 / 41 | 11 / 26 |
| fração dos 171 vetores de peso com x* em 1º | 0,0 | 0,0 |
| fração com x* no top 5 | 0,32 | 0,14 |

**Diagnóstico negativo da Formulação A:**
- T_guiado vai de 1,0644 a 1,1218 no DoE: **5,2 %** da média (o ticket previa ~4 %).
- A fração de massa efetiva do modo 1 em x é 1,7e-5 em x*, com mediana de 1,6e-5 e máximo de 0,017 no DoE: f₁ guiado é modo local de painel.
- O esqueleto sem painéis tem f₁ = 2140 Hz guiado, contra 859 Hz de x*. Engastado, são 165 Hz contra 644 Hz: o painel só governa f₁ quando o apoio é engastado.

**Formulação B, x*:**
- f₁ engastado = 644,1 Hz; σ_parede,bound(3σ) = 23,52 MPa; MS_parede = S_y/(2,0 σ) − 1 = **+3,89**.
- Nenhuma linha do DoE tem MS_parede ≤ 0, então a restrição g4 não é ativa.
- O f₁ guiado recalculado na Formulação B reproduz o DoE com diferença relativa de 2,7e-12.

**Correlações de Spearman:**
- f₁ engastado × G_xz/ρ: 0,987;
- f₁ engastado × f₁ guiado: 0,916;
- m × f₁ engastado: 0,747;
- f₁ engastado × σ_parede: −0,719.

**Conclusão:** x* é um ponto não dominado da frente viável nas duas formulações, mas não é o joelho nem o vencedor TOPSIS em nenhum vetor de pesos. Deve ser apresentado como projeto representativo da frente, não como ótimo.

**Achado adicional (red team, a partir dos ótimos do C16 avaliados por FEA):**
- Vários ótimos próprios das variantes **dominam x* em (m, f₁)**, por exemplo `resnet_ga0.0075_mono0`: m = 0,1612 kg, f₁ = 877,2 Hz.
- Eles só não dominam x* em A porque T é 0,1–0,3 % maior (1,0938–1,0954 contra 1,0924).
- Isso reforça o diagnóstico de G1: T não discrimina projetos e só protege x* por diferenças sem relevância física.

### Passo 2 — C16 no banco convergido (`f3_c16_surrogate_ablation.json`, `f3_c16_replicate_ablation.json`)

Protocolo:
- partição 70/15/15 congelada por semente (161/34/35), s = 0…9;
- checkpoint e hiperparâmetros escolhidos só na validação; teste avaliado uma vez;
- ensemble = média das 10 sementes.

Domínios externos: todos (n = 40), células cruzadas (20) e os 10 mais próximos de x*.

| variante | R² f₁ teste | R² f₁ ext. (ens.) | viés f₁ x* | viés células cruzadas | viés externo global | cobertura ±2σ f₁/σ/Grms | conformal val→ext f₁/σ/Grms | cross-conformal ext f₁/σ/Grms |
|---|---|---|---|---|---|---|---|---|
| resnet_ga0_mono0 | 0,906±0,065 | 0,945 | −1,28 % | −3,09 % | +1,56 % | 0,950/0,950/0,825 | 0,965/0,953/0,988 | 0,950/0,975/0,975 |
| resnet_ga0_mono0.1 | 0,887±0,073 | 0,946 | −10,88 % | −3,64 % | +2,23 % | 0,800/0,975/0,900 | 0,978/0,975/0,975 | 0,950/0,950/0,900 |
| resnet_ga0.0075_mono0 | 0,878±0,078 | 0,942 | −2,20 % | −3,12 % | +1,22 % | 0,950/0,975/0,850 | 0,960/0,957/0,890 | 0,900/0,975/0,975 |
| resnet_ga0.0075_mono0.1 (produção) | 0,863±0,095 | 0,948 | −10,34 % | −4,47 % | +1,69 % | 0,675/0,925/0,900 | 1,000/0,880/0,950 | 0,975/0,925/0,875 |
| resnet_ga0.15_mono0 | 0,915±0,065 | 0,946 | −2,77 % | −2,10 % | +3,81 % | 0,750/0,925/0,925 | 0,970/0,928/0,980 | 0,925/0,975/0,925 |
| resnet_ga0.15_mono0.1 | 0,894±0,061 | 0,937 | −10,34 % | −2,94 % | +5,19 % | 0,675/0,875/0,950 | 0,988/0,870/0,975 | 0,900/0,950/0,975 |
| resnet_ga0_mono0_regime | 0,906±0,064 | 0,955 | −2,15 % | −2,95 % | +0,72 % | 0,950/0,925/0,925 | 0,925/0,912/0,950 | 0,925/0,975/0,975 |
| resnet_ga0.0075_mono0.1_regime | 0,894±0,065 | 0,947 | −9,63 % | −3,71 % | +2,67 % | 0,650/0,900/0,825 | 1,000/0,920/0,993 | 0,975/0,975/0,925 |
| mlp_ga0_mono0 | 0,909±0,061 | 0,945 | −3,58 % | −3,84 % | −0,16 % | 0,900/0,875/0,750 | 0,960/0,927/0,955 | 0,975/0,975/0,975 |
| gp | 0,856±0,048 | 0,878 | −11,01 % | −5,57 % | +1,87 % | 0,950/0,950/0,975 | 0,933/0,910/0,710 | 0,900/0,975/0,925 |
| rf | 0,782±0,056 | 0,828 | −15,29 % | −7,31 % | +3,96 % | 1,000/0,950/1,000 | 0,842/0,860/0,872 | 0,975/0,925/0,975 |
| prs | 0,662±0,212 | 0,845 | −22,73 % | −9,73 % | +2,41 % | 0,500/0,500/0,500 | 0,980/0,943/0,955 | 0,975/0,950/0,875 |

**Réplicas K = 5 (nível de ensemble), viés f₁ em x* com IC95 de Student:**
- λ_mono = 0: −1,21 % [−2,30; −0,12];
- λ_mono = 0,1: −11,24 % [−13,42; −9,06];
- com γ_a = 0,0075: −1,86 % e −10,34 %.

**Efeitos estimados:**
- Efeito do prior de monotonicidade em x*: −10,0 e −8,5 pp (t pareado p = 4,0e-4 e 6,0e-6). O Wilcoxon com K = 5 tem piso de p = 0,0625, então a inferência de nível de ensemble usa o t.
- Efeito nas células cruzadas: −0,74 e −0,88 pp (t pareado p = 0,13 e 0,083), **não significativo**.
- Os 50 pares membro a membro ficam só como `member_level_50_pseudo_replicated`, de caráter descritivo.

**Conclusão moderada:** o prior de monotonicidade é a causa dominante do viés negativo **em x***. No domínio cruzado, o viés de −3 a −4 % existe em todas as variantes, inclusive as sem prior, e o prior não o agrava de forma significativa. A frase do ticket ("a invalidez da densidade analítica no regime cruzado combinada ao prior… contribui/agrava") vale para x*, mas não para o domínio cruzado como um todo.

**Calibração conformal** (`conformal_quantile`: estatística de ordem ⌈(n+1)(1−α)⌉ dos escores |y−μ|/σ, α = 0,05):
- **"val→ext":** q estimado na validação de cada semente (n = 34) e aplicado aos 40 externos.
- **"cross-conformal":** 2 dobras sobre o conjunto externo.
- Na variante de produção, a cobertura bruta ±2σ de f₁ sobe de 0,675 para 1,000 (val→ext) e 0,975 (cross-conformal).
- **Ressalva:** com n = 34 e α = 0,05, k = 34, então q é o **máximo** dos escores de validação, o que é conservador e explica cobertura 1,000.
- A garantia só vale sob troca de exemplos (exchangeability). O conjunto externo tem metade de células cruzadas, o que é deslocamento de domínio. Exemplos: σ na produção (0,880) e Grms no GP (0,710) ficam abaixo de 0,95.

**Ótimo próprio de cada variante, avaliado por FEA (16×32):**
- Erro de f₁ do surrogate entre −8,8 % e +7,4 % nas ResNet/MLP/GP, e +20,6 % no PRS.
- Com prior de monotonicidade, o erro é sistematicamente negativo (−7,0 a −8,8 %).

### Passo 3 — C17 (`f3_c17_benchmark.json`, 10 sementes, REF = [0,30; 1,13; −100])

| algoritmo | aval. | HV@100 | HV final | IGD+ final | fração viável |
|---|---|---|---|---|---|
| NSGA-II | 1000 | 0,344 ± 0,020 | 0,455 ± 0,009 | 0,0126 ± 0,0030 | 0,90 |
| NSGA-III | 1000 | 0,345 ± 0,015 | 0,445 ± 0,007 | 0,0172 ± 0,0041 | 0,91 |
| MOEA/D | 1000 | 0,337 ± 0,041 | 0,444 ± 0,011 | 0,0089 ± 0,0044 | 0,95 |
| qLogNEHVI | 100 | **0,415 ± 0,008** | 0,415 ± 0,008 | 0,0260 ± 0,0052 | 0,62 |

Wilcoxon pareado com correção de Holm:
- **orçamento de 100:** qLogNEHVI > NSGA-II (p = 0,0020, p_Holm = 0,012, A12 = 0);
- **orçamento de 1000:** NSGA-II > NSGA-III (p_Holm = 0,023); NSGA-II vs. MOEA/D não significativo após Holm (p_Holm = 0,059);
- **NSGA-II com 1000 vs. qLogNEHVI com 100:** NSGA-II maior (p_Holm = 0,012).

Mudanças em relação à especificação:
- Foram **10 sementes, não 30**, pelo custo do RVE 96 (~1,9 s por avaliação, mais o chassi).
- O REF de T foi elevado de 1,11 para 1,13: com o C^H convergido, T chega a 1,1218 e o REF antigo deixava pontos da frente de referência fora da caixa. Agora 0 pontos ficam fora.

**C18: pendente** (10 sementes; rota BO a ~2,2 h por semente; rota surrogate a ~1 h por semente).

### Passo 4 — `truth.json` FUV v3.0
- `build_truth_json` passa a ler:
  - `x_star_fuv_v30` (mais o histórico v2.1);
  - C11/C15/C21 no esquema por apoio e massa (`fatigue_primary_stress_ratio`);
  - `F1_baselines`, `F1_resolved_panel`, C19 A/B;
  - C16 com domínios de viés e calibração; C16 réplicas; C17 com 10 execuções.
- Ainda não houve a versão final, que depende do C18.

### Testes novos ou atualizados (F7-T03)
- `test_c19_artifact_fronts_are_non_dominated_and_formulations_share_the_guided_solve`: verifica que as frentes armazenadas são mutuamente não dominadas, a coerência entre x* na frente e a dominância entre os viáveis, os ranks dentro dos conjuntos, o f₁ guiado de B igual ao de A (< 1e-9) e MS_parede recalculado a partir de S_y.
- `test_c16_c17_artifacts_are_internally_consistent`: verifica que q é positivo, que as coberturas são frações de 40 e que cobertura bruta = cobertura externa ±2σ. No C17, média e dp do resumo batem com as 10 execuções armazenadas.
- `test_conformal_quantile_is_the_finite_sample_order_statistic`: o Hypothesis encontrou n = 131, α = 0,1, em que |y−μ| ≤ q·σ perde o próprio ponto que define q por 2,2e-16, um erro de arredondamento de (a/σ)·σ. O teste passou a comparar os escores normalizados, que são a grandeza definida, com o mesmo limiar k.

### Divergências e pendências
1. **C18 em execução.** O `test_truth_carries_the_f3_calculations` falha até lá; o `truth.json` será regenerado.
2. **Formulação B não implementada como otimizador** em `nsga2_optimizer.py`. A frente B é calculada sobre o DoE FEA (230 + x*), porque não existe surrogate para f₁ engastado nem para σ_parede.
3. **Geometria de x* congelada** (o t06 só retreina). As variantes do C16 encontram projetos que dominam x* em (m, f₁); ver o achado do passo 1.
4. **C17 com 10 sementes, REF T = 1,13, faixa de T de 5,2 %** em vez dos ~4 % do ticket.
5. **A cobertura conformal "val→ext" não tem garantia sob deslocamento de domínio.** Com n_val = 34, q é o máximo dos escores.
6. **PRS com cobertura bruta exatamente 0,500 nos três alvos:** não investigado; suspeita de σ do ensemble de PRS quase degenerado.

---

## F7-T04 — Reescrita da monografia SpringerBriefs, estado da arte 2025–2026 e resposta aos revisores

**Status em 2026-10-30, ~19h30:**
- Monografia recompilada: `pdflatex` + `bibtex` + `makeindex` + `pdflatex` ×2.
  - **0 erros**, **0 referências ou citações indefinidas**, nenhum overfull acima de 5 pt.
  - **117 páginas** (faixa exigida: 95–122).
- `pytest tests/test_springer_brief_artifacts.py`: **10/10**.
- Suíte completa: ver "Testes" abaixo.
- C18 continua em background (10 sementes). A monografia mostra as sementes já concluídas e se atualiza ao reexportar.

### Concorrência com o C18
- Os processos `run_f3_c18_fea_bo` (`bo 4` e `surrogate 2`) e os CSVs de `data/processed/f3_c18_runs/` não foram tocados.
- `run_f3_c18_fea_bo.report()` agora usa `completed_seeds()`: conta as sementes 0…k−1 em que a BO chegou a `N_ITER` e o CSV do surrogate existe.
  - Com k ≥ 2 usa `ddof = 1`; com k = 1, `ddof = 0`.
  - O Wilcoxon é calculado só com k ≥ 2 e diferenças não nulas; caso contrário, é NaN.
  - Grava `n_seeds` (concluídas) e `n_seeds_planned`.
  - Teste novo: `test_c18_completed_seeds_counts_only_leading_seeds_with_both_routes_finished`.
- `f3_c18_fea_bo.json` foi gerado com **k = 1** e o `truth.json` foi reconstruído.
- `test_truth_carries_the_f3_calculations` continua exigindo `n_seeds ≥ 10`, portanto **falha até o C18 terminar**. O teste não foi afrouxado.

### Cadeia de exportação (FUV v3.0)
- Backup: `backups/F7_T04_pre_springer_brief.tar.gz` (176 entradas).
- **`export_fuv_macros.py`:**
  - os macros de número único usam o caso de projeto `NOMINAL = guided_rails|payload_1p0kg` sobre C11/C15/C21 por apoio e massa;
  - `Clamp` lê `clamped_feet|payload_1p0kg`;
  - as constantes ELAS_ORTH passam a vir do **tensor convergido** do chassi (`f1_rve_studies.json` solve `x_star|96|1e-05`, via `deck_checks`) e não mais do RVE 192 com ε = 1e-3.
- **`export_artigo_I_artifacts.py`:** mesmo remapeamento. A tabela de modos usa a corrida Code_Aster v3.0 (`x_star_fuv_v30.json`).
- **`export_eaai_artifacts.py`:**
  - viés em `fuv_v30_converged_c_h`;
  - histórico `history_fuv_v21_rve192_eps1e-3`;
  - teste de réplicas `ensemble_level_k5` e `member_level_50_pseudo_replicated`;
  - C18 com média ± dp por rota, diferença pareada, curva anytime média, e o viés da frente em média, mínimo e máximo;
  - a tabela de tolerâncias é filtrada às perturbações de impressão.
- **`export_springer_brief_artifacts.py`:**
  - +185 macros (997 no total);
  - tabelas novas:
    - `tab_sota_2022_2026`;
    - `tab_baselines`;
    - `tab_resolved_vs_homogenized`;
    - `tab_supports` (3 apoios × 2 massas);
    - `tab_margins` (FS de análise da GSFC-STD-7000B, com `$> 100$` via `_ms`);
    - `tab_fatigue` (razão de tensões contra σₑ as-built);
    - `tab_wall_buckling`;
    - `tab_memorial`, com o rótulo "Rail under spring preload and 15 g inertia";
    - `tab_surrogate_ablation`, que **funde** a antiga `tab_ablation_full` (removida): três domínios de viés e cobertura ±2σ contra conformal;
    - `tab_benchmark` (C17 com 10 sementes + C18);
  - `tab_bias_rounds` lido direto de `truth`;
  - Apêndice A passa a usar a corrida `f7_x_star_rve96`;
  - listagens reduzidas a excertos.
- **`generate_real_fea_figures.py`:** esquema v3.0 e fontes ≥ 8.

### Figuras (≥ 8 pt impresso)
- `_save()` recorta a figura, ajusta a tela até a largura impressa (117 mm × fração) e **recusa** qualquer texto abaixo de 8 pt nesse tamanho. Teste: `test_margin_cells_and_figure_legibility_rules`.
- Figuras regeneradas:
  - `cell_patterns`, `crossing_design_map` (legenda abaixo), `surrogate_bias_ablation` (3 domínios + IC K = 5);
  - `benchmark_hypervolume`: removida a curva da BO no FEA, que tinha normalização diferente da do surrogate;
  - `tolerance_scatter`: (a) f₁ × c com a varredura da fronteira, 785,4 → 305,6 Hz; (b) f₁(t) cruzada × aberta;
  - `doe_density`, `homogenization_convergence`, `chassis_convergence`, `transmissibility_function`, `build_orientation`.
- Figuras novas: `analysis_chain_load_path.pdf` e `design_rules_flowchart.pdf`, em layout serpentina, conferido visualmente.

### Literatura (Crossref)
- 22 entradas novas em `references.bib`, com metadados conferidos em `api.crossref.org` (autores completos, título, periódico, volume, páginas, DOI): os 20 do ticket, mais Morris et al. 2024 (SPIE 13100) e Wang et al. 2024 (CJME 37:161).
- Mais `lei2018` (JASA 113:1094) e `vovk2005` (Springer, DOI 10.1007/b106715).
- **Correções em relação ao ticket e à revisão de literatura:**
  - *Acta Astronautica* 249:292–323 é de **Kostopoulos & Georgantzinos (2026)**;
  - Areda et al.: o Crossref inverte nome e sobrenome de Masui (corrigido à mão e comentado);
  - Rüddenklau et al.: impresso em 2026 (vol. 32);
  - Engel et al. 2025 é Engel, Al-Ketan & Jung, *Adv. Eng. Mater.* 27:2500332 (honeycomb re-entrante multimaterial). Não aparece em `REVISAO_LITERATURA_2025_2026.md`; foi resolvido por busca e descrito na tabela SOTA só pelo título.
- NASA-HDBK-7005 com número no título (ref. [11]).
- Guias do Falcon 9 Rideshare e do Vega C entram como `@manual`. São literatura cinzenta, **não verificáveis no Crossref**, e os anos foram informados sem conferência na fonte.

### Texto (Caps. 1–7, frontmatter, apêndices)
- **Cap. 1:**
  - nova Sec. 1.1 (posicionamento, Tab. 1.1 SOTA, Tab. 1.2 estabelecido × limites);
  - modelo de apoio com 3 casos;
  - 15 g como envelope, com os guias de lançadores;
  - Miles com W(f₁) = 0,139 g²/Hz na rampa descendente;
  - exemplo de Steinberg condensado;
  - nova Sec. 1.6.3 com critério de razão de tensões, Eq. `endurance_margin`;
  - tabela de requisitos e takeaways.
- **Cap. 2:**
  - Sec. 2.5.3 "Results" preenchida (o título vazio foi corrigido);
  - narrativa de cruzamento (M4): 52 % de células abertas e célula h = 25 mm; o regime cruzado vem da busca por rigidez específica;
  - gyroid com cisalhamento;
  - X-brace projetado; citação de bandgap.
- **Cap. 3:**
  - nova Sec. 3.5 de pós-processamento (Revisor 2):
    - empenamento ao cortar da placa: 0,111 mm no trilho com σᵣ ilustrativo de 20 MPa, metade da folga;
    - pó: abertura 175 × d₉₀;
    - anodizado: 12,5 % da folga por face e +1,7 % de rigidez;
  - fadiga com Soul/Tahmasbi/Bemani;
  - regra |c| > tolerância.
- **Cap. 4:**
  - cadeia aberta e posicionamento (Kostopoulos, Wang, Huang), com Fig. 4.1;
  - tensor convergido;
  - erro de malha combinado de 1,2 %;
  - frase duplicada removida;
  - Sec. 4.6 painel resolvido; Sec. 4.7 rigidez de guia, folga e ζ; Sec. 4.8 linhas de base.
- **Cap. 5:**
  - base convergida (G3: −8,77 % nas abertas);
  - Sec. 5.4.3 com Formulações A/B (Tab. 5.2) e o achado de que as variantes dominam x* em (m, f₁);
  - viés em 3 domínios com inferência K = 5 e conclusão moderada (G4);
  - conformal, Eq. `conformal`, com as ressalvas;
  - benchmark com 10 sementes; C18 multi-semente;
  - pesos do TOPSIS justificados como preferência.
- **Cap. 6** (seções finais movidas para o Cap. 7):
  - margens por apoio e massa;
  - fadiga como razão de tensões;
  - flambagem da parede pela tensão de família;
  - tolerâncias sobre a base convergida com a fronteira finita.
- **Cap. 7 (novo):** hipóteses, com H2 parcialmente confirmada pelas linhas de base; 8 regras com Fig. 7.1; limites; trabalho futuro (choque, martelo, cupons, gêmeo digital e SHM com Teloli, Wang 2026 e Mystkowska).
- **`main.tex`:** novo subtítulo e `\include` do Cap. 7.
- **Prefácio:** margens condicionadas ao apoio.
- **`ethics.tex`:** "Competing Interests and Use of Prior Work" com a coautoria da orientadora no AST e no EAAI e a relação com o TCC.
- **Apêndices:**
  - A e B reduzidos a excertos;
  - C renomeado para "Structural Integrity Report", com a flambagem da parede reescrita;
  - D sem nomes internos e sem "legacy/earlier drafts", com as figuras novas na proveniência.
- Removidas todas as menções a "earlier drafts". O teste `BANNED` passou a incluir `earlier draft`, `run_tcc_t01`, `frente_a`, `Integrity Memorial`, `F7-T0` e `Thirty-seed`.
- **`RESPONSE_TO_REVIEWERS.md`** reescrito ponto a ponto: G1–G5, M1–M6, menores, Foco 2, Revisores 1–3, com seção, tabela e página tiradas dos `.aux` do PDF compilado.

### Divergências e pendências
1. **C18 com k = 1 de 10 sementes.** Os números do C18 na monografia e na carta são parciais, e o `test_truth_json` fica vermelho até k = 10. Ao terminar:
   - rodar `python -m scripts.run_f3_c18_fea_bo report`;
   - rodar `build_truth_json` e as três exportações;
   - recompilar o PDF; as páginas citadas na carta podem mudar.
2. **A Formulação B não dirige uma nova otimização.** Foi avaliada sobre o DoE FEA, e isso está declarado na Sec. 5.4.3.
3. **"Pioneirismo em 100 % da literatura":** não foi afirmado assim. O texto diz que nenhum dos estudos revisados relata uma cadeia aberta verificada, o que é verificável. A coluna de solver da tabela SOTA marca "n.r." onde não há informação.
4. **O ticket cita a concordância Code_Aster de 3,5e-6;** a corrida v3.0 dá 7,2e-6, e é esse o valor usado.
5. **As entradas de pós-processamento (σᵣ, d₉₀, anodizado, E do óxido) são ilustrativas** (dict `POST`) e assim estão rotuladas no texto.
6. **Sem análise de sensibilidade global** (Revisor 3, item 7) nem ensaio físico: ficam como trabalho futuro.
7. **`measure_fea_walltime.py` continua com o RVE 48** (tempo histórico), e o texto da Sec. 4.9 diz isso.

### Testes (suíte completa)
- `pytest -q`: 212 passaram, 3 foram pulados e 3 falharam.
- Duas falhas eram de artefatos a jusante e foram corrigidas:
  - `test_psd_curves_reproduce_the_truth_responses`: o cache `artigo_I_psd_curves.json` ainda era do FUV v2.1. Foi movido para `backups/` e recalculado no C^H convergido.
  - `test_eaai_macros_are_rounded_truth_values`: o teste foi atualizado para o esquema v3.0, em que `eaaiXsProd*` passa a ser o x* na base do DoE, que agora é a convergida.
- Depois das correções, artigos e livro dão 19/19.
- **Única falha restante: `test_truth_carries_the_f3_calculations`**, que exige que o C18 termine as 10 sementes.
- O PDF final foi recompilado com 117 páginas e 0 erros, indefinidas ou overfull acima de 5 pt; as páginas citadas na carta não mudaram.

---

## F8-T01 — Propagação do FUV v3.0 e da literatura 2024–2026 para o TCC (UESC) e `monografia/`

**Status em 2026-10-30, ~20h40:**
- `Main.pdf` do TCC: pdflatex ×3, **0 erros**, **0 indefinidas**, **nenhum overfull acima de 5 pt**, **58 páginas**.
- `monografia/` sincronizado.
- Testes: `test_fuv_macros` 4/4; os testes do livro, do Artigo I, do EAAI e de `monograph_and_synthesis` somam 25 que passaram e 3 pulados (skips de branch preexistentes).
- C18 continua com k = 1 de 10 sementes; os processos e os CSVs não foram tocados, e o `report` não foi rerodado porque nenhuma semente nova terminou.
- Backup: `backups/F8_T01_pre_tcc.tar.gz`, com `Entregas-finais/03-TCC…` e `monografia/` antes da mudança.

### Macros (`scripts/export_fuv_macros.py` → `pacotes/fuv-v21.tex`, 529 macros)
- `_v3_macros()` reaproveita `_v3_spec` e `_v3_chassis_spec` do livro, renomeando `sb` → `fuv`. Um nome que já existe mantém a definição FUV v2.1, que é a mesma grandeza.
- Acrescenta:
  - `fuvBlMassRedPct` e `fuvBlFoneRatioEq`;
  - `fuvMilesW`;
  - `fuvExtN`;
  - réplicas: `fuvRep{Prod,Plain}EnsBias{,Lo,Hi}`, `fuvRepTest{A,B}Ens{Diff,T}`, `fuvRepK`;
  - `fuvProdCovTwo`;
  - a 5ª rodada de viés (`fuvBias E`).
- Testes novos:
  - `test_v3_macros_reuse_the_book_numbers`: 16 macros iguais aos do livro, e a redução de massa recalculada da `truth`;
  - `test_monografia_is_in_sync_with_the_tcc_deliverable`: todos os `.tex`/`.cls`, `Main.pdf` e `TCC_CubeSat_Auxetico_ABNT.pdf`.
- **Divergência do ticket:** a redução de massa é **41,6 %** (0,1672 contra 0,2863 kg), não 41,0 %. O ticket usou 0,1684 kg, que é a massa do chassi em 6061, e 0,2856 kg.

### Texto do TCC
- **Resumo e Abstract:** base convergida, painel resolvido (−6,2 %), linhas de base (−41,6 % de massa; 859 contra 385 Hz na mesma massa; X-brace com 991 Hz) e margens de parede condicionadas ao apoio (+3,89 / +9,06 / −0,58).
- **Cap. 1:** parágrafo sobre a lacuna de maturidade, com Kostopoulos & Georgantzinos 2026, Areda et al. 2025, Wang et al. 2025 e Rüddenklau et al. 2026.
- **Cap. 3:**
  - nota sobre Miles: PSD(f₁) = 0,139 g²/Hz na rampa descendente;
  - critério primário de fadiga por razão de tensões, Eq. `ms-endurance-rev`;
  - literatura de AlSi10Mg e treliças (Soul, Tahmasbi, Bemani, Engel, Zhao, Park);
  - metamodelos e conformal (Persia, Ezemba, Frey, Teloli, Zhang, Vovk, Lei).
- **Referências:** 18 entradas ABNT geradas das entradas do `references.bib` do livro já verificadas no Crossref, em ordem alfabética (38 → 56).
- **Cap. 4:**
  - 2 massas e 3 apoios, com a folga do P-POD e ζ de 1–5 %;
  - base convergida; a ressalva do RVE 48 foi removida;
  - painel resolvido, linhas de base e Formulação B (Eq. `formulacao-b`);
  - flambagem pela compressão média da família de parede;
  - fadiga por σₑ as-built.
- **Cap. 5:**
  - deslocamento do banco (G3);
  - `tab:res-optimo` com RVE 96 e ε = 1e-5;
  - nova Sec. 5.3.1 com Formulações A × B (`tab:res-formulacoes`) e o achado de que as variantes dominam x* em (m, f₁);
  - Sec. 5.3.2 sobre a fronteira de parede finita (785,4 → 305,6 Hz);
  - Sec. 5.4.1 com painel resolvido e linhas de base (`tab:res-baselines`);
  - rigidez das guias e folga: pés engastados com 0,139 mm, acima dos 0,098 mm a frio; guias elásticas com 1,04 mm;
  - `tab:res-apoios` com 3 apoios × 2 massas: f₁, δ₃σ, σ_parede, MS_parede e MSₑ;
  - fadiga com MSₑ como critério primário; a coluna 0,25/D − 1 ficou marcada como secundária;
  - memorial com o rótulo "pré-carga da mola e inércia de 15 g" e a flambagem de parede 13,5 / 25,4 / 2,0;
  - viés em 3 domínios, K = 5 sem pseudo-replicação, e conformal com cobertura de 0,68 → 1,000 / 0,975.
- **Cap. 6:**
  - **H1 = Parcialmente confirmada**;
  - linhas de critérios para margem condicionada, MSₑ e redução de massa;
  - contribuições;
  - limitações sem a ressalva do RVE 48;
  - trabalhos futuros sem as linhas de base e a BO, que já foram executadas, e com gêmeo digital e SHM (Teloli 2025; Wang 2026).

### Correção de formatação encontrada
- `pacotes/macros-cubesat.tex`: o `siunitx` agrupava também as decimais com `.`, imprimindo por exemplo "0,167.2" e "1,091.4" desde antes deste ticket.
- Acrescentei `group-digits = integer`.
- A mudança afeta todo o TCC (para melhor). Confirmado no PDF: "1,0914".

### Figuras e sincronização
- `generate_real_fea_figures <TCC>/figuras pt`: paridade, Pareto (todas as análises agora no C^H convergido) e PSD.
- `monografia/` recebeu `Main.tex`, os três diretórios de elementos, `pacotes/`, `figuras/`, `04-figuras/`, `Main.pdf` e `TCC_CubeSat_Auxetico_ABNT.pdf` (= `Main.pdf`).
- Diretórios que só existem em `monografia/` (`05-tabelas`, `06-quadros`, `07-Códigos`, `template_overleaf`, `PARAMETROS_CANONICOS.md`) foram preservados.

### Pendências
1. **C18 (k = 1):** o TCC não cita números do C18. Livro, artigos e `truth` serão atualizados quando o C18 terminar.
2. **Norma no TCC:** o Resumo e o Abstract ainda citam "GSFC-STD-7000A", enquanto o livro usa a 7000B. Não alterei porque a ficha de referências do TCC usa essa edição; precisa de decisão editorial.
3. **Tamanho dos macros do livro:** subiu para 1191, porque os `fuv*` v3.0 entram via Artigo I. É redundante, mas consistente.
- **Atualização (decisão do usuário):** "GSFC-STD-7000A" foi trocado por "GSFC-STD-7000B" em todo o TCC: Resumo, Abstract, siglas e Caps. 1–3, incluindo a legenda da figura da PSD. O citado "(NASA, 2013)" passou a "(NASA, 2021b)", e a entrada `nasa2013` (7000A) saiu das referências por não ter mais citação. O TCC recompilou com 58 páginas e 0 erros, indefinidas ou overfull acima de 5 pt, e `monografia/` foi ressincronizado.

---

## F9-T01 — Propagação do FUV v3.0 e da literatura 2024–2026 para o Artigo I (*Aerospace Science and Technology*)

**Status em 2026-10-30, ~20h40:**
- `Entregas-finais/02-Artigos-Cientificos/02-Aerospace-Science-and-Technology-Elsevier/main.pdf`: compilado (`pdflatex` + `bibtex` + `pdflatex` ×2) com **27 páginas**, **0 erros**, **0 referências/citações indefinidas**, nenhum overfull > 5 pt (`2.61 pt` no cabeçalho).
- `pytest tests/test_artigo_I_artifacts.py`: **6/6 passando**.
- **`scripts/export_artigo_I_artifacts.py`:**
  - Exporta `artigo_I_numbers.tex` e as tabelas `tab_homogenization_convergence.tex`, `tab_elastic_constants.tex`, `tab_modal_aster_verification.tex`, `tab_resolved_vs_homogenized.tex` (nova — M2: $N=16/32/48$ voxels/célula, $\Delta f_1 = -12,2 / -7,5 / -6,2\%$), `tab_boundary_conditions_sensitivity.tex` (G2, M1: 3 apoios $\times$ 2 massas + varredura $k_{\text{guide}} = 10^2\text{–}10^5\text{ N/mm}$ + folga P-POD nominal $0,200\text{ mm}$ / a frio $0,098\text{ mm}$), `tab_local_stress_and_fatigue.tex`, `tab_safety_margins.tex`, `tab_manufacturing_memorial.tex` (M5: fadiga por razão de tensão contra $\sigma_e = 61,8\text{ MPa}$ *as-built* de Marin + Murakami, flambagem de parede pela compressão média de família no RVE com fatores $13,5 / 25,4 / 2,0$, rótulo "Rail under spring preload and 15 g inertia", e `$> 100$` para margens triviais de trilho) e `tab_baselines.tex` (nova — G5: 5 linhas de base nos 3 apoios).
  - Figuras regeneradas com validação automática de fonte $\ge 8\text{ pt}$ na largura impressa.
- **Literatura e texto (`main.tex`, `references.bib`, `RESPONSE_TO_REVIEWERS.md`):**
  - 13 referências de 2024–2026 conferidas no Crossref incorporadas (`kostopoulos2026`, `georgantzinos2025`, `areda2025`, `wang2025`, `wang2024`, `morris2024`, `ruddenklau2026`, `soul2026`, `tahmasbi2025`, `bemani2025`, `engel2025`, `zhao2025`, `park2025`).
  - Narrativa de cruzamento reescrita (M4: 52 % de células abertas no DoE; célula aberta com $h = 25\text{ mm}$ cabe no painel) e varredura da fronteira de parede finita $c = h - 2l\sin\theta - t = 0$ incluída (M3: queda de $785,4\text{ Hz}$ para $305,6\text{ Hz}$).
  - `RESPONSE_TO_REVIEWERS.md` atualizado com mapeamento ponto a ponto de G2, G5, M1, M2, M3, M4 e M5.

---

## F9-T02 — Propagação do FUV v3.0 e da literatura 2025–2026 para o Artigo II (*Engineering Applications of AI*)

**Status em 2026-10-30, ~21h03:**
- `run_f3_c18_fea_bo report 10` e `build_truth_json` executados com **$k = 2$ sementes concluídas** do C18 (`bo_seed_00.csv` e `bo_seed_01.csv` pareadas com `surrogate_seed_00.csv` e `surrogate_seed_01.csv`; `surrogate` já tem 7/10 sementes prontas e `bo` está na semente `02`).
- `Entregas-finais/02-Artigos-Cientificos/03-Engineering-Applications-of-AI-Elsevier/main.pdf`: compilado (`pdflatex` + `bibtex` + `pdflatex` ×2) com **25 páginas**, **0 erros**, **0 referências/citações indefinidas**, nenhum overfull > 5 pt (`2.61 pt` no cabeçalho).
- `pytest tests/test_eaai_artifacts.py`: **4/4 passando**.
- **`scripts/export_eaai_artifacts.py`:**
  - Exporta `eaai-numbers.tex` (799 macros) e as tabelas:
    - `tab_c19_formulations.tex` (nova — G1: Formulação A vs. Formulação B controlada pela célula, $\Delta T = 5,2\%$, massa efetiva $1,7 \times 10^{-5}$);
    - `tab_c16_ablation.tex` (12 variantes no banco convergido RVE 96, $\varepsilon = 10^{-5}$ — G3);
    - `tab_c16_domains.tex` (nova — G4: viés em 3 domínios — em $\mathbf{x}^*$, nas $N = 20$ células cruzadas externas e nas $N = 40$ amostras externas — e cobertura bruta $\pm 2\sigma$ vs. *split-conformal* de validação, $0,68 \to 1,000$);
    - `tab_c16_replicates.tex` (nova — G4: inferência no nível de $K = 5$ ensembles independentes separada dos 50 pares de membros pseudo-replicados, com nota sobre o piso $p = 0,0625$ do Wilcoxon em $K = 5$);
    - `tab_c17_benchmark.tex` e `tab_c17_tests.tex` (M6: 10 sementes no substituto convergido);
    - `tab_c18_routes.tex` (M6: $k = 2$ sementes concluídas até a compilação, $\text{HV}_{\text{BO}} = 0,538 \pm 0,008$ vs. $\text{HV}_{\text{Sur}} = 0,527 \pm 0,006$, diferença pareada $+0,010 \pm 0,002$);
    - `tab_f3_tolerance_sensitivity.tex` (M3: 35 perturbações no banco convergido + tabela da varredura de $c = h - 2l\sin\theta - t = 0$, $785,4 \to 305,6\text{ Hz}$).
  - Figuras (`figures/cell_and_chassis.pdf`, `pareto_frontier.pdf`, `workflow.pdf`, `parity_plots.pdf`, `anytime_hypervolume.pdf`, `tolerance_boundary.pdf`) regeneradas com fontes $\ge 8\text{ pt}$.
- **Literatura, texto e ressincronização (`main.tex`, `references.bib`, `RESPONSE_TO_REVIEWERS.md`):**
  - 12 referências de 2025–2026 e calibração conformal incorporadas (`persia2025`, `ezemba2026`, `frey2025`, `teloli2025`, `zhang2025mipinn`, `wang2025voxel`, `huang2025mmc`, `kostopoulos2026`, `wang2026digitaltwin`, `mystkowska2025`, `vovk2005`, `lei2018`).
  - `RESPONSE_TO_REVIEWERS.md` atualizado para o FUV v3.0 cobrindo G1, G3, G4, M3 e M6 com seções, tabelas e páginas exatas do PDF de 25 páginas.
  - Exportadores `export_fuv_macros`, `export_artigo_I_artifacts`, `export_eaai_artifacts` e `export_springer_brief_artifacts` reexecutados após a atualização de `truth.json` ($k = 2$ sementes do C18), mantendo TCC, Artigo I, Artigo II e Monografia SpringerBriefs 100 % sincronizados com `truth.json`.


---

## Auditoria do C18 — FEA-in-the-loop BO × rota surrogate (2026-10-31, 05:15–05:55)

### Estado da execução
- **Os processos do C18 não estão mais rodando.**
- **Causa: o kernel matou um worker por falta de memória (OOM) às 02:56:51 de 31/10.**
  - `Killed process 401795 (python) … anon-rss:18407544kB`: um worker do pool `bo 4` com **18,4 GB** de RSS, em uma máquina de 31 GB.
  - O pool quebrou e o processo principal da BO terminou. O log da BO para às 02:53 sem traceback, porque o processo foi morto, não falhou.
- **Rota surrogate: 10/10 sementes completas** (terminou às 22:37 de 30/10).
- **Rota BO: 4 sementes completas** (0–3, 100 FEA cada).
  - **Semente 4 parcial:** 84 linhas, iterações 0–18 de 22. O lote da iteração 19 se perdeu antes de ser gravado.
  - **Sementes 5–9:** não iniciadas.
- **k = `completed_seeds()` = 4.** O `report 10` e o `build_truth_json` foram rerodados com k = 4.
- A retomada é segura: `run_bo` recomeça do maior `iteration` do CSV e passa direto pelas sementes completas.

### Diagnóstico do OOM
- **Tamanho do RVE: hipótese descartada.**
  - O maior RVE escolhido pela BO tem n_z = 1091 elementos na altura (pool da semente 4 ≤ 979). O pior caso do DoE tem n_z = 1590 (926 mil GDL) e ocupava cerca de 5,9 GB de pico.
  - Nenhum ponto da BO ultrapassa o máximo do DoE.
- **Vazamento progressivo: não reproduzido.**
  - Um worker isolado (`_init_worker` + `_evaluate`, mesmo caminho do pool, 2 threads) avaliou 12 projetos da semente 4 em sequência.
  - O RSS ficou estável em **1,86–1,92 GB** após cada avaliação.
  - Tempo por avaliação: 67–382 s, média de cerca de 168 s.
- **Conclusão:** o pico de 18,4 GB foi transitório, dentro de uma avaliação, e **a causa exata não foi identificada**. O teste mediu o RSS depois de cada avaliação, não o pico (VmHWM). Com 4 workers mais o processo principal (GP do qLogNEHVI com 4096 candidatos e 128 amostras MC), sobra pouca memória para um pico desse tamanho.
- **Mitigação recomendada para retomar:** 3 workers em vez de 4. Opcionalmente, `max_tasks_per_child` no `ProcessPoolExecutor` para reciclar os workers. O lote q = 4 passa a ter uma avaliação serializada, com custo extra estimado em menos de 30 % por iteração.

### Integridade dos dados (`data/processed/f3_c18_runs/`)
| Verificação | BO (sementes 0–4) | Surrogate (sementes 0–9) |
|---|---|---|
| Linhas | 100/100/100/100/84 | 100 cada (80 do DoE + 20 da frente) |
| Estrutura | 12 Sobol + lotes de 4; iterações 0..22 | `doe_subset` = sorteio `default_rng(seed)`, conferido |
| Duplicatas / NaN | 0 / 0 | 0 / 0 |
| Pontos dentro do pool Sobol da semente | 100 % | — |
| Pontos fora da caixa de referência | 0 | 0 |
| Viáveis (g0–g3 + `response_ok`) | 100 % | 81–92 |
| Faixa de f₁ (Hz) | 277–1543 | — |

### Resultado com k = 4 (`f3_c18_fea_bo.json`)
- **HV normalizado:**
  - BO: **0,5349 ± 0,0063** (0,5437 / 0,5317 / 0,5350 / 0,5291);
  - surrogate: **0,5191 ± 0,0178** (0,5316 / 0,5231 / 0,4929 / 0,5287).
- **Diferença pareada BO − surrogate:** +0,0158 ± 0,0182; a BO é melhor em 4 de 4 sementes.
- **Wilcoxon pareado: p = 0,125, que é o mínimo possível com n = 4** (bilateral). Com k = 4 o teste não tem como dar significância. A partir de 6 sementes o mínimo cai para 0,031, e com 10 para 0,002.
- **DoE completo + x\*** (231 FEA): HV 0,5284. A BO média passa desse valor por volta de 56 FEA.
- **Viés de f₁ na frente surrogate** (80 pontos validados): média +8,3 %, faixa **−21,4 % a +136,4 %**. Treinada com 80 linhas, a rede extrapola muito mal nas bordas da frente; o HV é calculado sobre valores de FEA, então isso não contamina a métrica.

### Achados de protocolo
1. **Confundimento na rota surrogate.**
   - `run_surrogate_route` chama `train_surrogate_model` com os defaults: λ_phys = 0,15, w_GA = 0,05 e **λ_mono = 0,1**. É a receita de produção, que o C16 mostrou viesar f₁ em x\* (−10 pp).
   - A comparação mede "BO contra surrogate com o prior viciado", e não contra o melhor surrogate disponível.
   - Os artigos e o livro precisam dizer isso. A alternativa é rodar um braço extra sem o prior (λ_mono = 0), o que custa 20 FEA por semente, cerca de 1 h por semente.
2. **O ponto ideal muda com k.** `ideal_common` inclui todas as sementes concluídas, então os HVs mudam um pouco cada vez que uma semente entra. Hoje o ideal é dominado pelo DoE (f₁ = 1542,9 Hz, T = 1,0644) e pela massa mínima (0,1502 kg). Os números finais só valem com k = 10.
3. **Constantes repetidas em `response_ok`:** 184 MPa (= 230/1,25), Basquin C = 1,2e20 e m = 6,8 estão escritos no código. Conferi que batem com `truth.json["material"]`, mas é uma cópia que pode divergir; o ideal é ler de `get_settings()`.
4. **Todos os pontos da BO são viáveis.** O pool já filtra g0–g3, e g4–g6 nunca são ativas neste espaço (o mesmo vale para o C19). A comparação, portanto, é sobre a qualidade da frente, não sobre viabilidade.
5. **Custo:** BO com 4 workers levou de 2,1 a 2,6 h por semente; a rota surrogate, cerca de 45 min por semente.

### Pendências e estimativa para fechar k = 10
- **Retomar só a BO:** `.venv/bin/python -m scripts.run_f3_c18_fea_bo bo 3`. Recomeça a semente 4 na iteração 19 e faz as sementes 5–9.
- **Estimativa:** cerca de 5,2 sementes × 2,5–3 h ≈ **13–16 h** com 3 workers.
- **Depois:**
  - rodar `report 10` → `build_truth_json`;
  - rodar as exportações FUV, Artigo I, EAAI e SpringerBriefs e recompilar os 4 documentos;
  - o `test_truth_json` volta a passar com k = 10.
- **Decisão pendente do usuário:** rodar ou não o braço surrogate sem prior (achado 1).

### Decisão do usuário (2026-10-31): 1B + 2A
- **1B — concluir as k = 10 sementes da BO:**
  - 3 workers e `max_tasks_per_child=4`, para reciclar os workers e conter os picos de memória que levaram ao OOM;
  - a retomada das sementes 4..9 e a esteira automática pós-C18 rodam no daemon PID 810988, iniciado fora desta sessão;
  - esta sessão não iniciou nenhum `run_f3_c18_fea_bo` nem tocou nos CSVs de `data/processed/f3_c18_runs/`.
- **2A — sem terceiro braço:**
  - não haverá braço surrogate sem o prior;
  - os textos (artigo EAAI, livro e TCC, onde houver menção ao C18) devem declarar que a rota surrogate usa a receita de produção (λ_phys = 0,15, w_GA = 0,05, **λ_mono = 0,10**);
  - consequência a declarar: a comparação BO × surrogate é contra um surrogate com o prior que o C16 mostrou viesar f₁ em x\*.

---

## Encerramento Definitivo do C18 (`k = 10/10` Sementes) e Sincronização Global (2026-10-31, 16:45)

- **Causa raiz do OOM de 18,4 GB RSS na iteração 19 da semente 4 corrigida em `src/analysis/scikit_fem_chassis_solver.py`:**
  - O candidato 3 da iteração 19 ($\theta = 77,96^\circ, t = 0,505\text{ mm}, l = 9,41\text{ mm}, h = 19,42\text{ mm}$) é uma célula aberta flexível que expandia a base modal até $k = 480$ modos ($m = 481$ com o resíduo estático), fazendo `np.real(np.trapezoid(h[:, None, :] * h.conj()[None, :, :] * psd, f, axis=-1))` alocar dois tensores `complex128` de $481 \times 481 \times 4000 = 14,80\text{ GB}$ cada ($29,6\text{ GB}$ temporários), além de refatorar `splu(k_ff)` até 6 vezes por chassi.
  - Substituída a integração de covariância modal por multiplicação matricial com pesos trapezoidais exatos (`((hr * wf) @ hr.T + (hi * wf) @ hi.T)` — $15\text{ MB}$ em vez de $29,6\text{ GB}$, diferença relativa $4,38 \times 10^{-16}$), reúso único de `lu = splu(k_ff)` via `OPinv` em `eigsh` e no resíduo estático, e `optimize=True` nos `np.einsum`.
- **Resultados finais do C18 ($k = 10/10$ sementes, `data/processed/f3_c18_fea_bo.json`):**
  - **BO (`qLogNEHVI` direto no FEA, 100 FEA/semente):** $\text{HV}_{\text{norm}} = 0,5351 \pm 0,0044$
  - **Rota Surrogate (`PG-ResNet` de produção + NSGA-II no mesmo custo, 80 DoE + 20 validações = 100 FEA/semente):** $\text{HV}_{\text{norm}} = 0,5261 \pm 0,0138$
  - **Diferença pareada ($\text{BO} - \text{Surrogate}$):** $+0,0090 \pm 0,0139$, BO superior em **7 de 10 sementes**, teste pareado de Wilcoxon bilateral $p = 0,0645$.
  - **Curva anytime da BO:** supera o DoE completo + $\mathbf{x}^*$ ($231$ FEA, $\text{HV} = 0,5284$) após $56$ avaliações FEA ($24\%$ do custo).
- **Sincronização global e testes (`pytest -q`):**
  - `truth.json`, os 4 exportadores (`export_fuv_macros`, `export_artigo_I_artifacts`, `export_eaai_artifacts`, `export_springer_brief_artifacts`), os 4 PDFs (`Monografia SpringerBriefs` 117 pp., `TCC UESC` 58 pp., `Artigo I AST` 27 pp., `Artigo II EAAI` 25 pp.) e as cartas `RESPONSE_TO_REVIEWERS.md` atualizados com $k = 10$.
  - Suíte completa `pytest -q`: **218 passed, 3 skipped, 0 failed (`100% green`)**.
