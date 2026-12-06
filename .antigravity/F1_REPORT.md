# Relatório F1 — Cálculos bloqueantes (plano mestre §7) + FUV v2.1

**Executor:** Claude Code · **Data:** 2026-10-18 · **Base:** commit `6d7f0b7` + F0 (nada commitado)
**Escopo:** C01, C02, C03, C08, C11, C12, C15, C19, C21. C22/C23 fora (decisão do usuário). Manuscritos **não** editados (fica para a F4).
**Verificação:** suíte `151 passed, 3 skipped` (1 aviso de depreciação do `torch.jit.script` num teste pré-existente). `truth.json` = **FUV v2.1**, regenerado por `scripts.build_truth_json`. Registro detalhado em `.antigravity/TICKETS.md` (Wave 3, F1 e F1.1).

---

## 1. Decisão do usuário aplicada (F1.1)

x\* passa a usar o **C^H convergido** (RVE com 192 elementos, amostragem com jitter, ε = 1e−3). Os valores da FUV v2 ficam como histórico:
- no `truth.json`: `x_star_fuv_v2_history`, `stress_and_fatigue_fuv_v2_history`, `F1_history_production_rve48`;
- em arquivo: `data/processed/*_production_rve48.json`.

A escolha do C^H fica num único lugar: `X_STAR_CH` em `scripts/run_f1_chassis_studies.py`.

| x\* (chassi 16×32, trilhos guiados, eixo z) | FUV v2 | **FUV v2.1** |
|---|---|---|
| ρ_voxel | 0,2308 | **0,2214** |
| Massa estrutural | 0,1686 kg | **0,1672 kg** |
| f₁, scikit-fem | 868,79 Hz | **866,43 Hz** (cluster quádruplo 866,43–866,57) |
| f₁, Code_Aster (deck ELAS_ORTH) | 868,788 Hz | **866,427 Hz**; 12 modos batem a 3,5×10⁻⁶ |
| G_rms / T (base 14,1) | 15,39 g / 1,0918 | **15,40 g / 1,0923** |
| σ₃σ macro (trilhos) | 1,718 MPa | **1,723 MPa** |
| σ_rms / ν₀ / α₂ | 0,573 / 968,5 / 0,677 | **0,574 MPa / 969,1 Hz / 0,677** |
| D em 120 s (Dirlik / Tovo-Benasciutti / banda estreita / Steinberg) | 1,77 / 1,59 / 2,34 / 2,33e−15 | **1,81 / 1,62 / 2,38 / 2,38e−15** |
| Erro do surrogate em f₁ | −8,28% | **−8,03%** (subestima) |

**Não refeito com o C^H novo:** DoE (230 amostras), surrogate e o NSGA-II/TOPSIS que escolheram x\*. Os três continuam com o C^H de produção (RVE 48, grade regular).

---

## 2. Bug de causa raiz encontrado (afeta C^H e ρ em todo o projeto)

`build_voxel_rve` amostrava cada voxel numa sub-grade regular. Paredes alinhadas com a malha (a parede vertical) sofrem *aliasing* coerente ao longo de toda a altura, então ρ e C^H **não convergem com a malha**.

| Célula | ρ exato (Monte Carlo, 8 milhões de pontos) | Grade regular, malhas 48 / 96 / 192 | Jitter, malhas 48 / 96 / 192 |
|---|---|---|---|
| x\* | 0,2216 | 0,2308 / 0,2186 / 0,2185 | 0,2226 / 0,2215 / 0,2214 |
| x₀ | 0,3606 | 0,3573 / 0,3572 / 0,3622 | 0,3605 / 0,3602 / 0,3604 |

- **Correção:** parâmetro `jitter_seed` (jitter estratificado). O padrão continua sendo a grade regular, para que os artefatos da FUV v2 sigam reproduzíveis.
- **Consequência:** o C^H de produção (RVE 48) **superestima ρ de x\* em +4,2%**. O DoE inteiro foi gerado com esse C^H.

---

## 3. Resultados por item (base FUV v2.1)

**C03 — Convergência do RVE (48/96/192, Richardson pelo método de Celik et al. 2008)**
- **x\*:**
  - E_z: 8,073 / 7,873 / 7,783 → extrapolado **7,71 GPa** (ordem p = 1,15)
  - ν_zx: 0,998 / 1,019 / 1,028 → extrapolado **1,036**
  - E_x: extrapolado 1,638 GPa
  - G_xz: extrapolado 2,544 GPa
- **x₀:**
  - E_z: extrapolado **14,17 GPa**
  - ν_zx: 1,959 / 2,033 / 2,063 → extrapolado **2,083**
  - E_x: extrapolado 0,865 GPa, mas com GCI de 6,2%
- **Célula não cruzada (h = 25 mm):** sem ordem monotônica em E_z e ν_zx.

**C02 — Sensibilidade à fase vazia ε (malha 96; ε = 1e−3 / 1e−4 / 1e−5)**

| Célula | E_x (GPa) | G_xz (GPa) | ν_zx |
|---|---|---|---|
| x\* (insensível) | 1,683 / 1,581 / 1,571 | 2,561 / 2,534 / 2,532 | 1,019 / 1,058 / 1,062 |
| x₀ (−16% em E_x) | 0,948 / 0,809 / 0,795 | 1,436 / 1,260 / 1,241 | 2,033 / 2,257 / 2,282 |
| **Não cruzada** | 0,170 / 0,029 / 0,014 | 0,072 / 0,012 / 0,004 | **−1,54 / −5,01 / −6,13** |

**Conclusão:** o "ν_zx = −1,48" da FUV é um **artefato de ε = 1e−3**. A célula não cruzada é dominada por flexão, e o valor tende ao −8,04 da teoria de vigas à medida que ε diminui.

**C01 — C^H(x\*) completo**
- **Positividade:** simétrico positivo definido nas três malhas (menor autovalor 1,57 GPa na 192); determinante de Lempriere Δ = 0,683.
- **Parte descartada pelo deck ortotrópico:** 9,0×10⁻⁵.
- **ELAS_ORTH na malha 192 (MPa):**
  - E_L 1655, E_T 15109, E_N 7783
  - NU_LT 0,036, NU_LN 0,219, NU_TN 0,330
  - G_LT 1699, G_LN 2549, G_TN 4355
- **V20:** o deck já usava as constantes homogeneizadas; o 0,33 não era assumido. NU_TN = 0,33 sai como **resultado**, porque as paredes são invariantes na espessura do painel.
- **Efeito do C^H em x\*:**
  - malha 48 → 192: f₁ 868,79 → 866,43 Hz (−0,27%)
  - ε = 1e−5 (malha 96): f₁ 859,33 Hz (−1,2%)

**C12 — Convergência do chassi em x\***
- f₁ nas malhas 8×16 / 12×24 / 16×32 / 24×48: 933,91 / 878,62 / 866,43 / 860,24 Hz.
- Richardson nas três malhas finas: p = 3,04, **f₁ extrapolada = 857,69 Hz**, GCI de 0,37% na 24×48.
- A malha de produção (16×32) fica **+1,0%** acima do valor extrapolado.
- T e σ₃σ convergidos: extrapolados 1,0931 e 1,725 MPa.
- A malha de produção tem **1 elemento P2 na espessura de 1,6 mm**. Com 2 e 3 camadas: 865,17 e 864,95 Hz (−0,17%).

**C08 — Três eixos de excitação, com condições de contorno explícitas**
- *Trilho guiado:* DZ = 0 nos pés e DX/DY = 0 nas faces das guias.
- *Pé engastado:* DX = DY = DZ = 0 só nos pés.

| Caso | f₁ (Hz) | T | σ₃σ (MPa) | D (120 s) |
|---|---|---|---|---|
| Guiado, x/y | 866,43 | 1,0029 | 1,085 (quadros) | 8,8e−17 |
| Guiado, z | 866,43 | 1,0923 | 1,723 (trilhos) | 2,4e−15 |
| Pé engastado, x/y | **646,49** | **3,812** | **37,64** (trilhos) | 2,0e−6 |
| Pé engastado, z | 646,49 | 1,0924 | 1,714 | 2,3e−15 |

**C11 — Tensão local nas hastes (V10)**
- **O eixo que governa é o lateral, não o z:** Σ₃σ nos painéis vale 1,023 MPa (x/y) contra 0,247 MPa (z).
- **Cota Σ/ρ·K_t** (K_t = 5): **23,10 MPa**.
- **Localização pelo RVE** (C_s·A_v·E em voxels sólidos): **12,65 / 13,69 MPa** nas malhas 96 / 192.
  - Fator ~12 sobre Σ.
  - O pico cresce com o refino (canto de voxel); o percentil 99 fica em ~7,5 MPa.
- **Fadiga local em 120 s:** D = 9,7e−8 (cota) / 2,8e−9 (RVE).
- A cota "≤ 8,59 MPa" da FUV (K_t aplicado à tensão dos trilhos) está **superada**.

**C15 — Margens com fatores de segurança lidos nas próprias normas**
- **NASA-STD-5001B w/Change 3, Tabela 1 (metálicos):**
  - prototype: ruptura 1,4 / escoamento 1,0
  - protoflight: ruptura 1,4 / escoamento 1,25
  - §4.1.2.3 [FSR 16]: **não há fatores numéricos "no-test"**; são critérios do projeto, aprovados pela Technical Authority.
  - Nenhum fator específico para manufatura aditiva.
- **GSFC-STD-7000B, Tabela 2.2-3:**
  - random/acústico, metálico: **1,6 escoamento / 1,8 ruptura** mesmo com ensaio, aplicados ao pico 3σ;
  - nota 3 (qualificação só por análise): **2,0 / 2,6**.
- O "no-test 1,6/2,0" do plano mistura esses dois conjuntos.
- **Margens (escoamento / ruptura)** por conjunto de fatores:

| Tensão | 5001B protoflight | 7000B random | 7000B só análise |
|---|---|---|---|
| Trilhos, 1,723 MPa | +105,8 / +140,0 | +82,5 / +108,7 | +65,8 / +74,9 |
| Hastes, cota 23,10 MPa | +6,96 / +9,51 | +5,22 / +7,18 | **+3,98** / +4,66 |
| Hastes, RVE 13,69 MPa | +12,4 / +16,8 | +9,50 / +12,8 | +7,40 / +8,56 |
| Sensibilidade: pé engastado lateral, 37,64 MPa | — | — | +2,06 |

- **Menor margem do caso de projeto: +3,98.**

**C19 — Não dominância e TOPSIS sobre os dados do FEA**
- x\* é **não dominado** entre as 230 amostras do FEA (nenhuma o domina; a frente tem 37 pontos).
- TOPSIS com pesos (0,35; 0,45; 0,20):
  - sobre 189 amostras viáveis + x\*: **14º de 190**;
  - sobre a frente de Pareto do FEA: **4º de 32**.
- Sensibilidade aos pesos (171 vetores): x\* **nunca fica em 1º**; fica entre os 5 primeiros em 30% dos casos.
- *Ressalva:* x\* (C^H novo) é comparado com o DoE (C^H de produção). A comparação na mesma base está no arquivo `_production_rve48`.

**C21 — Memorial de x\***
- **Overhang (V05):**
  - Chassi em pé: hastes a 48,6°, paredes a 90° → passa.
  - **Orientação de 45° (a da figura do TCC):** uma família de hastes dos painéis y fica a **3,6°** da placa em x\* (20,8° em x₀) → **exige suporte**.
- **Quase-estático, 2,00 kg e ±15 g (FEA, carga útil de 1,831 kg distribuída nos trilhos):**
  - eixo z: trilhos 0,971 MPa, quadros 0,534 MPa, hastes 1,69 MPa (RVE) / 3,05 MPa (cota);
  - eixos laterais: hastes 0,98 / 1,76 MPa.
- **Analítico dos trilhos:** 1,156 MPa com mola de 40 N e 1,210 MPa com 55,6 N.
- **Flambagem:**
  - comprimento livre real da haste: 9,21 mm (x\* mal cruza: h/l = 1,4961 contra 2 sin θ = 1,4992);
  - FS de Euler: 385 nas hastes inclinadas e **96 nas paredes verticais** (verificação nova).
- **Helicoil M3:** capacidade 5065 N contra 147 N por ressalto → **MS = +23,6**.

---

## 4. Divergências em relação ao plano e decisões para o orquestrador

1. **Malha da FUV:** os números de x\* vêm da malha de produção 16×32. O valor extrapolado é 857,7 Hz (−1,0%). Somando o efeito de ε (−1,2%), f₁ ficaria perto de **847 Hz**; isso é estimativa, não cálculo conjunto. Decidir se a FUV cita a malha de produção com GCI declarado ou o valor extrapolado.
2. **Não cruzada:** **ν_zx = −1,48 não pode ser citado como convergido.** Decidir entre ε → 0 (com extrapolação) ou declarar a dependência de ε.
3. **ε em geral:** ε = 1e−3 não converge nas direções flexíveis. Decidir se o padrão passa a ser ε ≤ 1e−5.
4. **Orientação de 45°:** contradiz a restrição g1 (θ ≥ 45° medido da horizontal pressupõe construção em pé). Revisar a figura de manufatura e o texto de DfAM.
5. **Fatores de segurança:** "1,6/2,0 NASA-STD-5001" sai de todas as obras. Usar 5001B Tabela 1 + GSFC-STD-7000B Tabela 2.2-3 (random 1,6/1,8; só análise 2,0/2,6).
6. **V10:** o caso que governa a tensão local é a excitação **lateral**. A frase "cota local ≤ 8,59 MPa" sai.
7. **V12:** o código usa ρ_s = 2680 kg/m³; o plano pede 2670. Não alterado.
8. **TOPSIS:** sobre os dados do FEA, não escolhe x\*. O texto deve dizer que x\* foi selecionado sobre a frente do *surrogate*.
9. **C08:** o pé engastado lateral (T = 3,8; σ = 37,6 MPa) mostra que a conclusão "não isola, tensões ínfimas" depende das guias do P-POD. Declarar isso.

---

## 5. Arquivos

- **Código:**
  - `src/analysis/mesh_convergence.py` (novo)
  - `src/analysis/strut_localization.py` (novo)
  - `src/analysis/bloch_floquet.py`: `void_ratio`, `jitter_seed`, `strain_localization`
  - `src/analysis/scikit_fem_chassis_solver.py`: eixo de excitação, apoio, σ por região, `keep_fields`
  - `src/analysis/chassis_fea_interface.py`: `excitation_axis`, `support`, `n_through_thickness`
  - `src/analysis/code_aster_runner.py`: `orth_constants`, `orth_stiffness`, guarda de apoio
  - `src/analysis/quasi_static_checks.py`: comprimento livre e parede vertical
  - `src/core/geometry.py`: `member_overhang_angles`, `inclined_strut_free_length`
  - `src/optimization/nsga2_optimizer.py`: `topsis_closeness`, com refatoração sem mudança de comportamento
- **Scripts:**
  - `scripts/run_f1_rve_studies.py`, `run_f1_chassis_studies.py`, `run_f1_c01_code_aster.py`, `run_f1_x_star_update.py`
  - `scripts/run_f1_c11_local_stress.py`, `run_f1_c15_margins.py`, `run_f1_c19_nondominance_topsis.py`, `run_f1_c21_memorial.py`
  - `scripts/build_truth_json.py`
- **Artefatos:** `data/processed/f1_*.json`, `x_star_fuv_v21.json`, `*_production_rve48.json`, `f1_rve_studies_regular_subgrid.json`, `data/code_aster/f1_c01_rve192/`.
- **Testes:** `tests/test_f1_calculations.py` (17) e `tests/test_truth_json.py` (2).
- **Reprodução:** comandos e ordem de execução na seção "Reproducibility (FUV v2)" do `README.md`.

## 6. Não verificado / riscos

- **NASA-STD-6030:** não consultada.
- **Helicoil:** diâmetro STI de 3,65 mm e fator de área de cisalhamento de 0,5 são estimativas (marcadas no código).
- **Pré-carga da mola do P-POD:** sem fonte; 40 N e 55,6 N reportados lado a lado.
- **Localização:** o pico por voxel tem singularidade de canto; a localização foi feita com o C^H da malha 192 e a malha de localização 96/192.
- **Ruff:** o repositório tem dívida antiga de lint nos arquivos legados; os arquivos novos estão limpos.
- **Textos:** figuras e manuscritos ainda citam 868,79 Hz e os valores da FUV v2.
