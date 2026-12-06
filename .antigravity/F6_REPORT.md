# Relatório F6 — Livro SpringerBriefs (plano mestre §8.1, mapa §9)

**Executor:** Claude Code · **Data:** 2026-10-20 · **Base:** FUV v2.1 (`truth.json`, commit `6d7f0b7` + F0–F4, nada commitado)
**Obra:** `Entregas-finais/04-Monografia-SpringerBriefs/` (fora do git; backup `backups/springer_brief_pre_F6_20261019_2041.tar.gz`)

## Resultado

| Critério do ticket | Estado |
|---|---|
| `main.pdf` entre 105 e 122 páginas | **111 páginas**, 0 erros, 0 referências/citações indefinidas, 0 overfull boxes |
| Zero números digitados | todos os resultados vêm de `springer_brief_numbers.tex` (817 macros `\fuv…`/`\sb…`) e de 18 tabelas geradas em `tables/` |
| `scripts/export_springer_brief_artifacts.py` | macros + 18 tabelas + 8 listagens + 12 figuras (esquemas e dados) |
| `tests/test_springer_brief_artifacts.py` | 8 testes verdes (ver abaixo) |
| `\abstract*`, `\abstract`, `svgraybox` em cada capítulo | sim, nos 6 capítulos (testado) |
| Prefácio com nota das obras companheiras + Data availability | sim (`andrade2026ast`, `andrade2026eaai`; URL do repositório; DOI fica para o depósito) |
| Índice remissivo 100+ termos | `main.ind` com 195 entradas de primeiro nível |
| Bibliografia `spphys`, 70+ referências com DOI autêntico | 98 entradas, **94 citadas**; DOIs reconferidos no Crossref (título e ano) |
| Suíte completa | **193 passed, 3 skipped** (1 aviso pré-existente de depreciação do `torch.jit`) |

## O que mudou no livro

- **Título:** *Re-entrant Cellular Panels for an Additively Manufactured 1U CubeSat Chassis — From 2D Auxeticity to 3D X-Bracing, Launch Vibration and Surrogate-Assisted Design* (opção do plano §8.1).
- **Cap. 1:** sem promessa de atenuação nem MS de choque (choque vira *outlook*); quase-estático 15 g por eixo com 2,00 kg; PSD de qualificação GSFC-STD-7000B com integral fechada por segmento (14,14 g); níveis qualificação/protoflight/aceitação; CQC completa e forma quadrática de von Mises (Segalman); três conjuntos de FS (5001B, 7000B aleatório, 7000B só análise); D ≤ 0,25 como prática + margem equivalente em tensão; exemplo de Steinberg que reproduz o dano do solver (testado); travamento térmico com macros; tabela de rastreabilidade de requisitos; comparação com Miles (68,2 g contra 15,40 g do FEA).
- **Cap. 2:** derivação 2D corrigida (V01, V03, V04); critério de cruzamento com espessura; **contagem de Maxwell nova** (ver divergências); homogeneização com detalhes de implementação, jitter e ε; tabela de convergência, constantes ELAS_ORTH, giroide; densidade analítica inválida para células cruzadas (0,478 em x₀); Bloch sem gaps; outras topologias.
- **Cap. 3:** metalurgia e processo sem selos; construção vertical (48,6° > 45°), inclinação de 45° descartada (3,6°); quadros horizontais exigem chanfro ou suporte; 115 HV (100–125) da literatura; checagem *as-built* (t⁻² conservador, MS +3,20 com FS 2,0); Murakami com 115 HV; K_t ≤ 5 declarado (sem Inglis, sem submodelo); checklist com status "computed/target/to be verified".
- **Cap. 4:** só scikit-fem P2 + Code_Aster 17.4 (sem CalculiX/OpenRadioss/pré-tensão); V&V 10; malha 16×32 real; tabela de 12 modos; Richardson do chassi; resíduo estático e aceleração absoluta; suportes (guiado × engastado); custo por análise.
- **Cap. 5:** arquitetura e perda reais do código (2 blocos, λ_phys 0,15 × 0,05 = 0,0075, λ_mono 0,10); domínios de treino e busca; protocolo e fontes de vazamento; NSGA-II 40×25, TOPSIS 0,35/0,45/0,20; não dominância de x*; viés explicado por λ_mono (ablação completa de 12 variantes + réplicas); benchmark de 30 sementes e BO no FEA.
- **Cap. 6:** tensões nas paredes (cota 23,10 MPa e RVE 13,69 MPa, eixo lateral), margens (mínima +3,98, só análise), fadiga com 4 métodos em 3 níveis, Murakami, memorial, tolerâncias, hipóteses revisitadas, diretrizes, *outlook* (choque, ensaios), limitações §4.3.
- **Apêndices:** A = deck Code_Aster **executado** (copiado do run, NMAX_FREQ = 12); B = código extraído com `inspect` (perda, rede, solver, Richardson, geometria); C = reprodutibilidade e proveniência; D = fórmulas do memorial; E = ficha técnica de x*.
- **Figuras:** as figuras antigas do livro eram legadas (a PSD trazia "Design #28", 579,6 Hz e −12,6 dB; o isométrico, 0,116 kg e "ν = −0,43"). Todas foram regeneradas a partir do código; saíram as de origem não documentada (P-POD explodido, interface) e as de 45°/Tet10/SRS.

## Divergências em relação ao texto do ticket (os números seguem o código)

1. **Título:** o do ticket ("…with Auxetic Metamaterials…") é proibido pela §5.1 e contradiz o achado central; usei a opção do plano §8.1.
2. **Malha 16×32:** o código dá **17 088 tetraedros, 34 056 nós P2 e 102 168 GDL** (5 700 vértices), não "43 808 nós".
3. **λ_phys = 0,05:** no código λ_phys = 0,15 e ga_weight = 0,05; o peso efetivo de Gibson–Ashby é 0,0075 (V16).
4. **"∂f₁/∂ρ < 0 em 23% do DoE":** o dado é: 23% dos **pares** em que a densidade analítica cresce têm f₁ menor.
5. **Maxwell:** a contagem correta por célula periódica é b = 3, j = 2 (b − 2j = −1, Z = 3) na célula aberta e **b = 8, j = 4 (b − 2j = 0, Z = 4)** na cruzada: cada parede inclinada cruza duas da família oposta e as paredes verticais se fundem em colunas. Implementada em `src/core/geometry.py::maxwell_cell_count` e conferida por um grafo periódico explícito (hypothesis). Minha primeira contagem analítica (6, 3) estava errada e foi corrigida pelo teste.
6. **Bloch:** os ramos acústicos começam em 0 e atravessam a banda de lançamento; o correto é "nenhum gap completo até 209 kHz, primeiro ramo óptico em 128 kHz".
7. **Apêndice A:** o deck antigo (DYNA_ALEA_MODAL, pré-tensão, CalculiX, OpenRadioss) nunca foi executado e saiu; a resposta aleatória é calculada no scikit-fem.
8. **Bibliografia:** sanaei2020 corrigido para ano 2021 (chave mantida); DOI de lanczos1950 incluído; merkt2015 (DOI 404), ecss2019 e irvine2021 retirados; entradas antigas do livro não verificadas (swartwout2024, cui2025, beigrezaee2026, zimmerman2026 etc.) não foram trazidas.
9. **Densidade aberta:** a fórmula analítica dá 0,212 na célula aberta contra ~0,20 do voxel (Monte Carlo 0,2002): "próxima", não idêntica.

## Código alterado fora do livro

- `src/core/geometry.py`: `maxwell_cell_count` (nova).
- `scripts/generate_real_fea_figures.py`: figura de fadiga lê `truth.json` (FUV v2.1, três níveis de tensão), aceita `out_dir`; no modo `<dir> en` também gera a fadiga. Os 1,72/8,60 digitados saíram.
- `scripts/generate_tcc_schematics_pt.py`: parâmetro `lang` (padrão `pt`, o TCC não muda).
- `docs/FIGURE_PROVENANCE.md` e README (linha da F6).
- `ruff` limpo nos arquivos novos; o repositório inteiro tem ~500 avisos pré-existentes (não tratados).

## Pendências para o usuário/orquestrador

- Tag + DOI Zenodo do repositório (o prefácio diz "will be deposited before publication").
- Direitos de reutilização: nenhuma figura ou tabela dos artigos foi reutilizada; os layouts são novos, mas os dados são os mesmos (citados).
- Revisão humana de estilo (G10) e conferência das referências sem DOI (normas, livros, anais).
