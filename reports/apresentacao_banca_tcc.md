# Roteiro de Apresentação para Banca Examinadora — TCC (FUV v3.0)

**Duração Total:** 20 minutos (apresentação) + arguição da banca  
**Autor:** Gabriel Marques de Andrade  
**Orientadora:** Prof.ª Dr.ª Nila Cecília de Faria Lopes Medeiros  
**Instituição:** Universidade Estadual de Santa Cruz (UESC) — Engenharia Mecânica  
**Base Numérica Única:** [`truth.json`](../truth.json) (**FUV v3.0**)  
**Declaração de Transparência:** Esta pesquisa é exclusivamente computacional, sem fabricação/ensaios físicos, e **não recebeu financiamento nem apoio institucional**.

> **Distribuição de Tempo (20 minutos):**
> - **Bloco I — Contexto, Hipóteses e Envelope (Slides 1–4):** 3,5 min
> - **Bloco II — Metodologia Computacional Real (Slides 5–8):** 4,0 min
> - **Bloco III — Cruzamento Geométrico, Homogeneização e Bloch–Floquet (Slides 9–11):** 3,5 min
> - **Bloco IV — Chassi 3D, Condições de Contorno, Baselines e Fadiga (Slides 12–15):** 4,5 min
> - **Bloco V — Metamodelo, Viés de Prior e Otimização (Slides 16–18):** 3,0 min
> - **Bloco VI — Limitações, Conclusões e Síntese Final (Slides 19–20):** 1,5 min

---

## Slide 1 — Capa do Projeto
- **Tempo:** 0:00 – 0:30 (30 s)
- **Título:** *Otimização Estrutural e Análise Dinâmica de Chassi CubeSat 1U com Painéis Celulares Reentrantes em AlSi10Mg sob Excitação Aleatória NASA GEVS*
- **Identificação neutra:** Autor (Gabriel Marques de Andrade), Orientadora (Prof.ª Dr.ª Nila Cecília de Faria Lopes Medeiros), Curso de Engenharia Mecânica, UESC (2026).
- **Fala-chave:** Apresentar o objetivo central e já adiantar o rigor científico do trabalho: testar hipóteses físicas com elementos finitos abertos, verificando **o que funciona e o que é refutado** dentro do envelope real 1U.

---

## Slide 2 — Motivação e Ambiente de Lançamento (NASA GEVS)
- **Tempo:** 0:30 – 1:30 (1 min)
- **Conteúdo visual:** Envelope CubeSat 1U ($100{,}0 \times 100{,}0 \times 113{,}5\text{ mm}$, trilhos $8{,}5 \times 8{,}5\text{ mm}$) e perfil PSD **NASA GSFC-STD-7000B** ($< 22{,}7\text{ kg}$).
- **Pontos-chave:**
  - Excitação aleatória: **$14{,}1\text{ G}_{\text{rms}}$** nominal ($14{,}136\text{ G}_{\text{rms}}$ integrado), $20$–$2000\text{ Hz}$, $120\text{ s}$/eixo, $\zeta = 2{,}0\%$.
  - Breakpoints: $0{,}026\text{ g}^2/\text{Hz}$ ($20\text{ Hz}$), $0{,}160\text{ g}^2/\text{Hz}$ ($50$–$800\text{ Hz}$), $0{,}026\text{ g}^2/\text{Hz}$ ($2000\text{ Hz}$).
  - Requisito de rigidez fundamental: $f_1 \ge 100\text{ Hz}$.

---

## Slide 3 — Hipóteses Investigadas (e Status Final)
- **Tempo:** 1:30 – 2:30 (1 min)
- **Tabela de hipóteses:**
  - **$H_1$ (Auxeticidade no envelope 1U):** Painéis reentrantes exibem $\nu_{zx}^H < 0$ no chassi viável → **REFUTADA** (cruzamento geométrico).
  - **$H_2$ (Atenuação passiva / bandgap):** $T < 0{,}5$ em $20$–$2000\text{ Hz}$ → **REFUTADA** ($T = 1{,}092$; 1º ramo óptico em $39{,}94\text{ kHz}$).
  - **$H_3$ (Ganho sobre chapa maciça de mesma massa):** $f_1(\mathbf{x}^*) > f_1(\text{chapa eq.})$ → **CONFIRMADA** ($859{,}33$ vs. $385{,}32\text{ Hz}$, $2{,}23\times$).
  - **$H_4$ (Superioridade universal sobre treliças simples):** $\mathbf{x}^*$ supera treliça em X → **REFUTADA** (X-brace $45^\circ$ atinge $991{,}12\text{ Hz}$, $+15{,}3\%$).

---

## Slide 4 — Material de Referência e Restrições DfAM (L-PBF)
- **Tempo:** 2:30 – 3:30 (1 min)
- **Material:** EOS AlSi10Mg (M 290, $30\ \mu\text{m}$), **as-manufactured vertical (sem tratamento térmico)**:
  - $E = 68{,}0\text{ GPa}$, $\nu = 0{,}33$, $\rho = 2680\text{ kg/m}^3$, $\sigma_y = 230\text{ MPa}$, $\sigma_u = 460\text{ MPa}$, $A = 6{,}3\%$.
  - Sensibilidade pós-alívio EOS ($90\text{ min}/270^\circ\text{C}$: $200/310\text{ MPa}$) também reportada.
- **Restrições DfAM (`configs/optimization_bounds.yaml`):** $t \ge 0{,}50\text{ mm}$ ($[0{,}50;\ 1{,}80]\text{ mm}$), overhang $\ge 45^\circ$, folga de depowdering $\ge 1{,}5\text{ mm}$, $\rho_{\text{rel}} \in [0{,}10;\ 0{,}38]$.

---

## Slide 5 — Esteira Computacional Real (FUV v3.0)
- **Tempo:** 3:30 – 4:30 (1 min)
- **Diagrama limpo (sem ferramentas não usadas):**
  1. Geometria paramétrica e teste de não cruzamento (`src/core/geometry.py`).
  2. Homogeneização periódica RVE 3D voxel + dispersão de Bloch–Floquet (`src/analysis/bloch_floquet.py`, malha 96, $\epsilon = 10^{-5}$).
  3. Solver primário 3D do chassi TetP2 `16×32` ($17{,}088$ tetraedros) e resposta PSD aleatória (`src/analysis/scikit_fem_chassis_solver.py`).
  4. Verificação modal cruzada independente via **Code\_Aster** (somente modal).
  5. Fadiga espectral (`FLife`: Dirlik, TB, NB, Steinberg) + razão de tensões *as-built* + Murakami.
  6. DoE ($N=230$), metamodelo ResNet (*ensemble* de 10 sementes), ablação ($K=5$) e benchmark/BO (`NSGA-II`, `NSGA-III`, `MOEA/D`, `qLogNEHVI`).
  7. Registro único de resultados em `truth.json` (FUV v3.0).

---

## Slide 6 — Condição de Não Cruzamento de Parede Finita
- **Tempo:** 4:30 – 5:30 (1 min)
- **Equação central:**
  $$h/l > 2\sin\theta + t/l \quad \text{(aberta, potencialmente auxética)} \qquad \text{vs.} \qquad h/l \le 2\sin\theta + t/l \quad \text{(cruzada, treliça em X)}$$
- **Resultados:**
  - $\mathbf{x}_0$ ($\theta=65{,}75^\circ, t=0{,}613, l=10{,}42, h=14{,}85\text{ mm}$): $h/l = 1{,}425 < 1{,}824$ → **cruzada**.
  - $\mathbf{x}^*$ ($\theta=48{,}56^\circ, t=0{,}616, l=9{,}25, h=13{,}83\text{ mm}$): $h/l = 1{,}4961 < 1{,}4992$ → **cruzada**.
  - Controle aberto ($h=25\text{ mm}$): **não cruzada**, efetivamente auxética ($\nu_{zx}^H = -1{,}480$ em $\epsilon=10^{-3}$).

---

## Slide 7 — Verificação Numérica e Convergência de Malha
- **Tempo:** 5:30 – 6:30 (1 min)
- **Cross-solver modal (`scikit-fem` vs. `Code_Aster`, $\mathbf{x}^*$):** $859{,}326\text{ Hz}$ vs. $859{,}327\text{ Hz}$; diferença relativa máxima de **$7{,}17 \times 10^{-6}$** nos 12 primeiros modos.
- **Convergência de malha do chassi em $\mathbf{x}^*$:**
  - `8×16`: $926{,}92\text{ Hz}$ | `12×24`: $871{,}52\text{ Hz}$ | **`16×32`: $859{,}33\text{ Hz}$** | `24×48`: $853{,}15\text{ Hz}$.
- **Painel resolvido vs. homogeneizado (RVE 48):** $946{,}19$ vs. $887{,}51\text{ Hz}$ (`40×52`), diferença de **$-6{,}20\%$** (modelo homogeneizado conservador em $f_1$).
- **Custo computacional:** $140{,}8 \pm 57{,}6\text{ s}$ por projeto em execução serial (i5-13420H, 33,3 GB RAM).

---

## Slide 8 — As Três Condições de Contorno no P-POD
- **Tempo:** 6:30 – 7:30 (1 min)
- **`guided_rails` (guias rígidas — projeto):** $f_1 = 859{,}33\text{ Hz}$, $\sigma_{3\sigma,\text{macro}} = 1{,}723\text{ MPa}$ (trilho), cota de parede $= 23{,}52\text{ MPa}$, RVE máx. $= 14{,}00\text{ MPa}$.
- **`elastic_guides` ($k = 10^3\text{ N/mm}$ — inconclusivo):** $f_1 = 147{,}27\text{ Hz}$, excursão lateral $3\sigma = \mathbf{1{,}04\text{ mm}}$ > folga nominal P-POD ($0{,}20\text{ mm}$). O modelo linear bilateral viola o contato físico e **não** é margem de projeto.
- **`clamped_feet` (pés engastados, sem guias):** $f_1 = 644{,}10\text{ Hz}$, $\sigma_{3\sigma,\text{macro}} = 37{,}76\text{ MPa}$ ($1\text{ kg}$) / $57{,}70\text{ MPa}$ ($2\text{ kg}$), cota de parede $= \mathbf{272{,}92\text{ MPa}}$ (reprovado).

---

## Slide 9 — Homogeneização Periódica e Sensibilidade à Fase Vazia ($\epsilon$)
- **Tempo:** 7:30 – 8:40 (70 s)
- Em $\mathbf{x}_0$ (malha 96): $\nu_{zx}^H = +2{,}041$ ($\epsilon=10^{-3}$) e $+2{,}282$ ($\epsilon=10^{-5}$).
- Em $\mathbf{x}^*$ (malha 96, $\epsilon=10^{-5}$): $\nu_{zx}^H = \mathbf{+1{,}062}$, $E_x = 1{,}571\text{ GPa}$, $E_y = 15{,}06\text{ GPa}$, $E_z = 7{,}734\text{ GPa}$, $\rho_{\text{rel}} = 0{,}2215$.
- **Por que $\epsilon = 10^{-5}$?** Em células abertas dominadas por flexão, o módulo efetivo é muito baixo e $\epsilon = 10^{-3}$ contamina a rigidez; reduzir $\epsilon$ revelou queda mediana relevante de $f_1$ nas células abertas.

---

## Slide 10 — Dispersão de Bloch–Floquet ($\mathbf{x}_0$, malha 128)
- **Tempo:** 8:40 – 9:50 (70 s)
- **Evidência contra bandgaps na faixa GEVS:**
  - Início do 1º ramo óptico: **$39{,}94\text{ kHz}$** ($20\times$ acima do topo da banda GEVS de $2\text{ kHz}$).
  - **Número de bandgaps completos:** **$0$**.
  - Razão comprimento de célula / comprimento de onda: $a/\lambda \le 0{,}0042 \ll 1$.
  - Mudança máxima malha 96 → 128: $1{,}25\%$.
- **Conclusão física:** Na banda $20$–$2000\text{ Hz}$, não há mecanismo fonônico nem dispersão de Bragg atuando no chassi.

---

## Slide 11 — Resposta Espectral PSD e Transmissibilidade ($T$)
- **Tempo:** 9:50 – 11:00 (70 s)
- **Saída em $\mathbf{x}^*$ (`guided_rails`, eixo Z, $1{,}0\text{ kg}$ payload):**
  - $G_{\text{rms,pay}} = \mathbf{15{,}402\text{ G}_{\text{rms}}}$.
  - **$T = 1{,}092$** (sobre $14{,}1\text{ G}_{\text{rms}}$ nominal) ou **$1{,}090$** (sobre $14{,}136\text{ G}_{\text{rms}}$ da PSD integrada).
- **Transparência:** Há **leve amplificação** ($+9{,}2\%$), não atenuação. A diferença entre $1{,}090$ e $1{,}092$ decorre apenas do denominador (integral vs. nominal) e será padronizada na versão final.

---

## Slide 12 — Projeto Selecionado $\mathbf{x}^*$ vs. Baselines (Mesma Massa)
- **Tempo:** 11:00 – 12:15 (75 s)
- **Tabela comparativa (`guided_rails`, $1{,}0\text{ kg}$ payload):**

| Projeto | Massa (kg) | $f_1$ (Hz) | $f_1 / f_1(\mathbf{x}^*)$ | $T_z$ (int.) |
| :--- | :---: | :---: | :---: | :---: |
| **$\mathbf{x}^*$ (cruzada / X-bracing)** | **$0{,}1672$** | **$859{,}33$** | **$1{,}00\times$** | **$1{,}090$** |
| Chapa maciça (mesma massa) | $0{,}1672$ | $385{,}32$ | $0{,}45\times$ | $1{,}082$ |
| Al 6061-T6 usinado (mesma massa) | $0{,}1684$ | $386{,}42$ | $0{,}45\times$ | $1{,}080$ |
| Chapa maciça ($1{,}6\text{ mm}$) | $0{,}2863$ | $1542{,}86$ | $1{,}80\times$ | $1{,}062$ |
| Treliça em X $45^\circ$ (mesma massa) | $0{,}1672$ | **$991{,}12$** | **$1{,}15\times$** | $1{,}093$ |
| Esqueleto aberto (sem painéis) | $0{,}1333$ | $2140{,}30$ | $2{,}49\times$ | $1{,}100$ |

- Chapa maciça equivalente em $f_1$ exigiria $t_{\text{eq}} = 0{,}830\text{ mm}$ ($+27\%$ de massa sob `guided_rails`).

---

## Slide 13 — Margens Estáticas e Sensibilidade Pós-Alívio
- **Tempo:** 12:15 – 13:20 (65 s)
- **Referência ($FS_y = 1{,}25$, $FS_u = 1{,}40$, $\sigma_y = 230\text{ MPa}$):**
  - `guided_rails` ($1{,}0\text{ kg}$): cota de parede $23{,}52\text{ MPa}$ → **$MS_{\text{parede}} = +3{,}89$**.
  - `clamped_feet` ($2{,}00\text{ kg}$): cota de parede $272{,}92\text{ MPa}$ → **$MS_{\text{parede}} = -0{,}58$** (reprovado).
- **Cenário EOS pós-alívio ($200/310\text{ MPa}$):** guiado $+3{,}25$; engastado $-0{,}63$ (nenhum sinal se inverte).

---

## Slide 14 — Fadiga Espectral, Razão de Tensões e Murakami
- **Tempo:** 13:20 – 14:30 (70 s)
- **Por que NÃO usar $D \sim 10^{-15}$ como gate primário?**
  - $D_{\text{Dirlik}} = 1{,}82\times 10^{-15}$, $D_{\text{TB}} = 1{,}63\times 10^{-15}$, $D_{\text{Steinberg}} = 2{,}39\times 10^{-15}$ (trilho macro) resultam da extrapolação de Basquin muito abaixo de $\sigma_e$.
- **Critério primário adotado ($MS_e$ contra $\sigma_e = 45{,}7\text{ MPa}$, Marin *as-built* $k_a = 0{,}610$, $FS=1{,}0$):**
  - `guided_rails` ($1{,}0\text{ kg}$): **$MS_e = +0{,}94$** (usinado $75\text{ MPa}$: $+2{,}19$).
  - `clamped_feet` ($2{,}00\text{ kg}$): **$MS_e = -0{,}83$** (também **viola Murakami** para defeitos $20$–$100\ \mu\text{m}$).

---

## Slide 15 — Memorial Complementar: Quase-Estático, Flambagem e Helicoil
- **Tempo:** 14:30 – 15:30 (60 s)
- **Flambagem de Euler ($K = 1$):** parede vertical ($13{,}83\text{ mm}$) $\sigma_{\text{cr}} = 110{,}9\text{ MPa}$; parede inclinada ($9{,}21\text{ mm}$) $\sigma_{\text{cr}} = 250{,}2\text{ MPa}$.
- **Inserto Helicoil M3 (`15g` quase-estático):** capacidade ao arrancamento $6852\text{ N}$ vs. $147\text{ N}$ aplicados ($MS = +32{,}3$, $FS_u = 1{,}40$).
- **Fora do escopo atual:** choque pirotécnico/SRS e verificação de impressão de quadros superiores em balanço.

---

## Slide 16 — Metamodelo ResNet e Diagnóstico do Viés de Prior
- **Tempo:** 15:30 – 16:40 (70 s)
- **Desempenho de produção ($N = 230$, 10 sementes):**
  - Média por semente: $R^2_{f_1} = 0{,}904 \pm 0{,}065$ (NRMSE $7{,}59\%$), $R^2_\sigma = 0{,}922 \pm 0{,}101$, $R^2_{G_{\text{rms}}} = 0{,}899 \pm 0{,}047$.
  - Agrupado (*pooled*, 350 pares): $R^2_{f_1} = 0{,}898$, $R^2_\sigma = 0{,}919$, $R^2_{G_{\text{rms}}} = 0{,}897$.
- **Meta $R^2 \ge 0{,}95$ NÃO atingida.** Em $\mathbf{x}^*$, o metamodelo subestimou $f_1$ em **$-10{,}24\%$** ($771{,}32$ vs. $859{,}33\text{ Hz}$).
- **Ablação ($K=5$ ensembles independentes):** o prior de monotonicidade sobre a densidade analítica (inválida após o cruzamento) causou **$-10{,}03\text{ pp}$** do viés ($p = 4{,}0 \times 10^{-4}$). Sem priors, o viés cai para **$-1{,}28\%$**.

---

## Slide 17 — Otimização Multiobjetivo e Benchmark com BO em FEA Real
- **Tempo:** 16:40 – 17:40 (60 s)
- **Não dominância em $\mathbf{x}^*$:** `0` amostras entre as 230 do DoE dominam $\mathbf{x}^*$ em $(m, T, f_1)$ (fronteira viável de 41 pontos). Na projeção 2D $(m, f_1)$, $\mathbf{x}^*$ aparece abaixo da curva azul porque $T$ não é mostrado no plano.
- **Benchmark (`qLogNEHVI` sobre FEA vs. `NSGA-II` no metamodelo, 10 sementes, mesmo custo):**
  - $\text{HV}_{\text{norm}}$: **$0{,}535 \pm 0{,}004$** vs. $0{,}526 \pm 0{,}014$ (diferença pareada $+0{,}0091$, $7/10$ melhores, Wilcoxon $p = 0{,}064$).

---

## Slide 18 — Sensibilidade a Tolerâncias L-PBF em $\mathbf{x}^*$
- **Tempo:** 17:40 – 18:30 (50 s)
- Varreduras determinísticas FEA ($35$ projetos; $21$ na vizinhança de tolerância):
  - $f_1 \in [839{,}29;\ 865{,}73]\text{ Hz}$ ($-2{,}33\%$ a $+0{,}75\%$), $T \in [1{,}092;\ 1{,}094]$, $m \in [0{,}1615;\ 0{,}1731]\text{ kg}$.
  - **Salto na fronteira de cruzamento:** de $c = +0{,}05\text{ mm}$ ($785{,}36\text{ Hz}$) para $c = +0{,}20\text{ mm}$ ($305{,}57\text{ Hz}$, queda de $-61{,}1\%$).

---

## Slide 19 — Limitações Declaradas e Trabalhos Futuros
- **Tempo:** 18:30 – 19:20 (50 s)
- Sem fabricação física, cupons de tração/fadiga, tomografia de porosidade ou teste em shaker (**verificação computacional, não qualificação de voo nem TRL formal**).
- `Code_Aster` verificou apenas o problema modal; resposta PSD roda somente em `scikit-fem`.
- Contato unilateral P-POD (`elastic_guides` inconclusivo), rugosidade efetiva L-PBF ($2Ra \approx 0{,}05\text{ mm}$), inércia rotacional/CG real da pilha PC/104 e choque de separação (SRS) ficam para etapas experimentais e numéricas futuras.
- Próximo passo natural: manufatura de cupons em AlSi10Mg, caracterização de curva S-N real e validação em bancada vibratória.

---

## Slide 20 — Síntese Final e Arguição
- **Tempo:** 19:20 – 20:00 (40 s)
- **Três mensagens finais:**
  1. No envelope 1U, as células reentrantes cruzam e agem como treliça em X (não auxéticas), sem atenuação passiva ($T = 1{,}092$, 0 bandgaps).
  2. Sob guias rígidas (`guided_rails`), $\mathbf{x}^*$ supera chapa maciça equivalente ($2{,}23\times$ em $f_1$), com margens positivas ($MS_{\text{parede}} = +3{,}89$, $MS_e = +0{,}94$), mas perde para treliça em X $45^\circ$ ($+15{,}3\%$).
  3. A análise de ablação expõe o risco real de priors físicos inválidos fora do seu domínio (viés de $-10{,}03\text{ pp}$).
- **Abertura para arguição da banca examinadora.** *(Sem agradecimentos a financiamento ou apoio institucional.)*

---

## Guia de Arguição da Banca: 16 Perguntas Hostis e Respostas Blindadas (`truth.json`)

1. **Por que o trabalho trata de células reentrantes/auxéticas se nem $\mathbf{x}_0$ nem $\mathbf{x}^*$ são auxéticos?**  
   Porque o trabalho testa (e refuta) essa hipótese sob o envelope real 1U. A condição $h/l > 2\sin\theta + t/l$ separa células abertas auxéticas de células cruzadas. Em $\mathbf{x}_0$, $h/l = 1{,}425 < 1{,}824$ ($\nu_{zx}^H = +2{,}041$ em $\epsilon=10^{-3}$; $+2{,}282$ em $\epsilon=10^{-5}$); em $\mathbf{x}^*$, $h/l = 1{,}4961 < 1{,}4992$ ($\nu_{zx}^H = +1{,}062$). A célula não cruzada ($h=25\text{ mm}$) é auxética ($\nu_{zx}^H = -1{,}480$ em $\epsilon=10^{-3}$), mas perde rigidez estrutural.

2. **A figura da fronteira de Pareto mostra $\mathbf{x}^*$ abaixo da linha azul — ele é dominado?**  
   Não em 3D. Nenhuma das 230 análises do DoE domina $\mathbf{x}^*$ em $(m, T, f_1)$ (`n_dominating_samples = 0`, fronteira viável de 41 pontos). A linha azul é a projeção 2D em $(m, f_1)$, omitindo $T$; o ponto acima na mesma massa tem $T$ marginalmente superior. Ainda assim, reconhecemos que a Formulação A é plana em $T$.

3. **Se a treliça em X a $45^\circ$ de mesma massa tem $f_1 = 991{,}12\text{ Hz}$ (contra $859{,}33\text{ Hz}$) e o esqueleto sem painéis tem $2140{,}30\text{ Hz}$, para que serve o painel reentrante?**  
   Com guias rígidas, ele **não** vence a treliça em X nem o esqueleto — vence apenas a chapa maciça de mesma massa ($859{,}33$ vs. $385{,}32\text{ Hz}$, $2{,}23\times$). Os painéis fecham volume e suportam células solares, mas o achado honesto é que, uma vez cruzada, a geometria reentrante não é a topologia ótima de rigidez.

4. **Com pés engastados ($2{,}00\text{ kg}$), $MS_{\text{parede}} = -0{,}58$, $MS_e = -0{,}83$ e até Murakami falha. O chassi quebra?**  
   Sim, se for engastado apenas pelos pés sem guias laterais (`clamped_feet`, cota de parede $272{,}92\text{ MPa}$, RVE máx. $200{,}46\text{ MPa}$). O projeto é viável **exclusivamente** com guiamento lateral rígido dos trilhos previsto pela CDS/P-POD (`guided_rails`: $MS_{\text{parede}} = +3{,}89$, $MS_e = +0{,}94$).

5. **Com guias elásticas ($k_{\text{guia}} = 10^3\text{ N/mm}$), $MS = +9{,}06$, mas a excursão lateral é $1{,}04\text{ mm}$ para folga de $0{,}20\text{ mm}$. Isso faz sentido?**  
   Não como previsão física final — por isso o caso é declarado **inconclusivo**. Sem contato unilateral, o modelo linear bilateral permitiria penetração na parede do P-POD. Um modelo transiente com contato e atrito é necessário para fechar esse caso.

6. **O metamodelo não atingiu $R^2 \ge 0{,}95$ ($0{,}904$, NRMSE $7{,}59\%$) e errou $-10{,}24\%$ em $f_1$ no $\mathbf{x}^*$. Por que usá-lo?**  
   Ele apenas guiou a busca; todos os números finais vêm do FEA (`scikit-fem` + `Code_Aster`). A ablação ($K=5$ conjuntos independentes) provou que o prior de monotonicidade sobre a densidade analítica (inválida pós-cruzamento) explica $-10{,}03\text{ pp}$ do viés ($p = 4{,}0\times 10^{-4}$). Sem priors, o viés cai para $-1{,}28\%$.

7. **Por que a legenda da Fig. 8 no TCC exibe $T = 1{,}090$ e a Tabela 7 exibe $T = 1{,}092$? E a Fig. 5 exibe $R^2 = 0{,}898$ vs. $0{,}904$ na Tabela 6?**  
   São diferenças de definição de pós-processamento já mapeadas na auditoria: $T = 1{,}090$ divide pela integral da PSD ($14{,}1356\text{ G}_{\text{rms}}$) e $T = 1{,}092$ pelo nominal ($14{,}1\text{ G}_{\text{rms}}$); $R^2 = 0{,}898$ é agrupado (*pooled*, 350 pares) e $0{,}904$ é a média por semente. Ambos estão em unificação para o depósito final.

8. **Como falar em "isolamento dinâmico" se $T = 1{,}092$ e não há bandgap?**  
   Não falamos — a hipótese $H_2$ ($T < 0{,}5$) foi **formalmente refutada**. Em $20$–$2000\text{ Hz}$, $a/\lambda \le 0{,}0042 \ll 1$, o 1º ramo óptico abre em $39{,}94\text{ kHz}$ (0 gaps completos) e há leve amplificação acima de $800\text{ Hz}$.

9. **Por que $t = 0{,}616\text{ mm}$ é válido sem considerar rugosidade L-PBF ($Ra \approx 10$–$25\ \mu\text{m}$)?**  
   O limite $t_{\min} = 0{,}50\text{ mm}$ segue a regra mínima de parede L-PBF sem *knockdown* geométrico; perda bilateral de $2Ra \approx 0{,}05\text{ mm}$ reduziria $t$ em $\sim 8\%$. Na varredura $t \pm 0{,}08\text{ mm}$, $f_1$ varia só $3{,}3\text{ Hz}$ no lado cruzado, mas flambagem ($\propto t^2$) e tensões locais precisam de reavaliação após ensaio de cupons.

10. **O dano de fadiga é $D \sim 10^{-15}$. Como confiar num número 15 ordens de grandeza abaixo de 1?**  
    Não confiamos nele como critério primário — é artefato da extrapolação de Basquin abaixo de $\sigma_e$. O gate primário é a razão de tensões $MS_e = \sigma_e/\sigma_{3\sigma} - 1$ contra $\sigma_e = 45{,}7\text{ MPa}$ (*as-built*, $k_a = 0{,}610$), resultando em $+0{,}94$ (guiado) e $-0{,}83$ (engastado).

11. **O fator de Marin $k_a = 0{,}610$ vem da curva "forjado" para aço, não AlSi10Mg *as-built*. E se for pior?**  
    É uma limitação declarada. Mesmo com $k_a = 0{,}50$, a margem guiada segue positiva ($+0{,}59$); contudo, tensão residual de tração ($+44\text{ MPa}$, Strauß & Löwisch, 2024) e ausência de FS adicional sobre $\sigma_e$ exigem curva S-N experimental do lote real.

12. **O material é *as-manufactured* ($230/460\text{ MPa}$), mas a rota usa alívio de tensões. Não há contradição?**  
    É uma hipótese explícita testada por sensibilidade: com EOS pós-alívio ($200/310\text{ MPa}$), $MS_{\text{parede}}$ guiado cai de $+3{,}89$ para $+3{,}25$ e engastado vai de $-0{,}58$ para $-0{,}63$ — nenhum sinal se inverte.

13. **Por que a célula aberta ($h = 25\text{ mm}$) depende tanto de $\epsilon$ da fase vazia?**  
    Porque células abertas dominadas por flexão têm módulo efetivo muito baixo ($\sim 0{,}01$–$0{,}17\text{ GPa}$), e mesmo $\epsilon = 10^{-4}$ contamina o vazio. Adotando $\epsilon = 10^{-5}$, $\nu_{zx}^H$ e $f_1$ convergem de modo mais fidedigno (queda mediana relevante nas células abertas).

14. **Por que a carga útil de $1{,}0\text{ kg}$ não tem inércia rotacional nem CG realista?**  
    Simplificação explicitada nas limitações: foi distribuída como massa não estrutural nos trilhos. Modos de tombamento (*rocking modes*) da pilha PC/104 não são capturados e são prioridade de trabalho futuro.

15. **O `Code_Aster` rodou só no modal e não houve ensaio físico. Qual o grau de confiança?**  
    Há **verificação numérica cruzada** (`scikit-fem` vs. `Code_Aster`: diff máx. $7{,}17\times 10^{-6}$ nos 12 modos; painel resolvido vs. homogeneizado $-6{,}20\%$ em $f_1$, conservador), **não validação experimental**. Não reivindicamos TRL formal nem qualificação de voo.

16. **Sem choque de separação (SRS) e sem fonte normativa para a mola do P-POD, o memorial está completo?**  
    Cobre cargas quase-estáticas ($15g$), flambagem de paredes ($110{,}9/250{,}2\text{ MPa}$) e Helicoil M3 ($6852$ vs. $147\text{ N}$, $MS = +32{,}3$), mas declara explicitamente que choque pirotécnico/SRS e verificação de impressão de quadros em balanço estão fora do escopo atual.
