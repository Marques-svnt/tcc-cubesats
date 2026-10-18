# Engineering Specification — TCC (`cubesat-tcc-opt`)
## Targets:
1. **TCC Graduação UESC (`03-TCC-Graduacao-UESC/` & `monografia/`):** Friction-free approval before the Mechanical Engineering faculty board.
2. **Book (`04-Monografia-SpringerBriefs/`):** Infallible approval at Springer Nature (*SpringerBriefs in Applied Sciences and Technology*, strict $50\text{--}125$ page limit).
3. **3 Journal Papers (`02-Artigos-Cientificos/01..03`):** Qualis A1 / Q1 acceptance at Elsevier (*Materials & Design*, *Aerospace Science and Technology*, *Engineering Applications of AI*).

---

### 1. Auditoria e Desconstrução dos Atalhos do Código (Fatos Técnicos Estabelecidos)

A auditoria cruzada confirmou a fragilidade estrutural da cadeia analítica herdada:

1. **O "Open FEA Kernel" é uma Equação Calibrada com Clamping Rígido:**
   * Em `src/analysis/open_fea_kernel.py:124-163`, nenhuma malha de elementos finitos estrutural 3D do chassi é montada ou resolvida.
   * A frequência $f_1$ decorre de fórmulas heurísticas escaladas por $579.62\text{ Hz}$ ou $312.40\text{ Hz}$, com harmônicos superiores dados por multiplicadores fixos ($1.34 f_1, 1.82 f_1, \dots$).
   * A transmissibilidade $T$ é artificialmente limitada por um `clamp(..., 0.12, 0.95)`. O valor $T = 0.120$ do `OpenCand_001` é simplesmente o piso (*hard limit*) desse clamp.
   * A tensão é dada por $\sigma = 132.47 \cdot (G_{\text{rms}} / 2.815)$.
   * Portanto, $579.62\text{ Hz}$, $166.91\text{ MPa}$, $\sigma \in [79.2, 112.4]\text{ MPa}$ e $T \approx 0.12\text{--}0.17$ **são artefatos da proxy**, violando o princípio anti-mocking do `CLAUDE.md`.
2. **Bandgap Ultrassônico vs. Espectro de Choque SRS:**
   * O espectro de resposta a choque (SRS) da norma NASA GSFC-STD-7000A estende-se de $100\text{ Hz}$ a $10\text{ kHz}$.
   * As bandas de Bragg calculadas no `T01` situam-se entre $46\text{ kHz}$ e $520\text{ kHz}$, **completamente fora e muito acima da faixa do pyroshock**.
   * Afirmar que a célula milimétrica protege contra o pyroshock da GEVS é fisicamente inconsistente e deve ser expurgado de todos os manuscritos.
3. **Validade do Benchmark de 30 Rodadas (`HV`, `IGD+`, Wilcoxon):**
   * O benchmark multi-algoritmo executado no `T01` é um estudo de **convergência metaheurística/algorítmica** (avaliação de NSGA-II, NSGA-III, MOEA/D e BoTorch sobre uma superfície de resposta parametrizada complexa).
   * Ele é cientificamente válido e valioso para o Artigo 3 (*Engineering Applications of AI*), mas **não constitui evidência de qualificação estrutural física de voo**.

---

### 2. Estratégia de Execução em Duas Frentes

#### Frente A: Entregáveis Imediatos (Concluídos com Sucesso [x])
* **`TCC-T01` [x]:** Homogeneização 3D RVE em `scikit-fem`, perda não-escalada `PhysicsGuidedLoss` e benchmark multi-algoritmo de 30 sementes ($HV, IGD^+$, Wilcoxon) concluídos.
* **`TCC-T02` [x]:** TCC UESC compilado com 0 erros (62 pp., sem jargão de IA, memorial de engenharia mecânica completo, sincronizado com `monografia/`).
* **`TCC-T03` [x]:** SpringerBriefs compilado com 0 erros (121 pp. dentro do teto $\le 125$ pp., 9 figuras e 3 tabelas duplicadas removidas, índice remissivo com 130 entradas).
* **`TCC-T04` [x]:** 3 artigos Elsevier compilados com 0 erros (14, 20, 21 pp., escopos desacoplados, tabela de 30 rodadas integrada ao Artigo 3).

#### Frente B: Núcleo Estrutural Real em Elementos Finitos e Fechamento Físico (`TCC-T05` a `TCC-T08`)
* **`TCC-T05` [ ]: FEA Tridimensional do Chassi em Code_Aster 17.4.0 e scikit-fem:**
  - Instalação verificada de Code_Aster 17.4.0 via wrapper `run_aster` / `code_aster` (`simvia/code_aster:stable`).
  - Discretização do chassi com 4 painéis anisotrópicos ($\mathbb{C}^H$ de `T01`) e 4 trilhos maciços AlSi10Mg.
  - Carga útil de $1.0\text{ kg}$ no centro de gravidade acoplada aos bosses M3.
  - Autovalores modais (`CALC_MODES`) e vibração aleatória espectral sob PSD NASA GEVS $14.1\text{ G}_{\text{rms}}$ (`DYNA_ALEA_MODAL`) com zero clamping ou constantes empíricas.
* **`TCC-T06` [ ]: Geração de Dataset Real e Retreinamento do Modelo Substituto:**
  - Amostragem DoE Latin Hypercube ($N = 100\text{--}250$ pontos) avaliada via FEA física.
  - Retreinamento do `PhysicsGuidedLoss` ResNet com split 70/15/15 e teste cego ($R^2 \ge 0.95$).
  - Otimização NSGA-II e seleção TOPSIS do candidato ótimo real $\mathbf{x}^*$, com validação cruzada no Code_Aster (erro $< 3\%$).
* **`TCC-T07` [ ]: Fadiga Espectral Multi-Método (`FLife` + `pylife`) e Sensibilidade a Defeitos (Murakami):**
  - Avaliação de dano acumulado em 120 s por Dirlik (1985), Tovo-Benasciutti (2005), Banda Estreita e Steinberg 3-bandas sob a PSD real.
  - Sensibilidade a porosidade L-PBF ($\sqrt{\text{area}} \in [20, 100]\,\mu\text{m}$) via critério de Murakami.
* **`TCC-T08` [ ]: Harmonização Global de Documentos e Compilação Final dos 5 Manuscritos:**
  - Atualização dos números e tabelas nas 5 entregas LaTeX.
  - Regeneração das figuras científicas em formato vetorial PDF (padrão Q1 / `academic-figures-plots`).
  - Compilação limpa dos 5 alvos PDF com zero erros e zero referências indefinidas.
