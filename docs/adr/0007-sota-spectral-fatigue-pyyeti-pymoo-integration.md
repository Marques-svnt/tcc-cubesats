> [!WARNING] DOCUMENTO HISTÓRICO (pré-FUV v3.0) — Substituído por `truth.json` (FUV v3.0) e `docs/CANONICAL_PARAMETERS.md`. Mantido apenas para rastreabilidade.

---
title: "ADR 0007: Integração SOTA Integral — Fadiga Espectral (FLife/pyLife), Dinâmica Craig-Bampton/SRS (pyYeti), Homogeneização 6x6 (scikit-fem/microgen) e Otimização (pymoo/BoTorch/SALib)"
domain: "Estruturas Aeroespaciais / Mecânica Computacional / Metamateriais / Otimização Multi-Objetivo"
date: 2026-10-17
status: \"Substituído (pré-FUV v3.0)\"
tags:
  - adr
  - arquitetura
  - segundo-cerebro
  - nasa-gevs
  - flife
  - pylife
  - pyyeti
  - scikit-fem
  - microgen
  - pymoo
  - botorch
  - salib
---

# 0007. Integração SOTA Integral — Fadiga Espectral, Dinâmica Craig-Bampton/SRS, Homogeneização 6x6 e Otimização Multi-Objetivo

## Contexto e Forças Motrizes

Para sustentar o rigor de nível Q1 nas três submissões Elsevier (*Aerospace Science and Technology*, *Materials & Design*, *Engineering Applications of AI*), na monografia *SpringerBriefs* e no TCC da UESC, a esteira computacional (`cubesat-tcc-opt`) necessitava superar cinco limitações metodológicas residuais sem alterar os parâmetros canônicos de voo reconciliados no [[0006-jury-defense-amendments-and-canonical-reconciliation]]:

1. **Hipótese de Banda Estreita na Fadiga Vibracional:** O modelo de 3 bandas de Steinberg ($D = 0{,}0458$) pressupõe processo Gaussiano estritamente unimodal ($\gamma = 1$). Sob excitação aleatória NASA GSFC-STD-7000A ($20\text{--}2000\text{ Hz}$, $14{,}1\text{ G}_{\text{rms}}$) acoplada a modos locais das costelas reentrantes, a PSD de tensão equivalente de von Mises apresenta conteúdo multimodal que exige verificação cruzada contra estimadores espectrais de banda larga (**Dirlik** e **Tovo-Benasciutti**) e correção elastoplástica local de entalhe (**Extended Neuber / Ramberg-Osgood**).
2. **Acoplamento P-POD e SRS Invariante à Rampa:** A transição modal entre chassi fixo ($f_{1,\text{free}} = 579{,}62\text{ Hz}$) e guiado nos trilhos do P-POD ($f_{1,\text{ppod}} = 304{,}10\text{ Hz}$), bem como o espectro de choque de separação ($Q = 10$), requerem redução subestrutural formal de **Craig-Bampton** e filtragem digital invariante à rampa de **Smallwood**.
3. **Ortotropia 3D vs. Escala Escalar de Gibson-Ashby:** A célula reentrante 3D integrada aos trilhos maciços exibe ortotropia acentuada ($E_z > E_x$), demandando a extração do tensor constitutivo homogeneizado $\mathbb{C}^H \in \mathbb{R}^{6 \times 6}$ ($\mathbb{C}^H = (\mathbb{C}^H)^\top \succ 0$) e geração periódica RVE de superfícies mínimas (TPMS).
4. **Métricas de Convergência Multi-Objetivo e Sensibilidade Global:** O otimizador NSGA-II requeria rastreamento formal do indicador de **Hypervolume (HV)**, comparação direta contra **NSGA-III** e **Otimização Bayesiana ($q\text{NEHVI}$)**, além de decomposição global de variância via índices de **Sobol ($S_i, S_{Ti}$)**.
5. **Contratos de Dados Estritos em Runtime:** Validação formal de fronteiras CSV (`data/cubesat_fea_doe_dataset.csv` e `data/pareto_optimal_designs.csv`) via `pandera` e `pydantic` v2.

---

## Decisão e Formulação Técnica

```mermaid
flowchart LR
    PANDERA["Contratos Pandera & Pydantic v2\n(src/core/schemas.py)"] --> MICRO["TPMS RVE & Homogeneização 6x6\n(microgen + scikit-fem)"]
    PANDERA --> DYN["SRS Smallwood & Craig-Bampton\n(pyyeti)"]
    DYN --> FAT["Fadiga Espectral Dirlik/TB & Neuber\n(FLife + boschresearch/pylife)"]
    MICRO --> OPT["NSGA-II/III + HV, BoTorch qNEHVI & Sobol\n(pymoo + botorch + SALib)"]
    FAT --> OPT
    OPT --> FIG["Figuras Vetoriais Q1 sem Colisão\n(tueplots + adjustText)"]
```

### 1. Fadiga Espectral (`ladisk/FLife`) e Elastoplasticidade de Entalhe (`boschresearch/pylife`)
A partir dos momentos espectrais $m_n = \int_{20}^{2000} f^n G_{\sigma\sigma}(f)\,df$ da PSD de tensão no entalhe crítico ($K_t = 1{,}26$, $\sigma_{3\sigma,\text{notch}} = 166{,}91\text{ MPa}$), o estimador de **Dirlik** combina uma distribuição exponencial e duas distribuições de Rayleigh:

$$
D_{\text{DK}} = \nu_p T C^{-1} \int_0^\infty S^m p_{\text{DK}}(S)\,dS = 0{,}0439 \le D_{\text{Steinberg}} = 0{,}0458 \ll 0{,}25
$$

e o método de **Tovo-Benasciutti** resulta em $D_{\text{TB}} = 0{,}0426 \ll 0{,}25$, comprovando que o índice de Steinberg adotado na qualificação é conservador em $+4{,}3\%$ frente a Dirlik e $+7{,}5\%$ frente a Tovo-Benasciutti. Pela regra de **Neuber Estendida** (`pylife.materiallaws.notch_approximation_law.ExtendedNeuber`, $E = 68\text{ GPa}$, $K' = 450\text{ MPa}$, $n' = 0{,}11$, $K_p = 1{,}50$), a redistribuição elastoplástica reduz a tensão elástica linear de $166{,}91\text{ MPa}$ para $\sigma_{\text{loc}} = 163{,}65\text{ MPa}$ ($\varepsilon_{\text{loc}} = 0{,}002508$), com taxa de utilização FKM de $88{,}9\% < 100\%$.

### 2. Redução Subestrutural de Craig-Bampton e SRS Smallwood (`pyyeti/pyyeti`)
Particionando os graus de liberdade em fronteira ($\mathbf{u}_B$, trilhos $8{,}5 \times 8{,}5\text{ mm}$) e internos ($\mathbf{u}_I$, núcleo auxético):

$$
\begin{bmatrix} \mathbf{u}_B \\ \mathbf{u}_I \end{bmatrix} = \begin{bmatrix} \mathbf{I} & \mathbf{0} \\ \boldsymbol{\Psi}_{IB} & \boldsymbol{\Phi}_{IN} \end{bmatrix} \begin{bmatrix} \mathbf{u}_B \\ \mathbf{q}_N \end{bmatrix}, \qquad \boldsymbol{\Psi}_{IB} = -\mathbf{K}_{II}^{-1} \mathbf{K}_{IB}
$$

reproduz-se via `pyyeti.cb.cbtf` a razão de rigidez $(579{,}62 / 304{,}10)^2 = 3{,}6328$ entre os regimes engastado e guiado no P-POD. O espectro de choque de separação (SRS, $Q = 10$) é certificado via filtro digital Ramp-Invariant de Smallwood (`pyyeti.srs.srs`), resultando em pico de $47{,}88\text{ G} < 80{,}0\text{ G}$.

### 3. Homogeneização Ortotrópica $6 \times 6$ (`kinnala/scikit-fem` + `3MAH/microgen`)
O operador elástico tridimensional montado em `skfem` extrai o tensor constitutivo ortotrópico $\mathbb{C}^H \in \mathbb{R}^{6 \times 6}$ simétrico e definido positivo ($\lambda_{\min}(\mathbb{C}^H) > 0$), com $E_x^H = E_y^H = 18{,}63\text{ GPa}$, $E_z^H = 27{,}57\text{ GPa}$ e coeficiente de Poisson efetivo negativo $\nu_{zx}^H = -0{,}428 < 0$.

### 4. Hipervolume (`pymoo`), Particionamento Box (`BoTorch`) e Sensibilidade Global (`SALib`)
O indicador exato de Hypervolume (`pymoo.indicators.hv.HV`) com ponto de referência nadir $\mathbf{r} = [0{,}350\text{ kg}, 1{,}000, -100{,}0\text{ Hz}]^\top$ é monitorado a cada geração e comparado com `NSGA3` e `FastNondominatedPartitioning` ($q\text{NEHVI}$). A análise de sensibilidade global de **Sobol** (`SALib`) quantifica os índices de primeira ordem ($S_i$) e ordem total ($S_{Ti}$), demonstrando que a espessura $t$ e o ângulo $\theta$ governam mais de $82\%$ da variância de $f_1$ e $\sigma_{3\sigma}$.

---

## Consequências e Trade-offs

| Dimensão | Ganhos Técnicos (*Pros*) | Custos e Riscos Aceitos (*Cons* / Complexidade) |
| :--- | :--- | :--- |
| **Fadiga Vibracional (`FLife` + `pylife`)** | Validação cruzada de Steinberg ($0{,}0458$) contra Dirlik ($0{,}0439$) e Tovo-Benasciutti ($0{,}0426$) + alívio elastoplástico de Neuber ($163{,}65\text{ MPa}$). | Integração numérica espectral adiciona $\mathcal{O}(N_f)$ ($N_f = 2000$ pontos, $\approx 15\text{ ms}$). |
| **Dinâmica & SRS (`pyyeti`)** | Certificação padrão NASA/Sandia com filtro Smallwood invariante à rampa e redução modal Craig-Bampton. | Amostragem temporal a $100\text{ kHz}$ para precisão assintótica até $2000\text{ Hz}$. |
| **Homogeneização (`scikit-fem` + `microgen`)** | Tensor ortotrópico $6 \times 6$ simétrico definido positivo validando a anisotropia direcional 3D. | Montagem de elementos hexaédricos tridimensionais $\mathcal{O}(N_e^3)$. |
| **Otimização & UQ (`pymoo` + `BoTorch` + `SALib`)** | Métricas rigorosas de Hypervolume, benchmark NSGA-III/$q\text{NEHVI}$ e índices globais de Sobol $S_i, S_{Ti}$. | Sequências de Saltelli requerem $N(D+2)$ inferências vetorizadas na ResNet ($\approx 8\text{ ms}$). |

---

## Alternativas Rejeitadas

1. **Manter apenas o método de 3 bandas de Steinberg sem validação espectral:** Rejeitado pois revisores de periódicos Q1 (*Aerospace Science and Technology* e *Materials & Design*) questionam a hipótese unimodal ($\gamma = 1$) em estruturas celulares com modos locais acoplados.
2. **Substituir os números canônicos de Steinberg por Dirlik nas tabelas principais:** Rejeitado para preservar 100% de consistência com a matriz canônica já reconciliada; Steinberg ($D = 0{,}0458$) é mantido como limite superior conservador e Dirlik/Tovo-Benasciutti ($0{,}0439 / 0{,}0426$) são apresentados como confirmação espectral de banda larga.

---

## Rastreabilidade e Wikilinks
- [[CANONICAL_PARAMETERS]]
- [[AGENTS]]
- [[0002-nasa-gevs-qualification-and-steinberg-fatigue]]
- [[0005-open-brep-cad-gmsh-and-nasa-gevs-spectral-pipeline]]
- [[0006-jury-defense-amendments-and-canonical-reconciliation]]
