# Relatório F2 — TCC (checklist §8.5 do plano mestre)

**Executor:** Claude Code · **Data:** 2026-10-18/19 · **Base:** FUV v2.1 (`truth.json`) · nada commitado
**Obra:** `Entregas-finais/03-TCC-Graduacao-UESC/` (fora do git; cópia prévia em `backups/tcc_uesc_pre_F2_20261018_2209.tar.gz`)
**Verificação:**
- `pdflatex` ×2 → **50 páginas**, 0 erros, nenhum "??".
- Suíte `171 passed, 3 skipped`.
- Varredura legada (`tools/scan_legacy.py`) no TCC: **27 → 3** ocorrências, todas legítimas:
  - uma frase que nega a auxeticidade;
  - a menção de que o CalculiX não foi usado;
  - um rótulo interno, já renomeado.

---

## 1. Fonte única de verdade dentro do LaTeX

- **Macros:** os números do TCC deixaram de ser digitados. `scripts/export_fuv_macros.py` gera `pacotes/fuv-v21.tex`, com 335 macros `\fuv...`, a partir do `truth.json`. O `Main.tex` carrega esse arquivo, e o `siunitx` formata os valores com vírgula decimal.
- **Teste `tests/test_fuv_macros.py`:** confere que cada macro é o valor arredondado do `truth.json` e que o `.tex` está sincronizado. O teste é pulado se `Entregas-finais/` não existir no checkout.
- **Novas chaves no `truth.json`:**
  - `material`: entradas de `configs/`, com ρ_s = 2680 kg/m³ (decisão 7).
  - `surrogate_bias_rounds`: as 4 rodadas de viés que têm artefato.
- **Rodada descartada:** a rodada "190 amostras, rede única, −2,95%" citada no plano **não tem artefato** (foi sobrescrita) e saiu da tabela. Em seu lugar entra a rodada com DoE na malha 12×24 (−4,07%).

## 2. Itens do checklist mínimo (§8.5)

| Item | O que foi feito |
|---|---|
| **M1** Fig. 1 em português | Novo esquema isométrico (`scripts/generate_tcc_schematics_pt.py`) a partir da geometria do modelo FEA: trilhos, quadros, painéis com o padrão de x\*. Sem "#28", 0,116 kg, −0,43 ou −12,6 dB, e sem números de desempenho |
| **M2** Resumo e abstract | ~300 palavras cada. x₀ = célula de referência e x\* = projeto selecionado. Inclui as 230 análises e os valores da FUV v2.1 (f₁ 866,43 Hz, T 1,092, margem mínima 3,98, tensão local 13,69 MPa), a dependência de ε da célula não cruzada e a frase "nenhum ensaio físico" |
| **M3** §3.4.1 | Retirados 174,1 MPa, 0,057, 0,082, 548,2 Hz, +0,018, +0,246, 270 MPa, E_v = 63,49, 99,85% e "certificada". Os efeitos de rugosidade e de escala ficaram qualitativos, declarados como limitação. O parágrafo de ΔK com "microtomografia observada" foi trocado pelo critério de Murakami usado no código |
| **M4** Critérios e hipóteses | Tabela "critério × resultado × atendido?" no Cap. 6 (Tab. `tab:conc-criterios`). H1 = **não avaliada**, por falta do baseline de painéis maciços. H2 = refutada. H3 reescrita sem *speedup* e sem TRL de hardware, julgada parcialmente confirmada. Objetivos 5–7 reformulados no Cap. 2 e declarados **não cumpridos na formulação original** no Cap. 6 |
| **M5** Metodologia = o que foi feito | Cap. 4 reescrito. Saíram CalculiX, Gmsh no chassi e massa concentrada da carga útil. Entraram: malha P2 estruturada no scikit-fem; verificação modal no Code_Aster com ELAS_ORTH a partir de C^H; carga útil distribuída nos trilhos; apoios explícitos por eixo; RVE com jitter; arquitetura e perda reais do surrogate (V16/V17); dois domínios (V18); configuração do NSGA-II (V19); memorial da C21 |
| **M6** Eq. 4 e Fig. 3 | ν\* = −sinθ(h/l − sinθ)/cos²θ, com −2,77 e −8,04. Convenção única de θ positivo a partir da horizontal: saíram φ, θ_def e "θ < 0". Fig. 3 redesenhada a partir do indicador real do RVE, com x₀ cruzada e a variante não cruzada lado a lado |
| **M7** Tabela de PSD, §3.3.2 e normas | PSD de qualificação (0,026 / +6 dB / 0,16 / −6 dB / 0,026), conforme V06. Fatores de segurança: tabela de três níveis (5001B protoflight; 7000B aleatória; 7000B só análise), conforme V07 e decisão 5. D ≤ 0,25 apresentado como prática de projeto (V09). A fadiga é aplicada à tensão macroscópica e à local. 5020B e V&V 20 retiradas |

## 3. Itens da versão final (depósito)

| Item | Estado |
|---|---|
| **M8** Memorial de x\* (C21) | Feito: 2,0 kg; 15 g por eixo, com FEA; mola de 40 e 55,6 N; comprimento livre real; parede vertical; Helicoil; construção vertical. Tabela `tab:res-memorial` |
| **M9** Convergência do chassi | Feito: tabela da C12 com Richardson. O "< 6%" saiu |
| Figuras em português | Feito: fluxograma (5 etapas, N lido do truth), paridade, Pareto e PSD (`generate_real_fea_figures.py <dir> pt`, que agora lê `x_star_fuv_v21.json`). As figuras de L-PBF a 45° saíram do texto (decisão 4) |
| Lista de siglas | Feito: 15 siglas sem uso removidas; GCI, SBX, STEP e TRL adicionadas |
| ε na lista de símbolos | Feito: lista reescrita (ε, ℂᴴ, A_v, Σ, K_t, θ a partir da horizontal) |
| Referências | 15 órfãs removidas (inclui Gal, Kennedy, Lakshminarayanan e Roache). A entrada NASA 2022 passou a ser a NASA-STD-5001B. NASA 2021a = STD-6030 e 2021b = GSFC-STD-7000B. Adicionadas: Benasciutti & Tovo 2005, Celik et al. 2008, Dirlik 1985, Gustafsson & McBain 2020 e Segalman et al. 2000 |
| Apêndice A (repositório) | Feito: URL pública, cadeia truth.json → macros e comandos das figuras. **O hash do commit ficou pendente** |
| Separador decimal | Feito via `siunitx`; as figuras usam vírgula |

## 4. Decisões do orquestrador aplicadas no texto

- **Decisões 1 a 9:** todas aplicadas.
- **Notas do executor incorporadas à redação:**
  - x₀ é sensível a ε; só x\* é insensível.
  - O "autossuportado" vale para as hastes; quadros e faces horizontais não foram verificados.
  - A margem de +3,98 é "por análise", não "qualificada".
  - Com trilhos guiados, a conclusão é "transmite sem amplificar"; a amplificação aparece só com os pés engastados.
  - ε = 1e−5 ainda não é o limite convergido.
  - A C19 compara bases diferentes, e isso aparece na legenda do Pareto.
- **Viés do surrogate:** o raciocínio foi corrigido no texto. Subestimar f₁ **não** é exploração do erro pelo otimizador.

## 5. Código alterado ou criado na F2

- **Novos:** `scripts/export_fuv_macros.py`, `scripts/generate_tcc_schematics_pt.py` e `tests/test_fuv_macros.py`.
- **`scripts/generate_real_fea_figures.py`:**
  - parâmetros de idioma e de diretório de saída;
  - x\* lido de `x_star_fuv_v21.json`;
  - **removido o *fallback* silencioso** com valores digitados (868,79 / 0,169 / 1,092);
  - T na legenda com base 14,1 (V14).
- **Outros scripts:**
  - `scripts/generate_cae_workflow_figure.py`: 5 etapas.
  - `scripts/run_f1_x_star_update.py`: o artefato agora inclui as PSDs.
  - `scripts/build_truth_json.py`: novas chaves `material` e `surrogate_bias_rounds`.

## 6. O que falta

**Depende do usuário (dados ou ações que o executor não pode fornecer):**
1. **Ficha catalográfica**, emitida pela biblioteca da UESC.
2. **Folha de aprovação** preenchida (banca e data).
3. **Hash do commit** no Apêndice A, depois que o usuário revisar e commitar.
4. **Troca de título:** depende de consulta ao Colegiado. O título atual foi mantido.
5. **Embargo do depósito**, a solicitar à UESC.
6. **Segurança:** o remoto `origin` em `.git/config` contém um token do GitHub em texto claro. Revogar o token e trocar a URL antes de qualquer push.

**Não verificado ou não feito pelo executor:**
7. **Referências divergentes (§10.1 do plano):** as 5 não foram conferidas contra os DOIs. As entradas de Maconachie e Aboulkhair parecem corretas. Os dados das 5 referências novas vieram da memória do executor e devem ser conferidos.
8. **Fonte da pré-carga da mola do P-POD (V13):** 40 N e 55,6 N são reportados lado a lado, sem fonte; escolher um valor e citá-lo.
9. **Helicoil:** diâmetro STI de 3,65 mm e fator de área de 0,5 são estimativas; confirmar no catálogo do inserto.
10. **NASA-STD-6030:** não foi consultada.
11. **Overhang dos quadros e das faces horizontais** na construção vertical: não verificado.
12. **Revisão visual página a página do PDF:** o usuário está fazendo.

**Fora do escopo da F2 (vai para a F4 ou para o livro):**
13. A figura `sota_pareto_spectral_fatigue` (livro) ainda tem 1,72 e 8,60 digitados.
14. `scripts/generate_scientific_figures.py` continua capaz de sobrescrever figuras reais (`docs/FIGURE_PROVENANCE.md`).
15. Os demais manuscritos (livro e artigos) ainda citam a FUV v2: 868,79 Hz, ν = −1,48 e "1,6/2,0 NASA-STD-5001".
