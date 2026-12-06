"""F0 / F7-T03: freezes the Single Source of Truth (truth.json, FUV v3.0) from code outputs only.

FUV v3.0: x* and every F1/F3 artifact on the F7-T01 converged panel C^H (RVE 96, jitter seed 0, eps 1e-5);
FUV v2.1 (RVE 192, eps 1e-3) and FUV v2 (RVE 48, regular sub-grid) values are kept under *_history keys.

Every value is read from a data/processed or reports artifact or recomputed by a src/ function;
"source" fields name the origin. Rerun after any new calculation.
"""

import csv
import json
import logging
import subprocess
from pathlib import Path

from src.core.geometry import calculate_analytical_poisson_ratio
from src.core.settings import get_settings

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_truth() -> dict:
    """Assembles the SSoT dictionary."""
    mat = get_settings().alsi10mg
    hom = _load(P / "homogenization_reentrant_vs_gyroid.json")
    fa = _load(P / "frente_a_engineering_checks.json")
    ch = _load(P / "chassis_fea_results.json")
    val = _load(P / "t06_optimization_validation.json")
    fat = _load(P / "spectral_fatigue_and_murakami_results.json")
    sur = _load(ROOT / "reports" / "surrogate_real_fea_metrics.json")
    with open(P / "moo_benchmark_30runs.csv", encoding="utf-8") as f:
        bench = list(csv.DictReader(f))
    x0, xs = fa["canonical_geometry"], val["x_star"]
    new = _load(P / "x_star_fuv_v30.json")  # FUV v3.0: x* with the F7-T01 converged panel C^H
    v21 = _load(P / "x_star_fuv_v21.json")
    c21 = _load(P / "f1_c21_memorial.json")
    s3 = new["fea"]["peak_3sigma_stress_mpa"]
    sy, su = mat.strength_limits.yield_strength_mpa, mat.strength_limits.ultimate_tensile_strength_mpa

    def margins(fs_y: float, fs_u: float) -> dict:
        return {"ms_yield_macro": sy / fs_y / s3 - 1, "ms_yield_local_kt5": sy / fs_y / (5 * s3) - 1,
                "ms_ult_macro": su / fs_u / s3 - 1, "ms_ult_local_kt5": su / fs_u / (5 * s3) - 1}

    d_max = max(new["spectral_fatigue_120s"][k] for k in ("d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg"))
    m = mat.fatigue_properties.basquin_exponent_m
    truth = {
        "version": "FUV v3.0",
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "material": {"young_modulus_gpa": mat.material.young_modulus_gpa, "poisson_ratio": mat.material.poisson_ratio,
                     "density_kg_m3": mat.material.density_kg_m3, "yield_mpa": sy, "ultimate_mpa": su,
                     "vickers_hv_literature": new["murakami"]["hv_assumed"][1], "basquin_m": m,
                     "basquin_c": mat.fatigue_properties.basquin_constant_c, "source": "configs/material_alsi10mg.yaml"},
        "reference_cell_x0": {**x0, "h_over_l": fa["h_over_l"], "two_sin_theta": fa["two_sin_theta"],
                              "nu_2d_beam_theory": calculate_analytical_poisson_ratio(x0["theta_deg"], x0["h_mm"], x0["l_mm"]),
                              "nu_2d_beam_theory_h25": calculate_analytical_poisson_ratio(x0["theta_deg"], 25.0, x0["l_mm"]),
                              "depowdering_gap_mm": fa["depowdering_gap_mm"],
                              "source": "src/core/geometry.py; data/processed/frente_a_engineering_checks.json"},
        "homogenization_x0": {k: hom["mesh_convergence_canonical"][k] for k in ("24", "48", "96")},
        "noncrossing_h25": fa["noncrossing_h25_homogenization"],
        "matched_density_reentrant_vs_gyroid": {k: {kk: v for kk, v in hom["matched_density_comparison"][k].items() if kk != "c_matrix_gpa"}
                                                for k in ("reentrant", "gyroid")},
        "bloch_x0": fa["dispersion_canonical"],
        "chassis_x0": {"f1_mesh_convergence_hz": ch["f1_mesh_convergence_hz"],
                       "code_aster_max_rel_diff_first12": ch["max_relative_difference_first12"],
                       "source": "data/processed/chassis_fea_results.json"},
        "x_star": {**xs, **{k: new["fea"][k] for k in ("relative_density_voxel", "m_structural_kg", "first_natural_freq_hz",
                                                        "peak_3sigma_stress_mpa", "critical_region", "payload_grms", "transmissibility_ratio")},
                   "code_aster_f1_hz": new["code_aster_f1_hz"], "code_aster_max_rel_diff_first12": new["code_aster_max_rel_diff_first12"],
                   "surrogate_f1_hz": new["surrogate_prediction"]["first_natural_freq_hz"],
                   "surrogate_relative_error": new["surrogate_relative_error"], "panel_c_h": new["panel_c_h"],
                   "source": "data/processed/x_star_fuv_v30.json"},
        "x_star_fuv_v21_history": {**xs, **{k: v21["fea"][k] for k in ("relative_density_voxel", "m_structural_kg", "first_natural_freq_hz",
                                                                         "peak_3sigma_stress_mpa", "payload_grms", "transmissibility_ratio")},
                                   "code_aster_f1_hz": v21["code_aster_f1_hz"], "panel_c_h": v21["panel_c_h"],
                                   "source": "data/processed/x_star_fuv_v21.json"},
        "x_star_fuv_v2_history": {**xs, **{k: val["scikit_fem_16x32"][k] for k in ("relative_density_voxel", "m_structural_kg", "first_natural_freq_hz",
                                                                                 "peak_3sigma_stress_mpa", "payload_grms", "transmissibility_ratio")},
                                  "code_aster_f1_hz": val["code_aster_f1_hz"], "code_aster_rel_diff": val["code_aster_vs_scikit_fem_f1_rel_diff"],
                                  "panel_c_h": "RVE 48 elements, regular voxel sub-grid (production)",
                                  "source": "data/processed/t06_optimization_validation.json"},
        "stress_and_fatigue_x_star": {"sigma_3sigma_vm_mpa": s3, **new["spectral_fatigue_120s"],
                                      "murakami": new["murakami"],
                                      # secondary only (F7-T02 / M5): the primary fatigue metric is the stress ratio below
                                      "stress_equivalent_fatigue_margin": (0.25 / d_max) ** (1 / m) - 1,
                                      "fatigue_primary_stress_ratio": c21["fatigue_stress_ratio"],
                                      "source": "data/processed/x_star_fuv_v30.json; data/processed/f1_c21_memorial.json"},
        "stress_and_fatigue_fuv_v2_history": {"sigma_3sigma_vm_mpa": fat["fea"]["sigma_3sigma_vm_mpa"], **fat["spectral_fatigue_120s"],
                                              "murakami": fat["murakami"],
                                              "source": "data/processed/spectral_fatigue_and_murakami_results.json"},
        "margins_x_star": {"fs_test_verified_1.25_1.40": margins(1.25, 1.40),
                           "note": "local_kt5 = K_t 5 on the rail stress (FUV v2, superseded by F1_C11 strut stresses); verified FS sets and strut-level margins: F1_C15_margins"},
        "surrogate_bias_rounds": [
            {"round": label, "file": f"data/processed/{name}",
             "surrogate_f1_hz": (r := _load(P / name))["surrogate_prediction"]["first_natural_freq_hz"],
             "fea_f1_hz": r["scikit_fem_16x32"]["first_natural_freq_hz"],
             "relative_error": r["surrogate_prediction"]["first_natural_freq_hz"] / r["scikit_fem_16x32"]["first_natural_freq_hz"] - 1}
            for label, name in (("160 samples, DoE on the 12x24 chassis mesh, single network", "t06_optimization_validation_12x24.json"),
                                ("160 samples, 16x32, single network", "t06_optimization_validation_16x32_base160.json"),
                                ("190 samples, 16x32, ensemble of 10", "t06_optimization_validation_ensemble190.json"),
                                ("230 samples, 16x32, ensemble of 10", "t06_optimization_validation.json"))
        ] + [{"round": "230 samples, 16x32, converged C^H (F7-T01), ensemble of 10", "file": "data/processed/x_star_fuv_v30.json",
              "surrogate_f1_hz": new["surrogate_prediction"]["first_natural_freq_hz"], "fea_f1_hz": new["fea"]["first_natural_freq_hz"],
              "relative_error": new["surrogate_relative_error"]["first_natural_freq_hz"]}],
        "surrogate": {"n_samples": sur["n_samples"], "n_seeds": sur["n_seeds"], "test_mean": sur["test_mean"],
                      "test_std": sur["test_std"], "source": "reports/surrogate_real_fea_metrics.json"},
        "moo_benchmark_30runs_earlier_surrogate": bench,
    }
    # F1 (plan section 7): blocking calculations, each read from its artifact when present
    f1 = {"F1_C03_C02_C01_rve": "f1_rve_studies.json", "F1_chassis_C01_C08_C12": "f1_chassis_studies.json",
          "F1_C11_local_stress": "f1_c11_local_stress.json", "F1_C15_margins": "f1_c15_margins.json",
          "F1_C19_nondominance_topsis": "f1_c19_nondominance_topsis.json", "F1_C21_memorial": "f1_c21_memorial.json",
          "F1_baselines": "f1_baselines.json", "F1_equivalent_solid_panel": "f1_equivalent_solid_panel.json", "F1_resolved_panel": "f1_resolved_panel.json",
          "F1_fatigue_limit_sensitivity": "f1_fatigue_limit_sensitivity.json", "F1_bloch_mesh_convergence": "f1_bloch_mesh_convergence.json",
          "F1_history_production_rve48": None}
    for key, name in f1.items():
        if name is None:  # F1 studies run with the FUV v2 production C^H, kept as history
            truth[key] = {n: f"data/processed/{n}" for n in sorted(p.name for p in P.glob("f1_*_production_rve48.json"))}
        elif (P / name).exists():
            d = _load(P / name)
            d.pop("solves", None)  # raw RVE solves stay in the artifact
            truth[key] = {**d, "source": f"data/processed/{name}"}
    # F3 (plan section 7): C16 surrogate ablation/baselines, C17 benchmark, C18 FEA-in-the-loop BO
    f3 = {"F3_C16_surrogate_ablation": "f3_c16_surrogate_ablation.json", "F3_C17_benchmark": "f3_c17_benchmark.json",
          "F3_C18_fea_bo": "f3_c18_fea_bo.json", "F3_tolerance_sensitivity": "f3_xstar_tolerance_sensitivity.json",
          "F3_C16_replicates": "f3_c16_replicate_ablation.json"}
    for key, name in f3.items():
        if (P / name).exists():
            d = _load(P / name)
            truth[key] = {**d, "source": f"data/processed/{name}"}
    wt = P / "fea_walltime.json"
    if wt.exists():
        w = _load(wt)
        truth["fea_wall_time_C20"] = {k: w[k] for k in ("mean_s", "std_s", "n_designs", "hardware", "mesh", "execution")}
    return truth


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    (ROOT / "truth.json").write_text(json.dumps(build_truth(), indent=2, default=float), encoding="utf-8")
    logger.info("Wrote truth.json")
