# AGENTS.md — Governança Técnica e Limites Normativos do Repositório

## Projeto: Chassi Celular CubeSat 1U em AlSi10Mg (FUV v3.0)
**Fonte Única de Verdade (FUV):** [`truth.json`](truth.json) (`version: "FUV v3.0"`)
**Autor:** Gabriel Marques de Andrade
**Instituição acadêmica do TCC:** Universidade Estadual de Santa Cruz (UESC)

> [!IMPORTANT]
> **Regra de Redação e Integridade:** Esta pesquisa **não teve financiamento nem apoio institucional** (sem bolsas, auxílios ou apoio institucional da UESC/DEC, AEB, FAPESB, CNPq ou CAPES). É erro incluir agradecimentos ou alegações de financiamento em manuscritos, documentação ou apresentações.

---

## 1. Escopo Real e Achados Físicos Obrigatórios (FUV v3.0)

Qualquer agente ou revisor operando neste repositório DEVE respeitar os seguintes fatos verificados em `truth.json`:

1. **Regime geométrico não auxético no envelope 1U:**
   - Critério de não cruzamento das hastes inclinadas (parede de espessura $t$):
     $$h/l > 2\sin\theta + t/l \quad \text{(aberta)} \qquad \text{vs.} \qquad h/l \le 2\sin\theta + t/l \quad \text{(cruzada)}$$
   - Célula de referência $\mathbf{x}_0$ ($\theta=65{,}75^\circ$, $t=0{,}613\text{ mm}$, $l=10{,}42\text{ mm}$, $h=14{,}85\text{ mm}$): $h/l = 1{,}425 < 1{,}824$ → **cruzada**, $\nu_{zx}^H = +2{,}041$ (malha 96, $\epsilon=10^{-3}$; $+2{,}282$ em $\epsilon=10^{-5}$).
   - Projeto selecionado $\mathbf{x}^*$ ($\theta=48{,}56^\circ$, $t=0{,}616\text{ mm}$, $l=9{,}25\text{ mm}$, $h=13{,}83\text{ mm}$, $\rho_{\text{rel,voxel}}=0{,}2215$, $m=0{,}1672\text{ kg}$): $h/l = 1{,}4961 < 1{,}4992$ → **cruzada** (comportamento estrutural de **treliça em X 3D**, não núcleo auxético), $\nu_{zx}^H = +1{,}062$.
   - Célula aberta de referência ($h=25\text{ mm}$) é efetivamente auxética ($\nu_{zx}^H = -1{,}480$ em $\epsilon=10^{-3}$; $-1{,}588$ em $\epsilon=10^{-5}$), mas perde rigidez estrutural.

2. **Ausência de atenuação vibracional passiva:**
   - A hipótese de isolamento ($T < 0{,}5$) foi **formalmente refutada**.
   - Em $\mathbf{x}^*$: $G_{\text{rms,pay}} = 15{,}402\text{ G}_{\text{rms}}$; **$T = 1{,}092$** (sobre $14{,}1\text{ G}_{\text{rms}}$ nominal) ou **$1{,}090$** (sobre $14{,}136\text{ G}_{\text{rms}}$ da PSD integrada).
   - Dispersão de Bloch–Floquet ($\mathbf{x}_0$, malha 128): 1º ramo óptico em **$39{,}94\text{ kHz}$**, **$0$ gaps completos**, razão $a/\lambda \le 0{,}0042 \ll 1$ na banda GEVS ($20$–$2000\text{ Hz}$).

3. **Solvers efetivamente executados vs. stubs legados:**
   - **Solver primário:** `scikit-fem` (`src/analysis/scikit_fem_chassis_solver.py`, malha 3D TetP2 `16×32` com $17{,}088$ tetraedros; homogeneização periódica RVE em `src/analysis/bloch_floquet.py`, malha 96, $\epsilon=10^{-5}$).
   - **Verificação cruzada independente:** **Code\_Aster** (`src/analysis/code_aster_runner.py`), **exclusivamente modal** (diferença relativa máxima nos 12 primeiros modos: **$7{,}17 \times 10^{-6}$**; $f_1 = 859{,}326\text{ Hz}$ no `scikit-fem` vs. $859{,}327\text{ Hz}$ no `Code_Aster`). A resposta PSD aleatória é executada apenas no `scikit-fem`.
   - **NÃO executados na FUV v3.0:** CalculiX, OpenRadioss, Ansys MAPDL e SolidWorks não foram executados para nenhum resultado da FUV v3.0. Stubs em `src/analysis/` existem apenas por compatibilidade histórica.

---

## 2. Parâmetros de Material Canônicos (EOS AlSi10Mg)

Fonte: [`configs/material_alsi10mg.yaml`](configs/material_alsi10mg.yaml) — condição de referência **as-manufactured (sem tratamento térmico), construção vertical** (EOS M 290, camada $30\ \mu\text{m}$).

| Propriedade | Valor Canônico | Origem / Observação |
| :--- | :---: | :--- |
| Módulo Elástico ($E_s$) | $68{,}0\text{ GPa}$ | Valor adotado (`configs/material_alsi10mg.yaml`) |
| Coeficiente de Poisson ($\nu_s$) | $0{,}33$ | Valor adotado |
| Massa Específica ($\rho_s$) | $2680\text{ kg/m}^3$ | Valor adotado |
| Limite de Escoamento ($\sigma_y$) | $230{,}0\text{ MPa}$ | Datasheet EOS AlSi10Mg (01/2022), vertical as-manufactured |
| Limite de Resistência ($\sigma_u$) | $460{,}0\text{ MPa}$ | Datasheet EOS AlSi10Mg (01/2022), vertical as-manufactured |
| Alongamento ($A$) | $6{,}3\%$ | Datasheet EOS AlSi10Mg (01/2022) |
| Dureza Vickers ($HV$) | $115$ (faixa $100$–$125$) | Literatura (literatura assumida) |
| Limite de fadiga usinado ($10^7$, $R=-1$) | $75{,}0\text{ MPa}$ | Valor assumido |
| Fator de Marin *as-built* ($k_a$) | $0{,}610$ ($\sigma_e = 45{,}7\text{ MPa}$) | Linha *as-forged* (`272`, `-0.995`) — limitação declarada |
| Expoente / Constante de Basquin | $m = 6{,}8$, $C = 1{,}2 \times 10^{20}$ | Referência auxiliar (ver nota sobre $D$ abaixo) |

*Sensibilidade pós-alívio (EOS 90 min / 270 °C: $\sigma_y = 200\text{ MPa}$, $\sigma_u = 310\text{ MPa}$):* $MS_{\text{parede}}$ guiado cai de $+3{,}89$ para $+3{,}25$; engastado ($2{,}00\text{ kg}$) vai de $-0{,}58$ para $-0{,}63$.

---

## 3. Envelope 1U e Restrições DfAM (L-PBF)

Fonte: [`configs/optimization_bounds.yaml`](configs/optimization_bounds.yaml)

- **Envelope CubeSat 1U (CDS):** $100{,}0 \times 100{,}0 \times 113{,}5\text{ mm}$; quatro trilhos monolíticos de $8{,}5 \times 8{,}5\text{ mm}$.
- **Espessura mínima de parede/haste ($t$):** **$t \ge 0{,}50\text{ mm}$** (limite L-PBF adotado; faixa $[0{,}50;\ 1{,}80]\text{ mm}$).
- **Ângulo mínimo de overhang autossuportado:** $\theta_{\text{overhang}} \ge 45^\circ$ (sem suportes internos).
- **Folga mínima de depowdering:** $\ge 1{,}5\text{ mm}$.
- **Densidade relativa:** $[0{,}10;\ 0{,}38]$.

---

## 4. Requisitos Normativos (NASA GSFC-STD-7000B — GEVS)

Fonte: [`configs/gevs_specs.yaml`](configs/gevs_specs.yaml) *(nota: o texto YAML ainda menciona `7000A` em comentário; a tabela numérica `0.026 / 0.16 / 0.026 g²/Hz` corresponde à qualificação GSFC-STD-7000B, hardware $< 22{,}7\text{ kg}$).*

- **Aceleração global:** $14{,}1\text{ G}_{\text{rms}}$ nominal ($14{,}136\text{ G}_{\text{rms}}$ integrado) nos 3 eixos ortogonais ($X, Y, Z$).
- **Faixa / Duração / Amortecimento:** $20$–$2000\text{ Hz}$, $120{,}0\text{ s}$/eixo, $\zeta = 2{,}0\%$.

| Frequência (Hz) | PSD ($\text{g}^2/\text{Hz}$) | Perfil |
| :---: | :---: | :--- |
| $20$ | $0{,}026$ | Rampa $+6\text{ dB/oitava}$ |
| $50$–$800$ | $0{,}160$ | Patamar máximo |
| $2000$ | $0{,}026$ | Rampa $-6\text{ dB/oitava}$ |

---

## 5. Critérios de Aceitação e Resultados em $\mathbf{x}^*$

- **Frequência fundamental:** $f_1 \ge 100{,}0\text{ Hz}$ → $\mathbf{x}^*$: **$859{,}33\text{ Hz}$** (`guided_rails`), $644{,}10\text{ Hz}$ (`clamped_feet`), $147{,}27\text{ Hz}$ (`elastic_guides`, inconclusivo por excursão $1{,}04\text{ mm} > 0{,}20\text{ mm}$ de folga).
- **Margens de segurança estáticas ($FS_y = 1{,}25$, $FS_u = 1{,}40$, $\sigma_{\text{adm,y}} = 184{,}0\text{ MPa}$):**
  - `guided_rails` ($1{,}0\text{ kg}$ carga útil): $\sigma_{3\sigma,\text{macro}} = 1{,}723\text{ MPa}$ (trilho), cota local de parede ($K_t/\rho_{\text{rel}}$) $= 23{,}52\text{ MPa}$, RVE max $= 14{,}00\text{ MPa}$ → **$MS_{\text{parede}} = +3{,}89$**.
  - `clamped_feet` ($2{,}00\text{ kg}$ total): $\sigma_{3\sigma,\text{macro}} = 57{,}70\text{ MPa}$, cota local $= 272{,}92\text{ MPa}$, RVE max $= 200{,}46\text{ MPa}$ → **$MS_{\text{parede}} = -0{,}58$** (reprovado).
- **Fadiga (critério primário = razão de tensões $MS_e$ contra $\sigma_e = 45{,}7\text{ MPa}$ *as-built*):**
  - `guided_rails` ($1{,}0\text{ kg}$): **$MS_e = +0{,}94$** ($FS=1{,}0$ sobre $\sigma_e$).
  - `clamped_feet` ($2{,}00\text{ kg}$): **$MS_e = -0{,}83$** (também viola Murakami para defeitos $20$–$100\ \mu\text{m}$).
  - **Nota sobre dano espectral $D$:** $D_{\text{Dirlik}} = 1{,}82 \times 10^{-15}$, $D_{\text{TB}} = 1{,}63 \times 10^{-15}$, $D_{\text{Steinberg}} = 2{,}39 \times 10^{-15}$ (trilho macro). São artefatos de extrapolação de Basquin muito abaixo de $\sigma_e$ e **não** devem ser citados como prova primária de vida.
- **Baselines (`guided_rails`, mesma massa $0{,}1672\text{ kg}$):** $\mathbf{x}^*$ ($859{,}33\text{ Hz}$) supera chapa maciça equivalente ($385{,}32\text{ Hz}$, $2{,}23\times$), mas fica abaixo da treliça em X $45^\circ$ ($991{,}12\text{ Hz}$, $+15{,}3\%$) e do esqueleto sem painéis ($2140{,}30\text{ Hz}$, $0{,}1333\text{ kg}$).
- **Maturidade:** Verificação **exclusivamente computacional**. Não reivindicar TRL formal, qualificação de voo, ensaio em shaker ou validação experimental.

---

## 6. Fluxo de Governança para Agentes

- **Nunca** hardcoded valores FEA em texto/tabelas; sempre ler de `truth.json` ou rodar `make check`.
- **Manter separação rigorosa** entre resultados FUV v3.0 e documentos históricos em `docs/adr/0001..0007.md`, `benchmarks/sota_assessment/` e `docs/archive/`.
- **Publicações em andamento (apenas 2 artigos):** Aerospace Science and Technology (AST) e Engineering Applications of Artificial Intelligence (EAAI) — ambos *em preparação* (nunca *Submitted*).
