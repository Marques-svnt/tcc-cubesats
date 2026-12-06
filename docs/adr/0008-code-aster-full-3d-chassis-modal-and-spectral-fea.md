---
title: "ADR 0008: Qualificação Estrutural Física 3D em Code_Aster 17.4.0 e scikit-fem — Erradicação de Proxies Analíticos e Fechamento de Ciclo FEA"
domain: "Estruturas Aeroespaciais / Mecânica Computacional / Qualificação NASA GEVS / Dinâmica Estrutural"
date: 2026-10-18
status: "Aceito"
tags:
  - adr
  - arquitetura
  - segundo-cerebro
  - code-aster
  - scikit-fem
  - nasa-gevs
  - dyna-alea-modal
  - calc-modes
---

# 0008. Qualificação Estrutural Física 3D em Code_Aster 17.4.0 e scikit-fem

## Contexto e Forças Motrizes

A auditoria técnica da esteira computacional `cubesat-tcc-opt` revelou que os resultados dinâmicos do módulo `open_fea_kernel.py` dependiam de fórmulas analíticas calibradas com saturação artificial rígida (*clamping*):

$$
f_1 = 579{,}62 \cdot \sqrt{\dots} \quad \text{ou} \quad 312{,}40 \cdot \sqrt{\dots}
$$
$$
T = \operatorname{clamp}\left(0{,}20 \cdot \sqrt{\frac{0{,}613}{t}} \cdot \frac{65{,}75}{\theta}, 0{,}12, 0{,}95\right)
$$
$$
\sigma_{3\sigma} = 132{,}47 \cdot \left(\frac{G_{\text{rms}}}{2{,}815}\right)
$$

Como consequência:
1. O valor de transmissibilidade $T = 0{,}120$ atribuído ao candidato ótimo canônico (`OpenCand_001` / `#28`) era simplesmente o piso do *clamp*, sem respaldo em análise de resposta em frequência (FRF).
2. O modelo substituto de redes neurais (`PhysicsGuidedLoss`) foi treinado sobre esse conjunto sintético (`calibrated_proxy`), transmitindo os artefatos da proxy para o algoritmo NSGA-II e para o método de decisão TOPSIS.
3. Para garantir defensabilidade inquestionável perante bancas de doutorado e pareceristas de periódicos Q1 (*Aerospace Science and Technology*, *Materials & Design*, *Engineering Applications of AI*), é imperativo que a qualificação estrutural do chassi 1U sob vibração aleatória da NASA GEVS ($14{,}1\text{ G}_{\text{rms}}$, $20\text{--}2000\text{ Hz}$) e carga útil de $1{,}0\text{ kg}$ seja resolvida por elementos finitos genuínos tridimensionais, eliminando qualquer proxy ou constante fixa.

---

## Decisão e Formulação Técnica

Adota-se o solver open-source de alta fidelidade **Code_Aster 17.4.0** (desenvolvido pela EDF), executado em contêiner Docker (`simvia/code_aster:stable`) integrado ao sistema hospedeiro via wrapper de linha de comando (`run_aster` / `code_aster` em `~/.local/bin/`), com solver equivalente rápido em **scikit-fem** para triagens de alta cadência e validação cruzada.

```mermaid
flowchart TD
    A["Parâmetros Geométricos (θ, t, l, h)"] --> B["Homogeneização 3D RVE (bloch_floquet.py)\nTensor CH 6x6"]
    B --> C["Montagem do Modelo 3D do Chassi 1U\n(4 Painéis Anisotrópicos CH + 4 Trilhos AlSi10Mg)"]
    C --> D["Carga Útil Concentrada (1.0 kg)\nAcoplamento RBE3 / LIAISON_SOLIDE nos Bosses M3"]
    D --> E["Condições de Contorno P-POD\nBase Z=0 engastada axialmente + Guia nos Trilhos"]
    E --> F["Code_Aster CALC_MODES (Lanczos/Sorensen)\nK φ = ω² M φ → Frequências Naturais f1..f10"]
    F --> G["Code_Aster DYNA_ALEA_MODAL\nSuperposição Modal sob PSD NASA GEVS (14.1 Grms, ζ=0.02)"]
    G --> H["Respostas Físicas Reais:\nGrms, T = Grms / 14.1, σ3σ, Margens de Segurança"]
    H --> I["Fadiga Espectral Multi-Método\n(FLife + pylife: Dirlik, Tovo-Benasciutti, Steinberg)"]
```

### 1. Formulação do Problema de Autovalor Modal (`CALC_MODES`)
A estrutura desacoplada do chassi é discretizada em elementos finitos tridimensionais, satisfazendo a equação diferencial de autovalor generalizado:

$$
\left(\mathbf{K} - \omega_i^2 \mathbf{M}\right) \boldsymbol{\phi}_i = \mathbf{0}, \qquad i = 1, \dots, m
$$

onde $\mathbf{K}$ e $\mathbf{M}$ são as matrizes globais de rigidez e massa montadas pelo Code_Aster (`ASSEMBLAGE(OPTION='RIGI_MECA')` e `ASSEMBLAGE(OPTION='MASS_MECA')`). A massa concentrada da carga útil $m_{\text{payload}} = 1{,}0\text{ kg}$ é introduzida via elemento pontual de inércia (`DIS_T` / `DISC_TR`) e kinematicamente distribuída entre os 4 insertos M3 de fixação da pilha PC/104 (`LIAISON_SOLIDE`).

### 2. Dinâmica Espectral de Vibração Aleatória (`DYNA_ALEA_MODAL`)
Sob excitação de base imposta pela PSD de qualificação da NASA GSFC-STD-7000A $S_{a0}(f)$ ($14{,}1\text{ G}_{\text{rms}}$, $20\text{--}2000\text{ Hz}$), a matriz de densidade espectral de potência da resposta de tensão e deslocamento em coordenadas generalizadas $\mathbf{q}(t)$ é calculada por superposição modal:

$$
\mathbf{S}_{\mathbf{q}}(\omega) = \mathbf{H}(\omega) \boldsymbol{\Gamma}^\top \mathbf{S}_{\mathbf{u}_b}(\omega) \boldsymbol{\Gamma} \mathbf{H}^*(\omega)
$$

onde $H_{j}(\omega) = \frac{1}{\omega_j^2 - \omega^2 + 2i\zeta_j\omega_j\omega}$ representa a função de resposta em frequência modal com razão de amortecimento crítico $\zeta_j = 0{,}020$ ($Q = 25$), e $\boldsymbol{\Gamma}$ denota o vetor de fatores de participação modal. A resposta de aceleração na carga útil $G_{\text{rms}}$ e a transmissibilidade $T$ são dadas rigorosamente por:

$$
G_{\text{rms}} = \frac{1}{g} \sqrt{\int_{20}^{2000} S_{aa,\text{payload}}(f)\,df}, \qquad T = \frac{G_{\text{rms}}}{14{,}1\text{ G}_{\text{rms}}}
$$

sem qualquer aplicação de limites artificiais (*clamps*).

---

## Consequências e Trade-offs

### Ganhos (*Pros*)
1. **Rigor e Defensabilidade Epistêmica Inviolável:** Elimina 100% de hardcoding, fórmulas calibradas ou dados fabricados. Cada número apresentado nas tabelas e gráficos é obtido a partir da solução de matrizes de rigidez e massa por elementos finitos.
2. **Ambiente Reprodutível e Isolado:** Code_Aster 17.4.0 opera via contêiner oficial Spack/Simvia em Docker, garantindo que qualquer máquina Linux/Windows com Docker consiga reproduzir os cálculos exatos.
3. **Validação Cruzada:** A coexistência de Code_Aster (HPC/qualificação final) e `scikit-fem` (Python nativo/triagem ágil) viabiliza conferência independente dos autovalores e FRFs.

### Custos e Riscos Mitigados (*Cons & Complexity*)
1. **Tempo Computacional por Ponto:** Um cálculo modal e espectral 3D no Code_Aster consome entre $3$ e $15$ segundos por candidato (em comparação aos microssegundos da proxy analítica).
   * *Mitigação:* Utiliza-se amostragem Latin Hypercube de $N = 100\text{--}250$ pontos em paralelo com o modelo homogeneizado $\mathbb{C}^H$, permitindo sintetizar o DoE completo em menos de $15$ minutos.
2. **Dependência de Docker:** A execução do Code_Aster exige o daemon do Docker ativo no sistema hospedeiro.
   * *Mitigação:* O wrapper em `~/.local/bin/run_aster` abstrai completamente a chamada do Docker, mantendo interface de comando idêntica à de um binário nativo.

---

## Rastreabilidade
- Sucessor de: [[0007-sota-spectral-fatigue-pyyeti-pymoo-integration]]
- Integração com: [[0002-nasa-gevs-qualification-and-steinberg-fatigue]], [[0005-open-brep-cad-gmsh-and-nasa-gevs-spectral-pipeline]]
