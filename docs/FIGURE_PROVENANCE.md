# Figure provenance (F0, FUV v2)

Obras: TCC = TCC UESC, BK = livro SpringerBriefs, P1/P2/P3 = artigos. Status: **dados** = gerada a partir de saída de solver do repositório; **esquema** = ilustração sem dados numéricos; **legado** = depende de modelo proxy ou calibrado e não pode sustentar conclusões.

| Figura | Obras | Script gerador | Fonte dos dados | Status |
|---|---|---|---|---|
| `bloch_dispersion_canonical` | BK | `scripts/generate_real_dispersion_figure.py` | `BlochFloquetAnalyzer.compute_dispersion_relation` (Bloch-FEM, x₀) | dados |
| `parity_plots` | BK, P3, TCC | `scripts/generate_real_fea_figures.py` | `models/surrogate_ensemble/` sobre `data/processed/real_fea_chassis_doe.csv` (teste de cada seed) | dados |
| `pareto_frontier` | BK, P3, TCC | `scripts/generate_real_fea_figures.py` | `real_fea_chassis_doe.csv` + `t06_optimization_validation.json` | dados |
| `psd_gevs_vs_payload_response` | BK, P2, TCC | `scripts/generate_real_fea_figures.py` | `spectral_fatigue_and_murakami_results.json` → `psd` (FEA de x\*) | dados |
| `sota_pareto_spectral_fatigue` | BK | `scripts/generate_real_fea_figures.py` | `spectral_fatigue_and_murakami_results.json` (FLife + Murakami) | dados |
| `fluxograma_cae` | TCC | `scripts/generate_cae_workflow_figure.py` | — | esquema |
| `auxetic_cell_geometry` | BK, P1, TCC | `scripts/generate_figures.py` | geometria paramétrica | esquema (conferir convenção de ângulo V04) |
| `cubesat_1u_isometric_assembly` | BK, P2, TCC | `scripts/generate_scientific_figures.py` | CAD | esquema |
| `lpbf_am_build_chamber`, `lpbf_am_scan_strategy` | BK, P1, TCC | `scripts/generate_lpbf_additive_manufacturing_figures.py` | — | esquema (o script contém selos "APPROVED"; revisar rótulos) |
| `lpbf_am_build_strategy_and_hatching` | BK | sem script no repositório | — | esquema, origem a documentar |
| `interface_cubesat_deployer`, `ppod_explodido` | BK, TCC | sem script no repositório | — | esquema, origem a documentar |
| `tet10_mesh_refinement_notch_zoom` | BK | `scripts/generate_via_a_figures.py` | malha de demonstração Gmsh, não usada nos resultados | esquema; legenda não pode sugerir verificação |
| `ppod_separation_shock_srs` | BK | `scripts/generate_scientific_figures.py` | `openradioss_shock_runner.py`: modelo analítico com fator de isolamento fixo 0,25 | **legado** (só com aviso de ilustrativo) |

## Livro SpringerBriefs (F6, FUV v2.1)

Todas as figuras do livro foram regeneradas na F6; as legadas (`interface_cubesat_deployer`, `ppod_explodido`, `lpbf_am_*`, `tet10_mesh_refinement_notch_zoom`, `ppod_separation_shock_srs`, `phononic_dispersion_bandgap`, `multi_agent_workflow` etc.) não são mais incluídas no texto.

| Figura do livro | Script gerador | Fonte dos dados | Status |
|---|---|---|---|
| `cubesat_1u_isometric_assembly` | `scripts/generate_tcc_schematics_pt.py` (`chassis_figure(out, lang="en")`, chamado por `export_springer_brief_artifacts`) | geometria do modelo FEA, padrão de x\* | esquema |
| `cell_patterns`, `build_orientation` | `scripts/export_springer_brief_artifacts.py` (`figures`) | `reentrant_wall_indicator`, `ChassisModelConfig` | esquema |
| `crossing_design_map`, `homogenization_convergence`, `chassis_convergence`, `transmissibility_function`, `doe_density_frequency`, `surrogate_bias_ablation`, `benchmark_hypervolume`, `tolerance_scatter` | `scripts/export_springer_brief_artifacts.py` (`data_figures`) | `truth.json`, DoE, `artigo_I_psd_curves.json` | dados |
| `parity_plots`, `pareto_frontier`, `psd_gevs_vs_payload_response`, `sota_pareto_spectral_fatigue` | `scripts/generate_real_fea_figures.py <livro>/figures en` | ensemble, DoE, `x_star_fuv_v21.json`, `truth.json` (fadiga: FUV v2.1, 3 níveis de tensão) | dados |
| `bloch_dispersion_canonical` | `scripts/generate_real_dispersion_figure.py` | Bloch-FEM de x₀ | dados |

## Riscos registrados

- `scripts/generate_scientific_figures.py` também escreve `psd_gevs_vs_payload_response` e `sota_pareto_spectral_fatigue` com as versões legadas. Rodá-lo depois de `generate_real_fea_figures.py` **sobrescreve as figuras reais**. Até ser corrigido, rodar sempre `generate_real_fea_figures.py` por último.
- A varredura `tools/scan_legacy.py` aponta rótulos legados dentro de `generate_scientific_figures.py`, `generate_via_a_figures.py`, `build_presentation_pptx.py` e `export_3d_cad_and_viewer.py` (`reports/scan_legacy_F0_baseline.txt`).
