# Figure Provenance (FUV v3.0 — `truth.json`)

Obras: **TCC** = TCC UESC (`Entregas-finais/03-TCC-Graduacao-UESC/`), **SB** = livro SpringerBriefs, **AST** = *Aerospace Science and Technology* (em preparação), **EAAI** = *Engineering Applications of Artificial Intelligence* (em preparação).

Status: **dados** = gerada a partir de saída de solver em `truth.json` (FUV v3.0); **esquema** = ilustração geométrica/conceitual sem resultados numéricos de desempenho; **legado** = artefato pré-FUV v3.0 (proibido sustentar conclusões).

## Figuras Ativas (FUV v3.0 — `x_star_fuv_v30.json`)

| Figura | Obras | Script gerador | Fonte dos dados | Status |
| :--- | :--- | :--- | :--- | :---: |
| `bloch_dispersion_canonical` | TCC, SB, AST | `scripts/generate_real_dispersion_figure.py` | `truth.json` (`bloch_x0`, `F1_bloch_mesh_convergence`, malha 128) | dados |
| `parity_plots` | TCC, SB, EAAI | `scripts/generate_real_fea_figures.py` | `models/surrogate_ensemble/` sobre `data/processed/real_fea_chassis_doe.csv` ($R^2$ agrupado / 350 pares) | dados |
| `pareto_frontier` | TCC, SB, EAAI | `scripts/generate_real_fea_figures.py` | `real_fea_chassis_doe.csv` + `data/processed/x_star_fuv_v30.json` (projeção 2D de fronteira 3D) | dados |
| `psd_gevs_vs_payload_response` | TCC, SB, AST | `scripts/generate_real_fea_figures.py` | `data/processed/x_star_fuv_v30.json` + `artigo_I_psd_curves.json` (atenção: verificar unificação $T=1{,}090$ vs $1{,}092$) | dados |
| `sota_pareto_spectral_fatigue` | SB | `scripts/generate_real_fea_figures.py` | `truth.json` (`stress_and_fatigue_x_star`, FLife + Murakami) | dados |
| `cubesat_1u_isometric_assembly` | TCC, SB, AST | `scripts/generate_tcc_schematics_pt.py` / `export_springer_brief_artifacts.py` | geometria do modelo FEA em $\mathbf{x}^*$ (`x_star_fuv_v30.json`) | esquema |
| `cell_patterns`, `build_orientation` | SB, AST | `scripts/export_springer_brief_artifacts.py` / `export_artigo_I_artifacts.py` | `reentrant_wall_indicator`, `ChassisModelConfig` | esquema |
| `crossing_design_map`, `homogenization_convergence`, `chassis_convergence`, `transmissibility_function`, `doe_density_frequency`, `surrogate_bias_ablation`, `benchmark_hypervolume`, `tolerance_scatter` | SB, AST, EAAI | `scripts/export_springer_brief_artifacts.py`, `export_artigo_I_artifacts.py`, `export_eaai_artifacts.py` | `truth.json` (FUV v3.0: `F1_*`, `F3_*`) e `data/processed/x_star_fuv_v30.json` | dados |
| `fluxograma_cae` | TCC | `scripts/generate_cae_workflow_figure.py` | fluxo computacional | esquema |
| `auxetic_cell_geometry` | TCC | `scripts/generate_figures.py` | geometria paramétrica (cuidado: célula (a) é cruzada) | esquema |

## Figuras Legadas / Não Utilizadas nos Manuscritos FUV v3.0

As seguintes figuras pré-FUV v3.0 **não devem** ser incluídas em manuscritos ativos nem na apresentação de banca:
- `reports/pareto_frontier.png`, `reports/parity_plots.{png,pdf}` (duplicatas antigas removidas na limpeza FUV v3.0).
- `ppod_separation_shock_srs` (gerada por `openradioss_shock_runner.py` com fator de isolamento fixo 0,25 — **legado**).
- `tet10_mesh_refinement_notch_zoom` (malha demonstrativa Gmsh não usada nos resultados FUV v3.0).
- `phononic_dispersion_bandgap`, `multi_agent_workflow`, `lpbf_am_*` (substituídas ou descontinuadas).

## Riscos Registrados

1. **`scripts/generate_scientific_figures.py`** ainda sobrescreve `psd_gevs_vs_payload_response` e `sota_pareto_spectral_fatigue` com versões legadas se executado por último. Sempre executar `scripts/generate_real_fea_figures.py` por último (ou usar `make exports`).
2. **Divergência de definição identificada na auditoria (`[TCC-01]`, `[TCC-04]`):**
   - `psd_gevs_vs_payload_response` exibe $T = 1{,}090$ (divisor $14{,}1356\text{ G}_{\text{rms}}$ integrado) enquanto o texto principal usa $T = 1{,}092$ (divisor $14{,}1\text{ G}_{\text{rms}}$ nominal).
   - `parity_plots` exibe $R^2$ agrupado (*pooled*, 350 pares: `0.898 / 0.919 / 0.897`) enquanto tabelas de resumo reportam média por semente (`0.904 / 0.922 / 0.899`).
3. **Frescor de PDFs:** Garantir sempre que `timestamp(main.pdf) >= timestamp(figures/*.pdf)` após `make exports`.
