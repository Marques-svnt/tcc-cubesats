"""F0: the SSoT is rebuilt from the code artifacts and stays consistent with them."""

import json
from pathlib import Path

import pytest


def test_truth_is_rebuilt_from_artifacts() -> None:
    from scripts.build_truth_json import build_truth

    t = build_truth()
    val = json.loads(Path("data/processed/t06_optimization_validation.json").read_text())
    new = json.loads(Path("data/processed/x_star_fuv_v30.json").read_text())
    v21 = json.loads(Path("data/processed/x_star_fuv_v21.json").read_text())
    studies = json.loads(Path("data/processed/f1_chassis_studies.json").read_text())
    # FUV v3.0: x* from the F7-T01 converged C^H (RVE 96, jitter 0, eps 1e-5) = the C08 guided case of the F1 studies;
    # FUV v2.1 (RVE 192, eps 1e-3) and FUV v2 (RVE 48) values kept as history
    assert t["x_star"]["first_natural_freq_hz"] == new["fea"]["first_natural_freq_hz"]
    assert t["x_star"]["first_natural_freq_hz"] == pytest.approx(
        studies["c08"]["cases"]["guided_rails_z"]["f1_hz"], rel=1e-9
    )
    assert t["x_star"]["code_aster_max_rel_diff_first12"] < 1e-4
    assert (
        t["x_star_fuv_v21_history"]["first_natural_freq_hz"]
        == v21["fea"]["first_natural_freq_hz"]
        == studies["c01"]["cases"]["rve192_jitter_eps0.001"]["f1_hz"]
    )
    assert (
        t["x_star_fuv_v2_history"]["first_natural_freq_hz"]
        == val["scikit_fem_16x32"]["first_natural_freq_hz"]
    )
    assert (
        t["stress_and_fatigue_x_star"]["sigma_3sigma_vm_mpa"]
        == new["fea"]["peak_3sigma_stress_mpa"]
    )
    assert round(t["reference_cell_x0"]["nu_2d_beam_theory"], 2) == -2.77
    assert t["margins_x_star"]["fs_test_verified_1.25_1.40"]["ms_yield_local_kt5"] > 0.0


def test_truth_carries_the_f1_calculations() -> None:
    """F1: every blocking calculation (C01-C03, C08, C11, C12, C15, C19, C21) is read from its artifact."""
    from scripts.build_truth_json import build_truth

    t = build_truth()
    assert t["version"] == "FUV v3.0"
    for key in (
        "F1_C03_C02_C01_rve",
        "F1_chassis_C01_C08_C12",
        "F1_C11_local_stress",
        "F1_C15_margins",
        "F1_C19_nondominance_topsis",
        "F1_C21_memorial",
        "F1_baselines",
        "F1_resolved_panel",
    ):
        assert key in t and t[key]["source"].startswith("data/processed/f1_")
    assert t["F1_C15_margins"]["min_margin_design_case"] > 0.0
    c19 = json.loads(Path("data/processed/f1_c19_nondominance_topsis.json").read_text())
    for form in (t["F1_C19_nondominance_topsis"], t["F1_C19_nondominance_topsis"]["formulation_b"]):
        assert form["dominance_all"]["x_star_non_dominated"] == (
            form["dominance_all"]["n_dominating_samples"] == 0
        )
    assert t["F1_C19_nondominance_topsis"]["formulation_b"] == c19["formulation_b"]
    assert (
        t["stress_and_fatigue_x_star"]["fatigue_primary_stress_ratio"]["min_ms"]["ms"]
        < t["stress_and_fatigue_x_star"]["stress_equivalent_fatigue_margin"]
    )


def test_truth_carries_the_f3_calculations() -> None:
    """F3: C16 ablation/baselines, C17 benchmark and C18 FEA-in-the-loop BO are read from their artifacts."""
    from scripts.build_truth_json import build_truth

    t = build_truth()
    c16 = json.loads(Path("data/processed/f3_c16_surrogate_ablation.json").read_text())
    assert (
        t["F3_C16_surrogate_ablation"]["source"] == "data/processed/f3_c16_surrogate_ablation.json"
    )
    prod = t["F3_C16_surrogate_ablation"]["variants"]["resnet_ga0.0075_mono0.1"]
    assert prod == c16["variants"]["resnet_ga0.0075_mono0.1"]
    assert t["F3_C17_benchmark"]["source"] == "data/processed/f3_c17_benchmark.json"
    assert t["F3_C17_benchmark"]["reference_point"][1] > 1.11
    assert t["F3_C18_fea_bo"]["source"] == "data/processed/f3_c18_fea_bo.json"
    assert (
        t["F3_C18_fea_bo"]["n_seeds"] >= 10
        and len(t["F3_C18_fea_bo"]["hv_norm"]["qlognehvi_on_fea"]["per_seed"]) >= 10
    )
    assert "fuv_v30_converged_c_h" in t["F3_C16_surrogate_ablation"]["x_star"]["fea"]
    for v in t["F3_C16_surrogate_ablation"]["variants"].values():
        assert set(v["f1_bias_domains"]) == {
            "x_star_fuv_v30",
            "external_all",
            "external_crossing_cells",
            "external_10_nearest_x_star",
        }
        assert "external_cross_conformal_coverage" in v["calibration"]
