"""F6: numbers, tables and listings of the SpringerBriefs monograph, from truth.json and code artifacts only.

Macros: every FUV v2.1 macro (prefix ``fuv``), the Artigo I and EAAI numbers renamed to the book prefix
(``artI…``/``eaai…`` -> ``sb…``, same functions, so the three works cite identical values) and the book-only
numbers (``sb…``). Tables are book layouts (not copies of the journal tables) written to ``tables/`` and included
with ``\\input``; listings are copied from the executed Code_Aster run and extracted from the source code, so the
appendices always show the code that produced the results.
Rerun after build_truth_json; tests/test_springer_brief_artifacts.py fails if the .tex files are stale.

Usage: ``.venv/bin/python -m scripts.export_springer_brief_artifacts``

Outputs (Entregas-finais/04-Monografia-SpringerBriefs/): springer_brief_numbers.tex, tables/tab_*.tex, listings/*
"""

import inspect
import json
import logging
import math
from collections.abc import Callable
from functools import cache
from pathlib import Path

import pandas as pd
import yaml

from scripts.export_artigo_I_artifacts import macro_values as arti_macro_values
from scripts.export_eaai_artifacts import macro_values as eaai_macro_values
from scripts.export_fuv_macros import NOMINAL

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "Entregas-finais" / "04-Monografia-SpringerBriefs"
MACRO_FILE = OUT_DIR / "springer_brief_numbers.tex"
TABLE_DIR = OUT_DIR / "tables"
LISTING_DIR = OUT_DIR / "listings"
ASTER_RUN = ROOT / "data" / "code_aster" / "f7_x_star_rve96"  # FUV v3.0 Code_Aster run of x*
DOE = ROOT / "data" / "processed" / "real_fea_chassis_doe.csv"
DOE_RVE48 = ROOT / "data" / "processed" / "real_fea_chassis_doe_production_rve48.csv"  # same designs, pre-F7 C^H (history)
G0 = 9.80665
# Illustrative inputs of the thermal-clearance stack-up of Chapter 1 (deployer and chassis widths, CTEs, soak cases).
THERMAL = {"w_can_mm": 100.40, "w_sat_mm": 100.00, "cte_can": 23.4e-6, "cte_sat": 21.0e-6,
           "dt_hot_k": 65.0, "dt_sat_cold_case_k": 30.0, "dt_can_cold_case_k": -60.0}
# Literature inputs of the as-built check of Chapter 3: down-skin roughness, Murakami geometry factor and pore size.
AS_BUILT = {"ra_downskin_mm": 0.025, "murakami_y": 0.65, "sqrt_area_um": 35.0}
# Nominal L-PBF exposure of Chapter 3 (literature-range targets for AlSi10Mg, not a qualified machine setting).
LPBF = {"power_w": 270.0, "speed_mm_s": 1181.0, "hatch_mm": 0.120, "layer_mm": 0.030}
# Illustrative post-processing inputs of Chapter 3 (literature ranges, not measured): residual stress left after stress relief
# and released on plate removal, powder d90, hard-anodize layer (type III) and the modulus of the porous anodic oxide.
POST = {"sigma_res_mpa": 20.0, "powder_d90_mm": 0.063, "anodize_mm": 0.050, "anodize_growth_out": 0.5, "e_oxide_gpa": 50.0}


@cache
def _material_yaml() -> dict:
    return yaml.safe_load((ROOT / "configs" / "material_alsi10mg.yaml").read_text(encoding="utf-8"))


def steinberg_bands(sigma_rms_mpa: float, nu0_hz: float, basquin_m: float, basquin_c: float,
                    duration_s: float = 120.0) -> list[dict[str, float]]:
    """Three-band Steinberg damage of the worked example, from the solver function used for truth.json.

    Args:
        sigma_rms_mpa: RMS von Mises stress.
        nu0_hz: Zero up-crossing rate of the stress PSD (cycle rate of the method).
        basquin_m: Basquin exponent.
        basquin_c: Basquin coefficient (MPa^m).
        duration_s: Exposure per axis.

    Returns:
        One dict per band (1, 2, 3 sigma) with stress, cycles, cycles to failure and damage.
    """
    from src.core.physics import calculate_steinberg_fatigue_damage

    _, det = calculate_steinberg_fatigue_damage(f_natural_hz=nu0_hz, peak_3sigma_stress_mpa=3.0 * sigma_rms_mpa,
                                                duration_seconds=duration_s, basquin_m=basquin_m, basquin_c=basquin_c)
    out = []
    for i in (1, 2, 3):
        s = det[f"sigma_{i}_mpa"]
        life = basquin_c * s ** (-basquin_m)
        out.append({"stress": s, "life": life, "damage": det[f"damage_band_{i}"], "cycles": det[f"damage_band_{i}"] * life})
    return out


def mesh_counts(n_div_xy: int, n_div_z: int) -> tuple[int, int, int]:
    """Tetrahedra, P2 nodes (vertices + edge mid-nodes) and DOFs of the chassis mesh."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig, build_chassis_mesh

    m = build_chassis_mesh(ChassisModelConfig(n_div_xy=n_div_xy, n_div_z=n_div_z)).mesh
    nodes = m.p.shape[1] + m.edges.shape[1]
    return m.t.shape[1], nodes, 3 * nodes


def _psd_segments() -> list[tuple[float, float, float, float, float, float]]:
    """GEVS qualification PSD segments: (f_a, f_b, W_a, W_b, slope dB/oct, mean square g^2), from configs/gevs_specs.yaml."""
    from src.core.settings import get_settings

    pts = [(p.freq, p.psd) for p in get_settings().gevs.random_vibration_psd.frequency_profile_hz]
    out = []
    for (fa, wa), (fb, wb) in zip(pts, pts[1:], strict=False):
        n = math.log(wb / wa) / math.log(fb / fa)  # W = wa (f / fa)^n
        ms = wa * fa * ((fb / fa) ** (n + 1) - 1) / (n + 1) if abs(n + 1) > 1e-12 else wa * fa * math.log(fb / fa)
        out.append((fa, fb, wa, wb, 10 * math.log10(2) * n, ms))
    return out


def _thermal() -> dict[str, float]:
    th = THERMAL
    hot_can, hot_sat = th["w_can_mm"] * th["cte_can"] * th["dt_hot_k"], th["w_sat_mm"] * th["cte_sat"] * th["dt_hot_k"]
    cold_can = th["w_can_mm"] * th["cte_can"] * th["dt_can_cold_case_k"]
    cold_sat = th["w_sat_mm"] * th["cte_sat"] * th["dt_sat_cold_case_k"]
    gap0 = th["w_can_mm"] - th["w_sat_mm"]
    red = cold_can - cold_sat
    return {"gapnom": gap0, "hot_can": hot_can, "hot_sat": hot_sat, "hot_gap": gap0 + hot_can - hot_sat, "cold_can": cold_can,
            "cold_sat": cold_sat, "cold_red": red, "residual": gap0 + red, "unilateral": 0.5 * (gap0 + red), "ms": gap0 / -red - 1}


def _surrogate_defaults() -> dict[str, float]:
    from src.neural.surrogate_model import (
        CubeSatSurrogateResNet,
        ResidualBlock,
        train_surrogate_model,
    )

    p = inspect.signature(train_surrogate_model).parameters
    r = inspect.signature(CubeSatSurrogateResNet).parameters
    return {"lambda_phys": p["lambda_phys"].default, "ga_weight": p["ga_weight"].default, "lambda_mono": p["lambda_mono"].default,
            "train": p["train_ratio"].default, "val": p["val_ratio"].default, "width": r["hidden_dim"].default,
            "blocks": r["num_blocks"].default, "dropout": inspect.signature(ResidualBlock).parameters["dropout_rate"].default}


def _miles(t: dict) -> float:
    """Miles' estimate of the payload G_rms with f1 of x*, the PSD at f1 and Q = 1 / (2 zeta) of the solver."""
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd
    from src.core.settings import get_settings

    f1 = t["x_star"]["first_natural_freq_hz"]
    q = 1.0 / (2.0 * get_settings().gevs.general.damping_ratio)
    return math.sqrt(math.pi / 2.0 * f1 * q * float(evaluate_nasa_gevs_psd(f1)))


def _v3_chassis_spec(t: dict) -> list[tuple[str, Callable[[], float], str]]:
    """FUV v3.0 chassis macros: supports (G2), baselines (G5), resolved panel (M2), wall margins/fatigue/buckling (M1, M5), boundary (M3)."""
    import numpy as np

    c11, c15, c21, cs = t["F1_C11_local_stress"], t["F1_C15_margins"], t["F1_C21_memorial"], t["F1_chassis_C01_C08_C12"]
    sup = {"Gd": "guided_rails", "El": "elastic_guides", "Cl": "clamped_feet"}
    mass = {"One": "payload_1p0kg", "Two": "total_2p00kg"}
    bl = {"Xs": "x_star", "Solid": "solid_panel_1p6mm", "SolidEq": "solid_panel_equal_mass", "Skel": "open_skeleton_no_panels",
          "Al": "machined_6061_frame", "Xb": "purpose_designed_x_brace"}
    bs = t["F1_baselines"]["summary"]
    fat, wb = c21["fatigue_stress_ratio"], c21["wall_buckling"]["factors"]["K1"]["random_3sigma"]
    fs = t["F1_fatigue_limit_sensitivity"]
    sw, ft = t["F3_tolerance_sensitivity"]["finite_wall_boundary_sweep"], t["F3_tolerance_sensitivity"]["f1_vs_thickness"]
    j = int(np.argmin(np.diff(sw["f1_hz"])))  # largest drop of the boundary sweep
    steps = np.diff(ft["x_star_crossing"]["f1_hz"])
    rp = t["F1_resolved_panel"]["runs"]
    ns = sorted(rp, key=int)
    spec: list[tuple[str, Callable[[], float], str]] = [
        *[(f"sbBl{n}{sn}Fone", (lambda d=d, sk=sk: bs[d][sk]["f1_hz"]), ".0f") for n, d in bl.items() for sn, sk in sup.items()],
        *[(f"sbBl{n}Mass", (lambda d=d: bs[d]["guided_rails"]["m_structural_kg"]), ".4f") for n, d in bl.items()],
        *[(f"sbBl{n}SigmaCl", (lambda d=d: bs[d]["clamped_feet"]["sigma_3sigma_max_xz_mpa"]), ".1f") for n, d in bl.items()],
        *[(f"sbBl{n}Dratio", (lambda d=d: t["F1_baselines"]["plate"][d]["bending_stiffness_ratio_vs_solid_1p6"]), ".3f") for n, d in bl.items()],
        ("sbBlXbThick", lambda: t["F1_baselines"]["x_brace"]["wall_thickness_mm"], ".3f"),
        ("sbBlRatioGd", lambda: bs["x_star"]["guided_rails"]["f1_hz"] / bs["solid_panel_equal_mass"]["guided_rails"]["f1_hz"], ".2f"),
        ("sbBlRatioCl", lambda: bs["x_star"]["clamped_feet"]["f1_hz"] / bs["solid_panel_equal_mass"]["clamped_feet"]["f1_hz"], ".2f"),
        *[(f"sbEqSolid{n}{k}", (lambda s=s, key=key, sc=sc: sc(t["F1_equivalent_solid_panel"]["supports"][s][key])), fmt)
          for n, s in (("Cl", "clamped_feet"), ("Gd", "guided_rails"))
          for k, key, sc, fmt in (("Thick", "t_equivalent_mm", float, ".3f"), ("Mass", "m_structural_kg", float, ".4f"),
                                  ("MassPct", "mass_ratio_to_x_star", lambda v: 100 * (v - 1), ".1f"))],
        ("sbMeshCombined", lambda: 100 * (lambda c: c["cases"]["16x32"]["f1_hz"] ** 2 / (c["convergence"]["f1_hz"]["richardson_fine3"]["extrapolated"]
                                                  * c["cases"]["16x32_layers3"]["f1_hz"]) - 1)(cs["c12"]), ".1f"),
        ("sbBlSolidEqThick", lambda: t["F1_baselines"]["plate"]["solid_panel_equal_mass"]["panel_thickness_mm"], ".3f"),
        ("sbBlSolidEqBuckle", lambda: min(t["F1_baselines"]["plate"]["solid_panel_equal_mass"]["buckling_factor_15g_2p00kg"].values()), ".1f"),
        *[(f"sbRes{q}{k}", (lambda n=n, kk=kk: 100 * rp[n]["relative_difference_homogenized_vs_resolved"][kk]), ".1f")
          for q, n in zip(("Lo", "Mid", "Hi"), ns, strict=True)
          for k, kk in (("Fone", "f1"), ("Shear", "stiffness_shear_x"), ("Comp", "stiffness_compression_z"), ("Mass", "mass"))],
        *[(f"sbRes{q}N", (lambda n=n: int(n)), ".0f") for q, n in zip(("Lo", "Mid", "Hi"), ns, strict=True)],
        *[(f"sbSup{sn}{mn}Fone", (lambda sk=sk, mk=mk: c11["cases"][f"{sk}|{mk}|x"]["f1_hz"]), ".1f") for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbSup{sn}{mn}DispX", (lambda sk=sk, mk=mk: c11["cases"][f"{sk}|{mk}|x"]["max_top_disp_3sigma_mm"]), ".3g") for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbSup{sn}{mn}GrmsX", (lambda sk=sk, mk=mk: c11["cases"][f"{sk}|{mk}|x"]["payload_grms"]), ".1f") for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbMsWall{sn}{mn}", (lambda sk=sk, mk=mk: c15["combinations"][f"{sk}|{mk}"]["min_wall_margin"]), ".2f") for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbSigWall{sn}{mn}", (lambda sk=sk, mk=mk: c15["combinations"][f"{sk}|{mk}"]["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"]), ".1f") for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbFatMs{sn}{mn}", (lambda sk=sk, mk=mk: fat["cases"][f"{sk}|{mk}"]["ms"]["wall_bound_kt5_over_rho"]["endurance_1e7_as_built_marin"]), ".2f")
          for sn, sk in sup.items() for mn, mk in mass.items()],
        *[(f"sbBuck{sn}", (lambda sk=sk: min(min(wb[f"{sk}|{mk}"].values()) for mk in mass.values())), ".1f") for sn, sk in sup.items()],
        # sensitivity of the fatigue margin to the endurance limit (EOS data sheet, Strauss & Loewisch 2024) and to sigma_u in Marin's factor
        *[(f"sbFatMsAlt{sn}{mn}", (lambda sk=sk, mk=mk: fs["cases"][f"{sk}|{mk}"]["wall_bound_kt5_over_rho"]["alt_strauss_10pct_nominal"]["as_built_marin"]), ".2f")
          for sn, sk in sup.items() for mn, mk in mass.items()],
        ("sbFatLimAlt", lambda: fs["machined_limits_mpa"]["alt_strauss_10pct_nominal"], ".0f"),
        ("sbFatSeAlt", lambda: fs["as_built_limits_mpa"]["alt_strauss_10pct_nominal"], ".1f"),
        ("sbFatEos", lambda: fs["inputs"]["eos_typical_lower_limit_mpa"]["value"], ".0f"),
        ("sbMatRhoMin", lambda: fs["inputs"]["eos_density_min_g_cm3"]["value"], ".2f"),
        ("sbMatSrSy", lambda: fs["stress_relieved_scenario"]["sigma_y_mpa"], ".0f"),
        ("sbMatSrSu", lambda: fs["stress_relieved_scenario"]["sigma_u_mpa"], ".0f"),
        *[(f"sbMsWallSr{sn}{mn}", (lambda sk=sk, mk=mk: fs["stress_relieved_scenario"]["ms_wall_bound"][f"{sk}|{mk}"]), ".2f") for sn, sk in sup.items() for mn, mk in mass.items()],
        ("sbFatStrNom", lambda: fs["inputs"]["strauss_nominal_amplitude_mpa"]["value"], ".0f"),
        ("sbFatStrEqTen", lambda: fs["inputs"]["strauss_equivalent_10pct_mpa"]["value"], ".0f"),
        ("sbFatStrEqFifty", lambda: fs["inputs"]["strauss_equivalent_50pct_mpa"]["value"], ".0f"),
        ("sbFatResStress", lambda: fs["inputs"]["strauss_residual_stress_mpa"]["value"], ".0f"),
        ("sbMurHundred", lambda: fs["murakami_HV100_sqrt_area"]["100um"], ".0f"),
        ("sbMurStrauss", lambda: fs["murakami_HV100_sqrt_area"]["129um"], ".0f"),
        *[(f"sbFatSu{n}", (lambda k=k: fs["sigma_u_mpa"][k]), ".0f") for n, k in (("TSix", "eos_t6_vertical"),)],
        *[(f"sbFatKa{n}", (lambda k=k: fs["sigma_u_sensitivity"]["guided_rails|payload_1p0kg"][k]["k_a"]), ".2f") for n, k in (("TSix", "eos_t6_vertical"),)],
        *[(f"sbFatMsSu{n}GdOne", (lambda k=k: fs["sigma_u_sensitivity"]["guided_rails|payload_1p0kg"][k]["ms_wall_bound"]), ".2f") for n, k in (("TSix", "eos_t6_vertical"),)],
        # mesh convergence of the Bloch-FEM bands of x0 (adopted mesh, previous mesh, change, coarse 8-element mesh)
        ("sbBlMeshFine", lambda: t["F1_bloch_mesh_convergence"]["adopted_mesh"], ".0f"),
        ("sbBlMeshPrev", lambda: t["F1_bloch_mesh_convergence"]["previous_mesh"], ".0f"),
        ("sbBlMeshDelta", lambda: 100 * t["F1_bloch_mesh_convergence"]["max_relative_change_adopted_vs_previous"], ".2f"),
        ("sbBlMeshCoarse", lambda: min(t["F1_bloch_mesh_convergence"]["meshes"]), ".0f"),
        ("sbBlOptMinCoarse", lambda: t["F1_bloch_mesh_convergence"]["per_mesh"][str(min(t["F1_bloch_mesh_convergence"]["meshes"]))]["band_min_hz"][3] / 1e3, ".0f"),
        ("sbFatKa", lambda: fat["k_a"], ".3f"), ("sbFatSe", lambda: fat["limits_mpa"]["endurance_1e7_as_built_marin"], ".1f"),
        ("sbFatSeMachined", lambda: fat["limits_mpa"]["endurance_1e7_machined"], ".0f"),
        ("sbMurMin", lambda: min(v for k, v in fat["limits_mpa"].items() if k.startswith("murakami")), ".0f"),
        ("sbMurMax", lambda: max(v for k, v in fat["limits_mpa"].items() if k.startswith("murakami")), ".0f"),
        ("sbWallLv", lambda: c21["wall_buckling"]["free_length_mm"]["vertical_wall"], ".2f"),
        ("sbWallLi", lambda: c21["wall_buckling"]["free_length_mm"]["inclined_upper"], ".2f"),
        ("sbWallCrV", lambda: c21["wall_buckling"]["critical_stress_mpa"]["K1"]["vertical_wall"], ".1f"),
        ("sbWallCrI", lambda: c21["wall_buckling"]["critical_stress_mpa"]["K1"]["inclined_upper"], ".1f"),
        ("sbBndCbefore", lambda: sw["clearance_mm"][j], "+.2f"), ("sbBndCafter", lambda: sw["clearance_mm"][j + 1], "+.2f"),
        ("sbBndFbefore", lambda: sw["f1_hz"][j], ".1f"), ("sbBndFafter", lambda: sw["f1_hz"][j + 1], ".1f"),
        ("sbBndFcrossMin", lambda: min(f for c, f in zip(sw["clearance_mm"], sw["f1_hz"], strict=True) if c <= 0), ".1f"),
        ("sbTstepNeg", lambda: -steps.min(), ".2f"), ("sbTcrossRange", lambda: np.ptp(ft["x_star_crossing"]["f1_hz"]), ".1f"),
        ("sbTopenRange", lambda: 100 * (ft["noncrossing_c_0p30"]["f1_hz"][-1] / ft["noncrossing_c_0p30"]["f1_hz"][0] - 1), ".1f"),
        *[(f"sbGuide{n}Fone", (lambda k=k: cs["guide"]["cases"][f"k{k}_x"]["f1_hz"]), ".1f") for n, k in (("A", "100"), ("B", "1000"), ("C", "10000"), ("D", "100000"))],
        ("sbClearNom", lambda: cs["guide"]["p_pod_clearance"]["unilateral_clearance_mm"]["nominal"], ".3f"),
        ("sbClearCold", lambda: cs["guide"]["p_pod_clearance"]["unilateral_clearance_mm"]["cold_soak"], ".3f"),
        *[(f"sbDamp{n}Grms", (lambda z=z: cs["damping"]["cases"][f"zeta{z}_z"]["payload_grms"]), ".2f") for n, z in (("A", "0.01"), ("B", "0.02"), ("C", "0.05"))],
        *[(f"sbDamp{n}T", (lambda z=z: cs["damping"]["cases"][f"zeta{z}_z"]["transmissibility"]), ".3f") for n, z in (("A", "0.01"), ("B", "0.02"), ("C", "0.05"))],
        *[(f"sbGuide{n}Disp", (lambda k=k: cs["guide"]["cases"][f"k{k}_x"]["max_top_disp_3sigma_mm"]), ".3f") for n, k in (("A", "100"), ("B", "1000"), ("C", "10000"), ("D", "100000"))],
    ]
    return spec


def _v3_spec(t: dict) -> list[tuple[str, Callable[[], float], str]]:
    """FUV v3.0 book macros: DoE regeneration (G3), C19 formulations (G1), C16 domains and conformal (G4), C18 seeds (M6)."""
    import numpy as np

    new, old = pd.read_csv(DOE), pd.read_csv(DOE_RVE48)
    g = ["theta_deg", "thickness_t", "length_l", "height_h"]
    if not np.allclose(new[g].to_numpy(), old[g].to_numpy()):
        raise ValueError("the RVE-48 history DoE does not hold the same designs as the converged DoE")
    clear = new["height_h"] - 2 * new["length_l"] * np.sin(np.radians(new["theta_deg"])) - new["thickness_t"]
    shift = 100 * (new["first_natural_freq_hz"] / old["first_natural_freq_hz"] - 1)
    c19, b = t["F1_C19_nondominance_topsis"], t["F1_C19_nondominance_topsis"]["formulation_b"]
    dg = c19["formulation_a_diagnostics"]
    var, rep = t["F3_C16_surrogate_ablation"]["variants"], t["F3_C16_replicates"]
    prod, plain, f1k = var["resnet_ga0.0075_mono0.1"], var["resnet_ga0_mono0"], "first_natural_freq_hz"
    xs = t["x_star"]
    own = [v["own_optimum"]["fea_16x32_converged_c_h"] for v in var.values()]
    better = [o for o in own if o["m_structural_kg"] < xs["m_structural_kg"] and o[f1k] > xs[f1k]]
    tests = rep["tests_mono_on_vs_off"]
    c18 = t["F3_C18_fea_bo"]
    spec: list[tuple[str, Callable[[], float], str]] = [
        ("sbDoeOpenN", lambda: (clear > 0).sum(), ".0f"), ("sbDoeOpenPct", lambda: 100 * (clear > 0).mean(), ".0f"),
        ("sbDoeShiftOpen", lambda: np.median(shift[clear > 0]), ".2f"), ("sbDoeShiftCross", lambda: np.median(shift[clear <= 0]), ".2f"),
        ("sbDoeShiftAll", lambda: np.median(shift), ".2f"), ("sbDoeShiftMin", lambda: shift.min(), ".1f"),
        ("sbDoeShiftTen", lambda: (shift.abs() > 10).sum(), ".0f"),
        ("sbATmin", lambda: dg["transmissibility_min"], ".4f"), ("sbATmax", lambda: dg["transmissibility_max"], ".4f"),
        ("sbATrange", lambda: 100 * dg["transmissibility_relative_range"], ".1f"),
        ("sbAEffMassXs", lambda: dg["f1_guided_effective_mass_fraction_mode1_x"]["x_star"], ".1e"),
        ("sbAEffMassMax", lambda: dg["f1_guided_effective_mass_fraction_mode1_x"]["max"], ".3f"),
        ("sbASkelGuided", lambda: dg["x_star_vs_open_skeleton_f1_hz"]["guided_rails"]["skeleton"], ".0f"),
        ("sbASkelClamped", lambda: dg["x_star_vs_open_skeleton_f1_hz"]["clamped_feet"]["skeleton"], ".0f"),
        ("sbAKnee", lambda: c19["knee"]["x_star_knee_rank"], ".0f"),
        ("sbBFront", lambda: b["pareto_front"]["n_points"], ".0f"), ("sbBDomAll", lambda: b["dominance_all"]["n_dominating_samples"], ".0f"),
        ("sbBRankAll", lambda: b["topsis_fea_data"]["x_star_rank"], ".0f"), ("sbBNall", lambda: b["topsis_fea_data"]["n_alternatives"], ".0f"),
        ("sbBRankFront", lambda: b["topsis_fea_pareto_front"]["x_star_rank"], ".0f"), ("sbBKnee", lambda: b["knee"]["x_star_knee_rank"], ".0f"),
        ("sbBTopFive", lambda: 100 * b["topsis_weight_sensitivity"]["fraction_x_star_top5"], ".0f"),
        ("sbBMsWall", lambda: b["x_star_ms_wall"], ".2f"), ("sbBMsNeg", lambda: b["n_ms_wall_negative"], ".0f"),
        ("sbBFoneClamped", lambda: b["x_star_objectives"]["f1_clamped_feet_hz"], ".1f"),
        ("sbBSigmaWall", lambda: b["x_star_objectives"]["wall_bound_sigma_3sigma_mpa"], ".2f"),
        ("sbBRhoGxz", lambda: b["spearman_objectives"]["f1_clamped_feet_hz|g_xz_over_rho_gpa"], ".3f"),
        ("sbBRhoGuided", lambda: b["spearman_objectives"]["f1_clamped_feet_hz|f1_guided_hz"], ".3f"),
        ("sbOwnBetterN", lambda: len(better), ".0f"), ("sbOwnN", lambda: len(own), ".0f"),
        ("sbOwnBetterTmin", lambda: min(o["transmissibility_ratio"] for o in better), ".4f"),
        ("sbOwnBetterTmax", lambda: max(o["transmissibility_ratio"] for o in better), ".4f"),
        ("sbXsT", lambda: xs["transmissibility_ratio"], ".4f"),
        *[(f"sb{n}Bias{d}", (lambda v=v, k=k: 100 * v["f1_bias_domains"][k]["mean"]), ".1f")
          for n, v in (("Prod", prod), ("Plain", plain)) for d, k in (("Cross", "external_crossing_cells"), ("Global", "external_all"))],
        ("sbProdConfVal", lambda: prod["calibration"]["validation_conformal_external_coverage"][f1k]["mean"], ".3f"),
        ("sbProdConfValSigma", lambda: prod["calibration"]["validation_conformal_external_coverage"]["peak_3sigma_stress_mpa"]["mean"], ".3f"),
        ("sbProdConfCross", lambda: prod["calibration"]["external_cross_conformal_coverage"][f1k], ".3f"),
        ("sbProdConfQ", lambda: prod["calibration"]["validation_conformal_q"][f1k]["mean"], ".2f"),
        ("sbGpConfValGrms", lambda: var["gp"]["calibration"]["validation_conformal_external_coverage"]["payload_grms"]["mean"], ".3f"),
        *[(f"sbRepTest{n}Cross{q}", (lambda p=p, k=k: tests[p]["ensemble_level_k5_external_crossing"][k]), fmt)
          for n, p in (("A", "resnet_ga0_mono0.1_vs_resnet_ga0_mono0"), ("B", "resnet_ga0.0075_mono0.1_vs_resnet_ga0.0075_mono0"))
          for q, k, fmt in (("Diff", "mean_difference_pct", ".2f"), ("T", "paired_t_p", ".2f"))],
        ("sbCeightPlanned", lambda: c18["n_seeds_planned"], ".0f"),
        ("sbXsClearance", lambda: xs["height_h"] - 2 * xs["length_l"] * np.sin(np.radians(xs["theta_deg"])) - xs["thickness_t"], "+.2f"),
        *_v3_chassis_spec(t),
        ("sbExtCrossN", lambda: t["F3_C16_surrogate_ablation"]["external_domain_sizes"]["external_crossing_cells"], ".0f"),
    ]
    return spec


def macro_values(t: dict) -> dict[str, str]:
    """Macro name -> formatted number (FUV v3.0 + Artigo I/EAAI renamed to ``sb`` + book-only numbers)."""
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd
    from src.core.geometry import calculate_relative_density, maxwell_cell_count
    from src.core.settings import get_settings

    out = dict(arti_macro_values(t))
    for k in [k for k in out if k.startswith("artI")]:
        out["sb" + k[4:]] = out.pop(k)
    for k, v in eaai_macro_values(t).items():
        if k.startswith("eaai"):
            name = "sb" + k[4:]
            if name in out and out[name] != v:
                raise ValueError(f"macro {name} differs between Artigo I and EAAI")
            out[name] = v
    x0, xs, sf, mat = t["reference_cell_x0"], t["x_star"], t["stress_and_fatigue_x_star"], t["material"]
    bands = steinberg_bands(sf["sigma_rms_mpa"], sf["nu0_hz"], mat["basquin_m"], mat["basquin_c"])
    tets, nodes, dofs = mesh_counts(16, 32)
    seg = _psd_segments()
    thm = _thermal()
    sur = _surrogate_defaults()
    doe = pd.read_csv(DOE)
    bound = t["F1_C15_margins"]["combinations"][NOMINAL]["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"]
    t_eff = xs["thickness_t"] - 2 * AS_BUILT["ra_downskin_mm"]
    sig_ab = bound * (xs["thickness_t"] / t_eff) ** 2
    hv = mat["vickers_hv_literature"]
    spec: list[tuple[str, Callable[[], float], str]] = [
        # chassis mesh (nominal 16 x 32, P2)
        ("sbMeshTets", lambda: tets, ".0f"), ("sbMeshNodes", lambda: nodes, ".0f"), ("sbMeshDofs", lambda: dofs, ".0f"),
        # qualification PSD (configs/gevs_specs.yaml) and quasi-static case
        *[(f"sbPsdF{n}", (lambda f=f: f), ".0f") for n, f in zip("ABCD", [s[0] for s in seg] + [seg[-1][1]], strict=True)],
        ("sbPsdLow", lambda: seg[0][2], ".3f"), ("sbPsdPlateau", lambda: seg[1][2], ".2f"), ("sbPsdHigh", lambda: seg[2][3], ".3f"),
        ("sbPsdSlopeUp", lambda: seg[0][4], ".1f"), ("sbPsdSlopeDown", lambda: seg[2][4], ".1f"),
        *[(f"sbPsdMs{n}", (lambda i=i: seg[i][5]), ".2f") for i, n in enumerate("ABC")],
        ("sbPsdMsTotal", lambda: sum(s[5] for s in seg), ".2f"),
        ("sbQsMass", lambda: t["F1_C21_memorial"]["quasi_static_fea_15g"]["guided_rails|z"]["payload_mass_kg"] + xs["m_structural_kg"], ".2f"),
        ("sbQsForce", lambda: 2.0 * G0 * 15.0 * math.sqrt(3.0), ".1f"),
        # Steinberg worked example at x*
        *[(f"sbStb{q}{n}", (lambda b=b, k=k: b[k]), fmt) for n, b in zip(("One", "Two", "Three"), bands, strict=True)
          for q, k, fmt in (("Sigma", "stress", ".3f"), ("Cycles", "cycles", ".0f"), ("Life", "life", ".3e"), ("D", "damage", ".2e"))],
        ("sbStbDsum", lambda: sum(b["damage"] for b in bands), ".2e"),
        # thermal clearance stack-up (Chapter 1)
        *[(f"sbTh{k.title().replace('_', '')}", (lambda k=k: thm[k]), ".4f" if k != "ms" else ".2f") for k in thm],
        ("sbThWcan", lambda: THERMAL["w_can_mm"], ".2f"), ("sbThWsat", lambda: THERMAL["w_sat_mm"], ".2f"),
        ("sbThCteCan", lambda: THERMAL["cte_can"] * 1e6, ".1f"), ("sbThCteSat", lambda: THERMAL["cte_sat"] * 1e6, ".1f"),
        ("sbThDtHot", lambda: THERMAL["dt_hot_k"], ".0f"), ("sbThDtSat", lambda: THERMAL["dt_sat_cold_case_k"], ".0f"),
        ("sbThDtCan", lambda: THERMAL["dt_can_cold_case_k"], ".0f"),
        # Chapter 2: invalid analytic density of the crossing cells (V02) and Maxwell counting
        ("sbXzRhoAnalytic", lambda: calculate_relative_density(x0["theta_deg"], x0["t_mm"], x0["l_mm"], x0["h_mm"]), ".3f"),
        ("sbXsRhoAnalytic", lambda: calculate_relative_density(xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"]), ".3f"),
        ("sbNcRhoAnalytic", lambda: calculate_relative_density(x0["theta_deg"], x0["t_mm"], x0["l_mm"], 25.0), ".3f"),
        *[(f"sbMax{c}{q}", (lambda g=g, f=f: f(*maxwell_cell_count(*g))), ".0f")
          for c, g in (("Nc", (x0["theta_deg"], x0["l_mm"], 25.0)), ("Xs", (xs["theta_deg"], xs["length_l"], xs["height_h"])))
          for q, f in (("B", lambda b, j: b), ("J", lambda b, j: j), ("M", lambda b, j: b - 2 * j), ("Z", lambda b, j: 2 * b / j))],
        ("sbXsCrossOne", lambda: xs["height_h"] / (2 * xs["length_l"] * math.sin(math.radians(xs["theta_deg"]))), ".3f"),
        ("sbXsCrossTwo", lambda: 1 - xs["height_h"] / (2 * xs["length_l"] * math.sin(math.radians(xs["theta_deg"]))), ".3f"),
        # Chapter 3: as-built thickness check and Murakami threshold (HV from the material file)
        ("sbXsThickMargin", lambda: 100 * (xs["thickness_t"] / 0.5 - 1), ".1f"), ("sbRaDown", lambda: 1e3 * AS_BUILT["ra_downskin_mm"], ".0f"),
        ("sbTeff", lambda: t_eff, ".3f"), ("sbTeffLoss", lambda: 100 * (1 - t_eff / xs["thickness_t"]), ".1f"),
        ("sbAsBuiltFactor", lambda: (xs["thickness_t"] / t_eff) ** 2, ".3f"), ("sbSigmaAsBuilt", lambda: sig_ab, ".2f"),
        ("sbMsAsBuilt", lambda: mat["yield_mpa"] / (2.0 * sig_ab) - 1, ".2f"),
        ("sbDkTh", lambda: 3.3e-3 * (hv + 120) * AS_BUILT["sqrt_area_um"] ** (1 / 3), ".2f"),
        ("sbDkApplied", lambda: AS_BUILT["murakami_y"] * sig_ab * math.sqrt(math.pi * AS_BUILT["sqrt_area_um"] * 1e-6), ".3f"),
        ("sbVed", lambda: LPBF["power_w"] / (LPBF["speed_mm_s"] * LPBF["hatch_mm"] * LPBF["layer_mm"]), ".1f"),
        ("sbLpbfPower", lambda: LPBF["power_w"], ".0f"), ("sbLpbfSpeed", lambda: LPBF["speed_mm_s"], ".0f"),
        ("sbLpbfHatch", lambda: 1e3 * LPBF["hatch_mm"], ".0f"), ("sbLpbfLayer", lambda: 1e3 * LPBF["layer_mm"], ".0f"),
        # Chapter 3: plate removal (linear residual-stress release), powder evacuation and hard anodizing of the rails
        ("sbPostSigmaRes", lambda: POST["sigma_res_mpa"], ".0f"),
        *[(f"sbWarp{n}", (lambda tt=tt, ln=ln: 2 * POST["sigma_res_mpa"] / (mat["young_modulus_gpa"] * 1e3 * tt) * ln**2 / 8), ".3f")
          for n, tt, ln in (("Rail", 8.5, 113.5), ("Panel", 1.6, 83.0))],
        ("sbPowderRatio", lambda: (2 * xs["length_l"] * math.cos(math.radians(xs["theta_deg"])) - 2 * xs["thickness_t"]) / POST["powder_d90_mm"], ".0f"),
        ("sbPowderDninety", lambda: 1e3 * POST["powder_d90_mm"], ".0f"),
        ("sbAnodUm", lambda: 1e3 * POST["anodize_mm"], ".0f"),
        ("sbAnodClearPct", lambda: 100 * POST["anodize_mm"] * POST["anodize_growth_out"] / 0.20, ".1f"),
        ("sbAnodStiffPct", lambda: 100 * 4 * 8.5 * POST["anodize_mm"] * POST["e_oxide_gpa"] / (8.5**2 * mat["young_modulus_gpa"]), ".1f"),
        ("sbSqrtArea", lambda: AS_BUILT["sqrt_area_um"], ".0f"), ("sbMurakamiY", lambda: AS_BUILT["murakami_y"], ".2f"),
        # Chapter 5: DoE ranges and the surrogate recipe of the code (signature defaults)
        *[(f"sbDoe{n}{e}", (lambda c=c, f=f: getattr(doe[c], f)()), fmt) for n, c, fmt in (
            ("Fone", "first_natural_freq_hz", ".0f"), ("Sigma", "peak_3sigma_stress_mpa", ".2f"), ("T", "transmissibility_ratio", ".3f"),
            ("Mass", "m_structural_kg", ".3f")) for e, f in (("Min", "min"), ("Max", "max"))],
        ("sbLambdaPhys", lambda: sur["lambda_phys"], ".2f"), ("sbGaWeight", lambda: sur["ga_weight"], ".2f"),
        ("sbLambdaGaEff", lambda: sur["lambda_phys"] * sur["ga_weight"], ".4f"), ("sbLambdaMono", lambda: sur["lambda_mono"], ".2f"),
        ("sbSplitTrain", lambda: 100 * sur["train"], ".0f"), ("sbSplitVal", lambda: 100 * sur["val"], ".0f"),
        ("sbSplitTest", lambda: 100 * (1 - sur["train"] - sur["val"]), ".0f"),
        ("sbNetWidth", lambda: sur["width"], ".0f"), ("sbNetBlocks", lambda: sur["blocks"], ".0f"), ("sbNetDropout", lambda: sur["dropout"], ".2f"),
        ("sbZeta", lambda: 100 * get_settings().gevs.general.damping_ratio, ".0f"),
        ("sbAccGrms", lambda: math.sqrt(sum(sg[5] for sg in seg) / 2.0), ".2f"),
        ("sbAccLow", lambda: seg[0][2] / 2.0, ".3f"), ("sbAccPlateau", lambda: seg[1][2] / 2.0, ".2f"),
        ("sbMilesW", lambda: float(evaluate_nasa_gevs_psd(xs["first_natural_freq_hz"])), ".3f"),
        ("sbMilesGrms", lambda: _miles(t), ".1f"), ("sbMilesRatio", lambda: _miles(t) / xs["payload_grms"], ".1f"),
        ("sbFrameH", lambda: _frame_h(), ".1f"),
        ("sbHeliMsFrame", lambda: (lambda hc: (1.0 + hc["ms_pullout_ultimate_1.4"]) * _frame_h() / hc["engagement_mm"] - 1.0)(
            t["F1_C21_memorial"]["helicoil_m3"]), ".1f"),
        ("sbEpochs", lambda: t["F3_C16_replicates"]["training_recipe"]["epochs"], ".0f"),
        ("sbBatch", lambda: t["F3_C16_replicates"]["training_recipe"]["batch_size"], ".0f"),
        ("sbLr", lambda: 1e3 * t["F3_C16_replicates"]["training_recipe"]["lr"], ".0f"),
        ("sbMatElong", lambda: get_settings().alsi10mg.strength_limits.elongation_percent, ".1f"),
        ("sbHvLow", lambda: _material_yaml()["strength_limits"]["vickers_hardness_bounds_hv"][0], ".0f"),
        ("sbHvHigh", lambda: _material_yaml()["strength_limits"]["vickers_hardness_bounds_hv"][1], ".0f"),
        ("sbFatLimit", lambda: get_settings().alsi10mg.fatigue_properties.fatigue_strength_limit_mpa, ".0f"),
        *_v3_spec(t),
    ]
    for name, fn, fmt in spec:
        if name in out:
            raise ValueError(f"duplicate macro {name}")
        out[name] = format(float(fn()), fmt)
    return out


def render(macros: dict[str, str], commit: str) -> str:
    """LaTeX source of the macro file."""
    head = ["% Generated by scripts/export_springer_brief_artifacts.py from truth.json (FUV v3.0). Do not edit by hand.",
            f"% git commit of truth.json: {commit}"]
    return "\n".join(head + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]) + "\n"


def _n(m: dict, k: str) -> str:
    if k not in m:
        raise KeyError(k)
    return f"\\num{{\\{k}}}"


def _wrap(caption: str, label: str, body: list[str]) -> str:
    return "\n".join(["% Generated by scripts/export_springer_brief_artifacts.py. Do not edit by hand.", "\\begin{table}[htbp]",
                      "\\centering", "\\small", f"\\caption{{{caption}}}", f"\\label{{{label}}}", *body, "\\end{table}", ""])


def _tab(cols: str, head: str, rows: list[str]) -> list[str]:
    return ["\\begin{adjustbox}{max width=\\textwidth}", f"\\begin{{tabular}}{{{cols}}}", "\\toprule", head + " \\\\", "\\midrule",
            *rows, "\\bottomrule", "\\end{tabular}", "\\end{adjustbox}"]


SUPPORTS = (("guided_rails", "Guided rails"), ("elastic_guides", "Elastic guides$^\\dagger$, $10^3$~N/mm"), ("clamped_feet", "Clamped feet"))
ELASTIC_NOTE = (" $^\\dagger$ The $3\\sigma$ excursion of the rail tops with elastic guides exceeds the nominal clearance of the deployer, "
                "so the guides would be contacted and the linear bilateral model no longer holds: the values of this support are "
                "not applicable as margins.")
MASSES = (("payload_1p0kg", "1.0~kg payload"), ("total_2p00kg", "2.00~kg total"))
BASELINES = (("x_star", "$\\mathbf{x}^*$ (re-entrant panel)"), ("solid_panel_1p6mm", "Solid panel, 1.6~mm"),
             ("solid_panel_equal_mass", "Solid panel, equal mass"), ("open_skeleton_no_panels", "Open skeleton, no panels"),
             ("machined_6061_frame", "Al 6061-T6, equal-mass panels"), ("purpose_designed_x_brace", "Purpose-designed X-brace"))
ABLATION = (("resnet_ga0.0075_mono0.1", "PG-ResNet*", "0.0075", "0.1"), ("resnet_ga0_mono0", "PG-ResNet", "0", "0"),
            ("resnet_ga0_mono0.1", "PG-ResNet", "0", "0.1"), ("resnet_ga0.0075_mono0", "PG-ResNet", "0.0075", "0"),
            ("resnet_ga0.15_mono0", "PG-ResNet", "0.15", "0"), ("resnet_ga0.15_mono0.1", "PG-ResNet", "0.15", "0.1"),
            ("resnet_ga0_mono0_regime", "PG-ResNet + regime", "0", "0"),
            ("resnet_ga0.0075_mono0.1_regime", "PG-ResNet + regime", "0.0075", "0.1"), ("mlp_ga0_mono0", "MLP", "0", "0"),
            ("gp", "GP (Mat\\'ern, ARD)", "--", "--"), ("rf", "Random forest", "--", "--"), ("prs", "Polynomial RS", "--", "--"))


# State of the art 2022-2026 (Chapter 1): what each study reports, from docs/referencias/REVISAO_LITERATURA_2025_2026.md and the
# Crossref-verified references; "n.r." = not reported in the sources consulted.
SOTA = (
    ("kostopoulos2026", "Review of 36 topology-optimized space parts", "Maturity scale L0--L6; about 2/3 at L0--L1, little vibration evidence", "--", "--", "Topology optimization (review)"),
    ("areda2025", "Modular 1U platform, rail slots (DFMA)", "FEA and environmental tests to launch loads", "Rail slots", "n.r.", "None (DFMA)"),
    ("wang2024cjme", "Nanosatellite, non-uniform lattice infill", "Frequency response, calibrated by vibration test", "n.r.", "n.r.", "Two-stage topology optimization"),
    ("wang2025voxel", "CubeSat structure, voxel topology", "Natural frequency (modal)", "n.r.", "n.r.", "Voxel topology optimization"),
    ("morris2024", "6U chassis, lattice density field", "Modal, quasi-static and random vibration", "n.r.", "n.r.", "Field-driven design"),
    ("ruddenklau2025", "CubeSat optical bench with dampers", "ECSS test campaign: modal, sine, random", "Test fixture", "n.r.", "Modal redesign"),
    ("soul2026", "AlSi10Mg L-PBF diamond lattices", "Monotonic and fatigue tests", "Coupons", "n.r.", "None"),
    ("engel2025", "Modified re-entrant honeycomb, multimaterial", "n.r.", "n.r.", "n.r.", "n.r."),
)


def _frame_h() -> float:
    """Height (mm) of the top and bottom frames of the chassis model."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    return ChassisModelConfig().frame_height_mm


def _ms(v: float) -> str:
    """Margin of safety for a table cell: trivial margins on the rails are written as > 100."""
    return "$> 100$" if v > 100 else f"\\num{{{v:+.2f}}}"


def v3_tables(t: dict) -> dict[str, str]:
    """FUV v3.0 tables: supports x masses, wall margins, fatigue, memorial, baselines, resolved panel, merged ablation, benchmark."""
    out: dict[str, str] = {}
    c11, c15, c21 = t["F1_C11_local_stress"], t["F1_C15_margins"], t["F1_C21_memorial"]
    rows = []
    for s, slab in SUPPORTS:
        for mk, mlab in MASSES:
            for a in "xz":
                c = c11["cases"][f"{s}|{mk}|{a}"]
                rve = c["rve_localization"]["192"]
                rows.append(f"{slab if (mk, a) == ('payload_1p0kg', 'x') else ''} & {mlab if a == 'x' else ''} & ${a}$ & "
                            f"\\num{{{c['f1_hz']:.1f}}} & \\num{{{c['payload_grms']:.2f}}} & \\num{{{c['max_top_disp_3sigma_mm']:.3g}}} & "
                            f"\\num{{{max(c['sigma_3sigma_by_region_mpa'].values()):.2f}}} ({c['macro_critical_region']}) & "
                            f"\\num{{{c['bound_kt_over_rho_sigma_3sigma_mpa']:.1f}}} & \\num{{{rve['local_sigma_3sigma_mpa']:.1f}}} \\\\")
        rows.append("\\midrule" if s != "clamped_feet" else "")
    out["tab_supports.tex"] = _wrap(
        "Response of $\\mathbf{x}^*$ to the qualification PSD (120~s per axis, $\\zeta = 2\\%$) for three lateral supports "
        "and two mass cases: first frequency, payload $G_\\mathrm{rms}$, $3\\sigma$ lateral excursion of the rail tops, peak "
        "$3\\sigma$ macro von Mises stress (governing region), cell-wall bound $K_t\\Sigma/\\rho_\\mathrm{voxel}$ ($K_t = 5$) and "
        "the RVE-localized wall stress (192-element RVE). $^\\dagger$ The excursion exceeds the nominal clearance of the deployer, so the "
        "guides would be contacted and the linear bilateral model does not hold for this support.", "tab:supports",
        _tab("lllrrrrrr", "Support & Mass & Axis & $f_1$ (Hz) & $G_\\mathrm{rms}$ (g) & $\\delta_{3\\sigma}$ (mm) & "
                          "$\\sigma_{3\\sigma}$ macro (MPa) & Wall bound (MPa) & Wall RVE (MPa)", [r for r in rows if r]))

    fs = "gsfc_std_7000b_analysis_only_no_test"
    rows = []
    for s, slab in SUPPORTS:
        for mk, mlab in MASSES:
            c = c15["combinations"][f"{s}|{mk}"]
            sig, mg = c["sigma_3sigma_mpa"], c["margins"]
            rows.append(f"{slab if mk == 'payload_1p0kg' else ''} & {mlab} & " + " & ".join(
                f"\\num{{{sig[k]:.2f}}} & {_ms(mg[k][fs]['ms_yield'])}"
                for k in ("macro_rails_frames_panels", "wall_bound_kt5_over_rho", "wall_rve_localization_max")) + " \\\\")
    fy, fu = c15["fs_sets_yield_ultimate"][fs]
    out["tab_margins.tex"] = _wrap(
        f"Yield margins of safety $MS = \\sigma_y/(FS\\,\\sigma_{{3\\sigma}}) - 1$ of $\\mathbf{{x}}^*$ for the three supports and "
        f"two mass cases, with the analysis-only factor of GSFC-STD-7000B ($FS_y = {fy:.2f}$, $FS_u = {fu:.2f}$; no structural "
        "test): macro stress of rails, frames and panels, cell-wall bound and RVE-localized wall stress. "
        "Margins above 100 are written as $> 100$." + ELASTIC_NOTE, "tab:margins",
        _tab("llrrrrrr", "Support & Mass & $\\sigma_\\mathrm{macro}$ & $MS$ & $\\sigma_\\mathrm{wall,bound}$ & $MS$ & "
                         "$\\sigma_\\mathrm{wall,RVE}$ & $MS$", rows))

    fat = c21["fatigue_stress_ratio"]
    lim = fat["limits_mpa"]
    rows = []
    for s, slab in SUPPORTS:
        for mk, mlab in MASSES:
            c = fat["cases"][f"{s}|{mk}"]
            ms = c["ms"]
            rows.append(f"{slab if mk == 'payload_1p0kg' else ''} & {mlab} & \\num{{{c['sigma_3sigma_mpa']['wall_bound_kt5_over_rho']:.1f}}} & "
                        f"{_ms(ms['wall_bound_kt5_over_rho']['endurance_1e7_as_built_marin'])} & "
                        f"{_ms(ms['wall_rve_localization_max']['endurance_1e7_as_built_marin'])} & "
                        f"{_ms(ms['wall_bound_kt5_over_rho']['murakami_HV100_100um'])} \\\\")
    out["tab_fatigue.tex"] = _wrap(
        f"Fatigue check of the cell walls as a stress ratio: the $3\\sigma$ wall stress, taken as a fully reversed amplitude, "
        f"against the $10^7$-cycle endurance limit reduced by the as-built surface factor ($k_a = {fat['k_a']:.3f}$, "
        f"$\\sigma_e = {lim['endurance_1e7_as_built_marin']:.1f}$~MPa) and against the most conservative Murakami limit "
        f"(100~HV, $\\sqrt{{\\mathrm{{area}}}} = 100~\\mu$m, {lim['murakami_HV100_100um']:.0f}~MPa). Spectral damage is reported "
        "in the text as a secondary quantity." + ELASTIC_NOTE, "tab:fatigue",
        _tab("llrrrr", "Support & Mass & $\\sigma_\\mathrm{wall,bound}$ (MPa) & $MS_e$ (bound) & $MS_e$ (RVE) & $MS_\\mathrm{Murakami}$ (bound)", rows))

    wb = c21["wall_buckling"]
    fam = {"vertical_wall": "vertical wall", "inclined_upper": "inclined wall", "inclined_lower": "inclined wall"}
    rows = []
    for s, slab in SUPPORTS:
        for mk, mlab in MASSES:
            f = wb["factors"]["K1"]["random_3sigma"][f"{s}|{mk}"]
            k = min(f, key=f.get)
            rows.append(f"{slab if mk == 'payload_1p0kg' else ''} & {mlab} & {fam[k]} & \\num{{{f[k]:.1f}}} \\\\")
    qs = wb["factors"]["K1"]["quasi_static_15g"]
    rows.append("\\midrule")
    for s, slab in SUPPORTS:
        f = {f"{a}|{k}": v for a in "xyz" for k, v in qs[f"{s}|{a}"].items()}
        k = min(f, key=f.get)
        rows.append(f"{slab} & 15~g quasi-static, 2.00~kg ({k[0]}) & {fam[k[2:]]} & \\num{{{f[k]:.1f}}} \\\\")
    out["tab_wall_buckling.tex"] = _wrap(
        f"Euler buckling factors $\\sigma_{{cr}}/\\bar\\sigma_\\mathrm{{wall}}$ of the cell walls ($K = 1$; free lengths "
        f"{wb['free_length_mm']['vertical_wall']:.2f}~mm vertical and {wb['free_length_mm']['inclined_upper']:.2f}~mm inclined), "
        "with the mean axial compression of each wall family from the RVE localization of the governing $3\\sigma$ case and "
        "of the 15~g quasi-static case." + ELASTIC_NOTE, "tab:wall_buckling", _tab("lllr", "Support & Mass & Governing wall & Factor", rows))

    pre = c21["quasi_static_analytic"]
    mem = [("Self-support, vertical build", "Inclined wall to build plate (deg)", f"\\num{{{c21['overhang_deg']['upright']['panel_y']['inclined_axis_min_deg']:.1f}}}", "$\\geq 45$"),
           ("Rail under spring preload and 15~g inertia", "Stress, 40~N / 55.6~N (MPa)",
            f"\\num{{{pre['preload_40N_K1']['rail_stress_mpa']:.3f}}} / \\num{{{pre['preload_55.6N_K1']['rail_stress_mpa']:.3f}}}", ""),
           ("", "Rail yield factor (55.6~N)", f"\\num{{{pre['preload_55.6N_K1']['rail_yield_safety_factor']:.0f}}}", "$> 1$"),
           ("Quasi-static, 15~g, guided rails", "Peak macro stress (MPa)",
            f"\\num{{{max(max(c21['quasi_static_fea_15g'][f'guided_rails|{a}']['von_mises_max_by_region_mpa'].values()) for a in 'xyz'):.2f}}}",
            f"$\\sigma_y$ = {c15['yield_mpa']:.0f}"),
           ("Wall buckling, $3\\sigma$ random", "Guided / elastic / clamped (min.)",
            " / ".join("n/a" if s == "elastic_guides" else
                       f"\\num{{{min(min(wb['factors']['K1']['random_3sigma'][f'{s}|{mk}'].values()) for mk, _ in MASSES):.1f}}}"
                       for s, _ in SUPPORTS), "$> 1$"),
           ("Wall fatigue, as-built $\\sigma_e$", "Guided / elastic / clamped (min.\\ $MS_e$)",
            " / ".join("n/a" if s == "elastic_guides" else
                       _ms(min(fat["cases"][f"{s}|{mk}"]["ms"]["wall_bound_kt5_over_rho"]["endurance_1e7_as_built_marin"] for mk, _ in MASSES))
                       for s, _ in SUPPORTS), "$> 0$"),
           ("Helicoil M3 boss", "Pull-out capacity / load per boss (N)",
            f"\\num{{{c21['helicoil_m3']['pullout_capacity_n']:.0f}}} / \\num{{{c21['helicoil_m3']['applied_per_boss_n']:.0f}}}", ""),
           ("", "Margin (ultimate, $FS = 1.4$)", f"\\num{{{c21['helicoil_m3']['ms_pullout_ultimate_1.4']:.1f}}}", "$> 0$")]
    out["tab_memorial.tex"] = _wrap(
        "Manufacturing and integrity checks of $\\mathbf{x}^*$ beyond the random-vibration stresses (vertical build; quasi-static "
        "case with a 2.00~kg CubeSat).", "tab:memorial", _tab("llrl", "Check & Quantity & Value & Limit", [" & ".join(r) + " \\\\" for r in mem]))

    b = t["F1_baselines"]
    rows = []
    for d, lab in BASELINES:
        s = b["summary"][d]
        p = b["plate"][d]
        rows.append(f"{lab} & \\num{{{s['guided_rails']['m_structural_kg']:.4f}}} & " +
                    " & ".join(f"\\num{{{s[k]['f1_hz']:.1f}}}" for k, _ in SUPPORTS) +
                    f" & \\num{{{s['clamped_feet']['sigma_3sigma_max_xz_mpa']:.1f}}} & \\num{{{p['bending_stiffness_ratio_vs_solid_1p6']:.3g}}} \\\\")
    out["tab_baselines.tex"] = _wrap(
        "$\\mathbf{x}^*$ against five baselines in the same $16\\times32$ chassis model (rails and frames unchanged; only the side "
        "panels and, for 6061-T6, the material change): structural mass, first frequency under the three supports, peak $3\\sigma$ "
        "macro stress with clamped feet ($x$ or $z$) and plate bending stiffness of the panel relative to the 1.6~mm solid panel.",
        "tab:baselines", _tab("lrrrrrr", "Design & $m$ (kg) & $f_1$ guided & $f_1$ elastic & $f_1$ clamped & "
                                         "$\\sigma_{3\\sigma}$ clamped (MPa) & $D/D_\\mathrm{solid}$", rows))

    rp = t["F1_resolved_panel"]
    q = (("f1", "$f_1$ (plate mode)"), ("stiffness_shear_x", "In-plane shear stiffness"), ("stiffness_compression_z", "Compression stiffness, $z$"),
         ("wall_stress_shear_x_interior_p99_mpa", "Wall stress, shear, p99 interior"),
         ("wall_stress_compression_z_interior_p99_mpa", "Wall stress, compression, p99 interior"), ("mass", "Mass"))
    ns = sorted(rp["runs"], key=int)
    rows = [f"{lab} & " + " & ".join(f"\\num{{{100 * rp['runs'][n]['relative_difference_homogenized_vs_resolved'][k]:+.1f}}}" for n in ns) + " \\\\"
            for k, lab in q]
    rows += ["\\midrule", "Resolved $f_1$ (Hz) & " + " & ".join(f"\\num{{{rp['runs'][n]['resolved']['f1_hz']:.1f}}}" for n in ns) + " \\\\",
             "Resolved DOFs & " + " & ".join(f"\\num{{{rp['runs'][n]['resolved']['dofs']}}}" for n in ns) + " \\\\"]
    out["tab_resolved_vs_homogenized.tex"] = _wrap(
        f"Side panel of $\\mathbf{{x}}^*$ ({rp['panel_mm'][0]:.1f} $\\times$ {rp['panel_mm'][2]:.1f} $\\times$ {rp['panel_mm'][1]:.1f}~mm, "
        "edges clamped to rails and frames) resolved cell by cell with $N$ voxels across the cell, against the homogeneous plate "
        "with $\\mathbb{C}^H$: relative difference homogenized $-$ resolved (\\%).", "tab:resolved_panel",
        _tab("l" + "r" * len(ns), "Quantity & " + " & ".join(f"$N = {n}$" for n in ns), rows))

    var = t["F3_C16_surrogate_ablation"]["variants"]
    f1k = "first_natural_freq_hz"
    rows = []
    for k, lab, ga, mono in ABLATION:
        v = var[k]
        bd, cal = v["f1_bias_domains"], v["calibration"]
        rows.append(f"{lab} & {ga} & {mono} & \\num{{{v['test_per_seed']['r2_f1']['mean']:.3f}}} & \\num{{{v['external_ensemble']['r2_f1']:.3f}}} & "
                    f"\\num{{{100 * bd['x_star_fuv_v30']:+.1f}}} & \\num{{{100 * bd['external_crossing_cells']['mean']:+.1f}}} & "
                    f"\\num{{{100 * bd['external_all']['mean']:+.1f}}} & \\num{{{cal['raw_coverage_2sigma'][f1k]:.2f}}} & "
                    f"\\num{{{cal['validation_conformal_external_coverage'][f1k]['mean']:.2f}}} \\\\")
    dom = t["F3_C16_surrogate_ablation"]["external_domain_sizes"]
    out["tab_surrogate_ablation.tex"] = _wrap(
        "Surrogate ablation on the converged finite element base, identical 70/15/15 splits over ten seeds: test $R^2$ of $f_1$ "
        "(mean over seeds), external $R^2$ of the ten-member ensemble, bias of $f_1$ at $\\mathbf{x}^*$, mean bias on the "
        f"crossing cells ($N = {dom['external_crossing_cells']}$) and on the whole external set ($N = {dom['external_all']}$), and "
        "external coverage of the 95\\% band of $f_1$, raw $\\pm2\\sigma$ and with the split-conformal multiplier of the validation "
        "split (mean over seeds). $\\lambda_\\mathrm{GA}$: effective Gibson--Ashby weight; * production recipe.",
        "tab:surrogate_ablation", _tab("lllrrrrrrr", "Model & $\\lambda_\\mathrm{GA}$ & $\\lambda_\\mathrm{mono}$ & Test $R^2$ & Ext.\\ $R^2$ & "
                                       "\\multicolumn{3}{c}{Bias of $f_1$ (\\%): $\\mathbf{x}^*$, cross., global} & $\\pm2\\sigma$ & Conf.", rows))

    c17, c18 = t["F3_C17_benchmark"], t["F3_C18_fea_bo"]
    summ = {r["algorithm"]: r for r in c17["summary"]}
    rows = [f"{a} (surrogate) & {summ[a]['n_evaluations']} & \\num{{{summ[a]['hv_norm_at_100_mean']:.3f}}} $\\pm$ \\num{{{summ[a]['hv_norm_at_100_std']:.3f}}} & "
            f"\\num{{{summ[a]['hv_norm_final_mean']:.3f}}} $\\pm$ \\num{{{summ[a]['hv_norm_final_std']:.3f}}} \\\\" for a in summ]
    rows += ["\\midrule", f"\\multicolumn{{4}}{{l}}{{\\textit{{Routes on the finite element model, {c18['n_seeds']} seed(s)}}}} \\\\"]
    for k, lab in (("qlognehvi_on_fea", "qLogNEHVI on the FEA"), ("surrogate_nsga2_same_cost", "Surrogate NSGA-II, same FEA budget")):
        hv = c18["hv_norm"][k]
        rows.append(f"{lab} & {c18['routes_per_seed'][k][0]['n_fea']} & -- & \\num{{{hv['mean']:.3f}}} $\\pm$ \\num{{{hv['std']:.3f}}} \\\\")
    doe = c18["full_doe_230_plus_x_star"]
    rows.append(f"Full DoE + $\\mathbf{{x}}^*$ & {doe['n_fea']} & -- & \\num{{{doe['hv_norm']:.3f}}} \\\\")
    sota = [f"\\cite{{{k}}} & " + " & ".join(r) + " \\\\" for k, *r in SOTA]
    sota += ["\\midrule", "This monograph & Re-entrant AlSi10Mg panels, 1U chassis & Modal, GEVS random PSD, spectral fatigue, "
             "wall stresses & Rigid and elastic guides, clamped feet & scikit-fem P2 + Code\\_Aster 17.4 & PG-ResNet ensemble, NSGA-II, "
             "FEA-in-the-loop BO \\\\"]
    out["tab_sota_2022_2026.tex"] = _wrap(
        "Recent studies (2024--2026) on CubeSat structures, frequency-driven lattice design and AM lattices, against this "
        "monograph on five axes. ``n.r.'': not reported in the sources consulted.", "tab:sota",
        ["\\begin{adjustbox}{max width=\\textwidth}", "\\begin{tabular}{" + "".join(f">{{\\raggedright\\arraybackslash}}p{{{w}}}" for w in ("1.4cm", "2.5cm", "2.9cm", "1.8cm", "1.8cm", "2.3cm")) + "}", "\\toprule",
         "Study & Topology / material & Dynamic fidelity & Support & Open, verified solver & Surrogate / optimization \\\\",
         "\\midrule", *sota, "\\bottomrule", "\\end{tabular}", "\\end{adjustbox}"])
    out["tab_benchmark.tex"] = _wrap(
        f"Normalized hypervolume (mean $\\pm$ standard deviation) of four optimizers on the ten-member surrogate over "
        f"{summ['NSGA-II']['n_runs']} seeds, after 100 evaluations and at the end of each budget, and of the two routes evaluated "
        f"on the finite element model at the same budget ({c18['n_seeds']} seeds).",
        "tab:benchmark", _tab("lrrr", "Algorithm or route & Evaluations & HV at 100 & Final HV", rows))
    return out


def tables(t: dict) -> dict[str, str]:
    """File name -> LaTeX table source (numbers as macros of springer_brief_numbers.tex)."""
    m = macro_values(t)
    out: dict[str, str] = {}
    seg = _psd_segments()

    out["tab_gevs_psd.tex"] = _wrap(
        "Qualification random-vibration PSD of GSFC-STD-7000B for hardware below 22.7~kg, applied for 120~s per axis, "
        "and the mean square of each segment from the closed-form integral of Eq.~\\eqref{eq:psd_segment_ms}.",
        "tab:gevs_profile", _tab("lccr", "Band (Hz) & PSD ($\\mathrm{g^2/Hz}$) & Slope (dB/oct) & Mean square ($\\mathrm{g^2}$)", [
            f"$20$--$50$ & {_n(m, 'sbPsdLow')} $\\to$ {_n(m, 'sbPsdPlateau')} & $+${_n(m, 'sbPsdSlopeUp')} & {_n(m, 'sbPsdMsA')} \\\\",
            f"$50$--$800$ & {_n(m, 'sbPsdPlateau')} & $0$ & {_n(m, 'sbPsdMsB')} \\\\",
            f"$800$--$2000$ & {_n(m, 'sbPsdPlateau')} $\\to$ {_n(m, 'sbPsdHigh')} & {_n(m, 'sbPsdSlopeDown')} & {_n(m, 'sbPsdMsC')} \\\\",
            "\\midrule", f"$20$--$2000$ & & & {_n(m, 'sbPsdMsTotal')} ($G_\\mathrm{{rms}}$ = {_n(m, 'sbBaseGrms')}~g) \\\\"]))
    assert len(seg) == 3

    fs = t["F1_C15_margins"]["fs_sets_yield_ultimate"]
    rows = [f"{lab} & {fs[k][0]:.2f} & {fs[k][1]:.2f} & {use} \\\\" for k, lab, use in (
        ("nasa_std_5001b_protoflight", "NASA-STD-5001B, protoflight", "verified by test"),
        ("nasa_std_5001b_prototype", "NASA-STD-5001B, prototype", "verified by test"),
        ("gsfc_std_7000b_random_test_verified", "GSFC-STD-7000B, random ($3\\sigma$)", "test-verified model"),
        ("gsfc_std_7000b_analysis_only_no_test", "GSFC-STD-7000B, analysis only", "no structural test"))]
    out["tab_safety_factors.tex"] = _wrap(
        "Factor-of-safety sets used for the margins of this book. Cumulative fatigue damage is checked against "
        "$D \\le 0.25$, a design practice (life factor of four), not a requirement of NASA-HDBK-7005.",
        "tab:safety_factors", _tab("lccl", "Source and verification route & $FS_y$ & $FS_u$ & Applicability", rows))

    rows = []
    for cn, cell in (("Xz", "Reference cell $\\mathbf{x}_0$ (crossing)"), ("Xs", "Selected design $\\mathbf{x}^*$ (crossing)"),
                     ("Nc", "Open cell, $h = 25$~mm (non-crossing)")):
        rows.append(f"\\multicolumn{{7}}{{l}}{{\\textit{{{cell}}}}} \\\\")
        for qn, q in (("Rho", "$\\rho_\\mathrm{voxel}$"), ("Ex", "$E_x^H$ (GPa)"), ("Ez", "$E_z^H$ (GPa)"), ("Gxz", "$G_{xz}^H$ (GPa)"),
                      ("Nuzx", "$\\nu_{zx}^H$")):
            r, e = f"fuvRve{cn}{qn}", f"fuvEps{cn}{qn}"
            rich = _n(m, r + "X") if r + "X" in m else "--"
            rows.append(f"\\quad {q} & {_n(m, r + 'A')} & {_n(m, r + 'B')} & {_n(m, r + 'C')} & {rich} & {_n(m, e + 'B')} & {_n(m, e + 'C')} \\\\")
    out["tab_homogenization.tex"] = _wrap(
        "Periodic homogenization of the three cells with stratified voxel sampling. Columns 2--4: RVE with 48, 96 and 192 "
        "elements across the cell width (void ratio $\\varepsilon = 10^{-3}$); column 5: Richardson limit (``--'': the "
        "sequence is not monotone); columns 6--7: void ratio lowered to $10^{-4}$ and $10^{-5}$ on the 96-element RVE.",
        "tab:homogenization", _tab("lrrrrrr", "Quantity & 48 & 96 & 192 & Richardson & $\\varepsilon = 10^{-4}$ & $\\varepsilon = 10^{-5}$", rows))

    rows = [f"{lab} & {_n(m, 'sbRe' + a)} & {_n(m, 'sbGyr' + b)} \\\\" for lab, a, b in (
        ("Relative density $\\rho_\\mathrm{voxel}$", "Rho", "Rho"), ("$E_z^H$ (GPa)", "Ez", "E"), ("$E_x^H$ (GPa)", "Ex", "E"),
        ("$E_y^H$ (GPa), through the thickness", "Ey", "E"),
        ("$G_{xz}^H$ (GPa)", "Gxz", "G"), ("$\\nu_{zx}^H$", "Nuzx", "Nu"), ("Specific $E_z^H/\\rho$ (GPa)", "SpecEz", "SpecE"),
        ("Smallest eigenvalue of $\\mathbb{C}^H$ (GPa)", "EigMin", "EigMin"))]
    out["tab_gyroid.tex"] = _wrap(
        f"Re-entrant panel cell ($\\theta$ and $l$ of $\\mathbf{{x}}_0$, $t = {_n(m, 'sbReThick')}$~mm) and sheet gyroid "
        "(cubic, isotropic to the reported digits) homogenized at the same voxel relative density.",
        "tab:gyroid", _tab("lrr", "Quantity & Re-entrant & Sheet gyroid", rows))

    orth = [("$E_L$, $E_T$, $E_N$ (MPa)", "fuvOrthEL", "fuvOrthET", "fuvOrthEN"),
            ("$\\nu_{LT}$, $\\nu_{LN}$, $\\nu_{TN}$", "fuvOrthNuLT", "fuvOrthNuLN", "fuvOrthNuTN"),
            ("$G_{LT}$, $G_{LN}$, $G_{TN}$ (MPa)", "fuvOrthGLT", "fuvOrthGLN", "fuvOrthGTN")]
    out["tab_elas_orth.tex"] = _wrap(
        "Orthotropic engineering constants of the panel of $\\mathbf{x}^*$ (converged tensor: 96-element RVE, jitter, $\\varepsilon = 10^{-5}$; $L$ = panel width, $T$ = "
        "through-thickness, $N$ = launch axis) passed to both finite element codes, with three checks of the tensor.",
        "tab:elas_orth", _tab("lrrr", "Constant & \\multicolumn{3}{c}{Value}", [
            *[f"{lab} & {_n(m, a)} & {_n(m, b)} & {_n(m, c)} \\\\" for lab, a, b, c in orth],
            f"Smallest eigenvalue of $\\mathbb{{C}}^H$ (GPa) & \\multicolumn{{3}}{{r}}{{{_n(m, 'fuvOrthEigMin')}}} \\\\",
            f"Lempriere determinant $\\Delta$ & \\multicolumn{{3}}{{r}}{{{_n(m, 'fuvOrthDelta')}}} \\\\",
            f"Part dropped by the orthotropic form (relative) & \\multicolumn{{3}}{{r}}{{{_n(m, 'fuvOrthResidual')}}} \\\\"]))

    rows = [f"{lab} & {val} & {src} \\\\" for lab, val, src in (
        ("Solid density $\\rho_s$ (kg/m$^3$)", _n(m, "fuvMatRho"), "assumed design value"), ("Young's modulus $E_s$ (GPa)", _n(m, "fuvMatE"), "assumed value"),
        ("Poisson's ratio $\\nu_s$", _n(m, "fuvMatNu"), "assumed value"), ("Yield strength $\\sigma_y$ (MPa)", _n(m, "fuvMatSy"), "EOS \\cite{eos2022}, as manufactured, vertical"),
        ("Ultimate strength $\\sigma_u$ (MPa)", _n(m, "fuvMatSu"), "EOS \\cite{eos2022}, as manufactured, vertical"),
        ("Elongation at break (\\%)", _n(m, "sbMatElong"), "EOS \\cite{eos2022}, as manufactured, vertical"),
        ("Vickers hardness (HV0.3)", f"{_n(m, 'fuvMatHv')} ({_n(m, 'sbHvLow')}--{_n(m, 'sbHvHigh')})", "assumed value, not measured"),
        ("Fatigue strength at $10^7$ cycles, $R = -1$ (MPa)", _n(m, "sbFatLimit"), "assumed design value"),
        ("Basquin exponent $m$", _n(m, "fuvMatBasquinM"), "assumed value"), ("Basquin coefficient $C$ (MPa$^m$)", _n(m, "fuvMatBasquinC"), "assumed value"))]
    out["tab_material.tex"] = _wrap(
        "AlSi10Mg (L-PBF) values used by every solver of this book. The yield and ultimate strengths are the EOS values for the as-manufactured vertical condition; "
        "the other entries are assumed. "
        "No coupon of the processed alloy was tested.",
        "tab:material", _tab("lrl", "Property & Value & Status", rows))

    v30 = json.loads((ROOT / "data" / "processed" / "x_star_fuv_v30.json").read_text(encoding="utf-8"))  # FUV v3.0 x* run
    sk, ca = v30["fea"]["frequencies_hz"][:12], v30["code_aster_frequencies_hz"]
    out["tab_modes.tex"] = _wrap(
        "First twelve natural frequencies (Hz) of $\\mathbf{x}^*$ on the nominal $16\\times32$ mesh: scikit-fem (P2) and "
        "Code\\_Aster 17.4 (TETRA10 from \\texttt{LINE\\_QUAD}) with the same mesh, supports and orthotropic constants.",
        "tab:modes", _tab("rrrr", "Mode & scikit-fem & Code\\_Aster & Relative difference", [
            f"{i + 1} & \\num{{{a:.3f}}} & \\num{{{b:.3f}}} & \\num{{{abs(a / b - 1):.1e}}} \\\\" for i, (a, b) in enumerate(zip(sk, ca, strict=True))]))

    rows = [f"{lab} & {_n(m, 'sbXzFone' + k)} & {_n(m, 'fuvMeshFone' + k)} & {_n(m, 'fuvMeshT' + k)} & {_n(m, 'fuvMeshSigma' + k)} \\\\"
            for lab, k in (("$8\\times16$", "A"), ("$12\\times24$", "B"), ("$16\\times32$ (nominal)", "C"), ("$24\\times48$", "D"))]
    rows += [f"$16\\times32$, {n} wall layers & -- & {_n(m, 'fuvMeshFone' + k)} & -- & -- \\\\" for n, k in (("2", "LayTwo"), ("3", "LayThree"))]
    rows += ["\\midrule", f"Richardson limit (3 finest) & -- & {_n(m, 'fuvMeshFoneX')} & {_n(m, 'fuvMeshTX')} & {_n(m, 'fuvMeshSigmaX')} \\\\",
             f"Observed order $p$ / GCI (\\%) & -- & {_n(m, 'fuvMeshFoneP')} / {_n(m, 'fuvMeshFoneGci')} & & \\\\"]
    out["tab_chassis_convergence.tex"] = _wrap(
        "Refinement of the chassis mesh (in-plane divisions $n_{xy}\\times n_z$, one P2 element through the 1.6~mm wall "
        "unless stated): $f_1$ of the reference cell $\\mathbf{x}_0$ and $f_1$, $T$ and $\\sigma_{3\\sigma}$ of $\\mathbf{x}^*$.",
        "tab:chassis_convergence", _tab("lrrrr", "Mesh & $f_1(\\mathbf{x}_0)$ (Hz) & $f_1(\\mathbf{x}^*)$ (Hz) & $T(\\mathbf{x}^*)$ & $\\sigma_{3\\sigma}(\\mathbf{x}^*)$ (MPa)", rows))

    rows = []
    for nxy, nz in ((8, 16), (12, 24), (16, 32), (24, 48)):
        te, no, do = mesh_counts(nxy, nz)
        rows.append(f"${nxy}\\times{nz}${' (nominal)' if nxy == 16 else ''} & \\num{{{te}}} & \\num{{{no}}} & \\num{{{do}}} \\\\")
    out["tab_mesh_stats.tex"] = _wrap(
        "Size of the four chassis meshes of the refinement study (quadratic tetrahedra, one element through the panel wall): "
        "elements, nodes of the quadratic mesh and degrees of freedom before supports.",
        "tab:mesh_stats", _tab("lrrr", "Mesh $n_{xy}\\times n_z$ & Tetrahedra & Nodes & DOFs", rows))

    tol = t["F3_tolerance_sensitivity"]
    kinds = {"nominal": "nominal", "one_at_a_time_theta_deg": "$\\theta$", "one_at_a_time_thickness_t": "$t$",
             "one_at_a_time_length_l": "$l$", "one_at_a_time_height_h": "$h$", "theta_t_corner": "$\\theta$, $t$ corner",
             "crossing_margin_extreme": "crossing extreme", "all_variable_corner": "all-variable corner"}
    rows = [f"{kinds[d['kind']]} & " + ", ".join(f"{v:+.2f}" for v in d.get("delta", [0, 0, 0, 0])) +
            f" & \\num{{{d['f1_hz']:.1f}}} & \\num{{{d['transmissibility']:.4f}}} & \\num{{{d['mass_kg']:.4f}}} & "
            f"\\num{{{d['ms_yield']:.1f}}} & \\num{{{d['crossing_margin']:+.4f}}} \\\\" for d in tol["designs"] if d["kind"] in kinds]
    out["tab_tolerance.tex"] = _wrap(
        "Finite element analyses of $\\mathbf{x}^*$ perturbed by print tolerances (production panel tensor, nominal mesh): "
        "perturbation $(\\Delta\\theta, \\Delta t, \\Delta l, \\Delta h)$ in deg and mm, first frequency, transmissibility, "
        "structural mass, rail yield margin with the protoflight factor and crossing margin $h/l - 2\\sin\\theta$.",
        "tab:tolerance", _tab("llrrrrr", "Case & Perturbation & $f_1$ (Hz) & $T$ & $m$ (kg) & $MS_y$ & $h/l - 2\\sin\\theta$", rows))

    rows = [f"{r['round'].replace(' (F7-T01)', '').replace('C^H', '$\\mathbb{C}^H$')} & \\num{{{r['surrogate_f1_hz']:.1f}}} & \\num{{{r['fea_f1_hz']:.1f}}} & \\num{{{100 * r['relative_error']:+.2f}}} \\\\"
            for r in t["surrogate_bias_rounds"]]
    out["tab_bias_rounds.tex"] = _wrap(
        "Fundamental frequency of the design selected in each optimization round: surrogate prediction against the finite "
        "element value on the same base.", "tab:bias_rounds", _tab("lrrr", "Round & Surrogate (Hz) & FEA (Hz) & Error (\\%)", rows))
    out.update(v3_tables(t))
    return out


def listings() -> dict[str, str]:
    """File name -> text of the appendix excerpts (executed Code_Aster run; key functions extracted from the source)."""
    from src.core.geometry import crossing_clearance_mm, maxwell_cell_count
    from src.neural.surrogate_model import PhysicsGuidedLoss, ResidualBlock

    out = {f: (ASTER_RUN / f).read_text(encoding="utf-8") for f in ("chassis.comm", "freq.txt")}
    out["physics_guided_loss.py"] = inspect.getsource(PhysicsGuidedLoss.forward)
    out["surrogate_network.py"] = inspect.getsource(ResidualBlock)
    out["cell_geometry.py"] = "\n\n".join(inspect.getsource(f) for f in (crossing_clearance_mm, maxwell_cell_count))
    return out


TEXTWIDTH_IN = 117.0 / 25.4  # SNmono text width
MIN_PT = 8.0
FIG_RC = {"font.size": MIN_PT, "axes.labelsize": MIN_PT, "axes.titlesize": MIN_PT, "xtick.labelsize": MIN_PT,
          "ytick.labelsize": MIN_PT, "legend.fontsize": MIN_PT, "legend.title_fontsize": MIN_PT, "pdf.fonttype": 42}


def _save(fig, path: Path, frac: float = 1.0, textwidth_in: float = TEXTWIDTH_IN) -> None:
    """Save cropped to the drawing and refuse it if any visible text prints below 8 pt at frac x the text width."""
    from matplotlib.text import Text

    target = frac * textwidth_in
    for _ in range(6):  # shrink the canvas until the cropped drawing is exactly the printed width
        fig.canvas.draw()
        width = fig.get_tightbbox(fig.canvas.get_renderer()).width  # inches
        if width <= target:
            break
        w, h = fig.get_size_inches()
        fig.set_size_inches(w - (width - target) - 0.01, h)
        if fig.get_layout_engine() is None and not fig.get_constrained_layout():
            fig.tight_layout()
    scale = target / width
    small = [(x.get_text(), x.get_fontsize()) for x in fig.findobj(Text)
             if x.get_visible() and x.get_text().strip() and x.get_fontsize() * scale < MIN_PT * 0.995]  # 0.5 %: crop rounding
    if small:
        raise ValueError(f"{path.name}: text below {MIN_PT} pt at print size (scale {scale:.2f}): {small[:5]}")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)


def figures(t: dict, out: Path) -> None:
    """Book schematics drawn from the model geometry (no performance numbers): cell patterns, chassis, build orientation."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(FIG_RC)
    import numpy as np

    from scripts.generate_tcc_schematics_pt import _cell_panel, chassis_figure
    from src.analysis.bloch_floquet import reentrant_wall_indicator
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    x0, xs = t["reference_cell_x0"], t["x_star"]
    fig, axes = plt.subplots(1, 3, figsize=(TEXTWIDTH_IN, 3.2))
    for ax, (th, tt, ln, hh), lab in zip(axes, ((x0["theta_deg"], x0["t_mm"], x0["l_mm"], 25.0),
                                                 (x0["theta_deg"], x0["t_mm"], x0["l_mm"], x0["h_mm"]),
                                                 (xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"])),
                                         ("(a) open cell", r"(b) $\mathbf{x}_0$", r"(c) $\mathbf{x}^*$"), strict=True):
        _cell_panel(ax, th, tt, ln, hh, f"{lab}\n$h/l$ = {hh / ln:.2f}", lang="en")
        ax.tick_params(labelsize=8)
        ax.xaxis.label.set_size(8)
        ax.yaxis.label.set_size(8)
        ax.title.set_size(8)
    fig.tight_layout()
    _save(fig, out / "cell_patterns.pdf", 1.0)
    plt.close(fig)

    chassis_figure(out, lang="en")

    cfg = ChassisModelConfig()
    w, hgt, fh = cfg.width_mm - 2 * cfg.rail_side_mm, cfg.height_mm, cfg.frame_height_mm
    s, z = np.meshgrid(np.linspace(0, w, 700), np.linspace(fh, hgt - fh, 900))
    th = math.radians(xs["theta_deg"])
    px, pz = 2 * xs["length_l"] * math.cos(th), 2 * (xs["height_h"] - xs["length_l"] * math.sin(th))  # rectangular period
    solid = reentrant_wall_indicator(np.mod(s, px), np.mod(z - fh, pz), xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"])
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 4.3))
    ax.imshow(solid, origin="lower", extent=(0, w, fh, hgt - fh), cmap="Greys", vmin=0, vmax=1.6)
    for z0 in (0.0, hgt - fh):
        ax.add_patch(plt.Rectangle((0, z0), w, fh, color="#9AA5B1"))
    ax.add_patch(plt.Rectangle((0, hgt - fh), w, fh, fill=False, hatch="////", color="#C0392B", lw=0.8))
    ax.text(w / 2, hgt + 1.5, "horizontal frame: chamfer or removable support", ha="center", fontsize=8, color="#C0392B")
    ax.add_patch(plt.Rectangle((-6, -4), w + 12, 4, color="#5D6D7E"))
    ax.text(w / 2, -2, "build plate", ha="center", va="center", fontsize=8, color="white")
    ax.annotate("", xy=(w + 4, 60), xytext=(w + 4, 20), arrowprops={"arrowstyle": "-|>", "color": "#1f4e79", "lw": 1.4})
    ax.text(w + 5.5, 40, "build direction\n= launch axis $z$", fontsize=8, color="#1f4e79", va="center")
    x_a, z_a = 20.0, 30.0
    ax.plot([x_a, x_a + 14 * math.cos(th)], [z_a, z_a + 14 * math.sin(th)], color="#8E44AD", lw=1.5)
    ax.plot([x_a, x_a + 14 * math.cos(math.pi / 4)], [z_a, z_a + 14 * math.sin(math.pi / 4)], color="#8E44AD", lw=1.0, ls="--")
    ax.plot([x_a, x_a + 15], [z_a, z_a], color="#8E44AD", lw=0.8, ls=":")
    # label above the build-direction arrow (z > 60) so it covers neither the arrow nor its caption
    ax.annotate(f"inclined wall: {xs['theta_deg']:.1f} deg\n45 deg self-support limit (dashed)", xy=(x_a + 7, z_a + 6), xytext=(8, 72),
                fontsize=8, color="#8E44AD", bbox={"fc": "white", "ec": "#8E44AD", "lw": 0.5, "alpha": 0.95},
                arrowprops={"arrowstyle": "-", "color": "#8E44AD", "lw": 0.6})
    ax.set(xlim=(-8, w + 30), ylim=(-6, hgt + 5), xlabel="$x$ (panel width) [mm]", ylabel="$z$ [mm]")
    ax.set_aspect("equal")
    fig.tight_layout()
    _save(fig, out / "build_orientation.pdf", 0.92)
    plt.close(fig)


def _flow(ax, boxes: dict[str, tuple[float, float, str, str]], arrows: list[tuple[str, str, str]]) -> None:
    """Boxes {key: (x, y, text, colour)} centred in axes coordinates, joined by labelled arrows (src, dst, label)."""
    for x, y, txt, col in boxes.values():
        ax.text(x, y, txt, ha="center", va="center", fontsize=MIN_PT, wrap=True,
                bbox={"boxstyle": "round,pad=0.35", "fc": col, "ec": "0.3", "lw": 0.7})
    for a, b, lab in arrows:
        (xa, ya), (xb, yb) = boxes[a][:2], boxes[b][:2]
        horizontal = abs(xb - xa) > abs(yb - ya)
        if horizontal:  # start and end at the box sides (half-width up to 0.2 of the axes), not at the centres
            d = 1 if xb > xa else -1  # the box edges sit at about 0.18 (source) and 0.22 (target) from the centres: arrow centred in the gap
            xa, xb = xa + 0.18 * d, xb - 0.22 * d
        shrink = 0 if horizontal else 22  # points: about half a box height
        ax.annotate("", xy=(xb, yb), xytext=(xa, ya), arrowprops={"arrowstyle": "-|>", "lw": 0.9, "color": "0.25",
                                                                   "shrinkA": shrink, "shrinkB": shrink})
        if lab:
            ax.text((xa + xb) / 2 + (0 if horizontal else 0.01), (ya + yb) / 2 + (0.02 if horizontal else 0), lab, fontsize=MIN_PT,
                    ha="center" if horizontal else "left", va="bottom" if horizontal else "center", color="0.25")
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")


def schematic_figures(out: Path) -> None:
    """Analysis chain and load path (Chapter 4) and the decision flow of the eight design rules (Chapter 7)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(FIG_RC)
    blue, grey, red, green = "#DCE9F5", "#EEEEEE", "#F6DCDC", "#E1F0DC"
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 4.4), gridspec_kw={"width_ratios": [1, 1]})
    _flow(a, {"g": (0.5, 0.94, "Cell geometry\n$(\\theta, t, l, h)$", grey),
              "r": (0.5, 0.78, "Voxel RVE\nhomogenization $\\mathbb{C}^H$", blue),
              "c": (0.5, 0.62, "Chassis FEA, P2\n(scikit-fem; Code_Aster\ncross-check)", blue),
              "v": (0.5, 0.44, "Modal random\nvibration, GEVS PSD", blue),
              "l": (0.5, 0.27, "RVE localization:\nwall stresses", red),
              "m": (0.5, 0.09, "Margins, fatigue,\nbuckling", green)},
          [("g", "r", ""), ("r", "c", ""), ("c", "v", ""), ("v", "l", ""), ("l", "m", "")])
    a.set_title("(a) analysis chain", loc="left")
    _flow(b, {"d": (0.5, 0.94, "Deployer base\nacceleration (PSD)", grey),
              "s": (0.5, 0.77, "Guides or feet:\nrigid / elastic /\nclamped", red),
              "r": (0.5, 0.58, "Four rails\n(axial path, $z$)", blue),
              "f": (0.5, 0.41, "Frames (top,\nbottom)", blue),
              "p": (0.5, 0.24, "Cellular side\npanels (shear)", blue),
              "w": (0.5, 0.07, "Cell walls", green)},
          [("d", "s", ""), ("s", "r", ""), ("r", "f", ""), ("f", "p", ""), ("p", "w", "")])
    b.set_title("(b) load path", loc="left")
    fig.tight_layout()
    _save(fig, out / "analysis_chain_load_path.pdf", 1.0)
    plt.close(fig)

    rules = ["1. Is the mechanism free?\n$c = h - 2l\\sin\\theta - t > 0$",
             "2. Self-support bounds $\\theta$:\nis the cell still open\nin the panel?",
             "3. Isolation needed?\nuse a soft mount,\nnot the wall",
             "4. RVE converged?\njitter, mesh, $\\varepsilon \\leq 10^{-5}$",
             "5. Support model stated?\nguided, elastic, clamped",
             "6. Wall stress bounded?\n$K_t$ bound + localization",
             "7. Priors true on data?\nablate on equal splits",
             "8. Every number generated?\nsingle source of truth"]
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 5.2))
    # snake layout: rules 1-4 down the left column, 5-8 up the right column
    boxes = {str(i): (0.24, 0.88 - 0.25 * i, r, blue) if i < 4 else (0.76, 0.13 + 0.25 * (i - 4), r, green) for i, r in enumerate(rules)}
    _flow(ax, boxes, [(str(i), str(i + 1), "yes") for i in range(7)])
    ax.text(0.5, 0.005, "A \"no\" at any box sends the design back to the geometry or to the model.", fontsize=MIN_PT,
            ha="center", va="bottom", style="italic")
    _save(fig, out / "design_rules_flowchart.pdf", 1.0)
    plt.close(fig)


def data_figures(t: dict, out: Path) -> None:
    """Book data figures: the finite element database (regimes and f1 against the analytic density) and the benchmark."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(FIG_RC)
    import numpy as np

    d = pd.read_csv(DOE)
    th = np.radians(d["theta_deg"])
    hl = d["height_h"] / d["length_l"]
    cross = hl < 2 * np.sin(th)
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 3.2))
    sc = a.scatter(d["theta_deg"], hl, c=d["first_natural_freq_hz"], s=10, cmap="viridis", edgecolors="none")
    g = np.linspace(44, 81, 200)
    a.plot(g, 2 * np.sin(np.radians(g)), "k-", lw=1.0, label=r"$h/l = 2\sin\theta$")
    a.plot(g, np.sin(np.radians(g)), "k:", lw=0.8, label=r"$h/l = \sin\theta$")
    xs = t["x_star"]
    a.plot(xs["theta_deg"], xs["height_h"] / xs["length_l"], "r*", ms=9, mec="k", mew=0.4, label=r"$\mathbf{x}^*$")
    a.set(xlabel=r"$\theta$ (deg)", ylabel=r"$h/l$")
    a.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=3, handlelength=1.3, columnspacing=0.8)  # inside, it hid the data and the x* marker
    fig.colorbar(sc, ax=a, label="$f_1$ (Hz)", location="top", pad=0.03, fraction=0.07)  # on top: a side bar put two $f_1$ labels side by side
    a.text(-0.16, 1.09, "(a)", transform=a.transAxes, fontsize=8)
    for sel, mk, lab in ((cross, "o", "crossing"), (~cross, "^", "open")):
        b.scatter(d["relative_density"][sel], d["first_natural_freq_hz"][sel], s=10, marker=mk, alpha=0.75, label=lab)
    b.set(xscale="log", xlabel=r"analytic density $\rho^*/\rho_s$ (surrogate input)", ylabel="$f_1$ (Hz)")
    b.axvline(1.0, color="0.5", lw=0.8, ls="--")
    b.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    b.legend(fontsize=8, frameon=False, loc="upper left")
    b.text(-0.16, 1.09, "(b)", transform=b.transAxes, fontsize=8)  # at 1.02 it touched the top tick label
    fig.tight_layout()
    _save(fig, out / "doe_density_frequency.pdf", 1.0)
    plt.close(fig)

    c17 = t["F3_C17_benchmark"]  # C18 (FEA objectives, own normalization) is tabulated, not overlaid
    n17 = len(c17["per_run_hv_norm_final"]["NSGA-II"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 3.0), gridspec_kw={"width_ratios": [1.25, 1]})
    for alg, c in zip(("NSGA-II", "NSGA-III", "MOEA/D", "qLogNEHVI"), ("C0", "C1", "C2", "C3"), strict=True):
        r = c17["anytime_hv_norm"][alg]
        mu, sd = np.asarray(r["mean"]), np.asarray(r["std"])
        a.plot(r["budgets"], mu, color=c, lw=1.2, marker="o", ms=2.5, label=alg)
        a.fill_between(r["budgets"], mu - sd, mu + sd, color=c, alpha=0.18, lw=0)
    a.set(xscale="log", xlabel="Evaluations", ylabel="Normalized HV")
    a.legend(frameon=False, loc="lower right", handlelength=1.4, borderaxespad=0.1)  # upper left hid the qLogNEHVI curve
    a.set_title(f"(a) surrogate, {n17} seeds", loc="left")
    algs = list(c17["per_run_hv_norm_final"])
    b.boxplot([c17["per_run_hv_norm_final"][k] for k in algs], showfliers=True)
    b.set_xticks(range(1, len(algs) + 1), ["NSGA-II", "NSGA-III", "MOEA/D", "qLogN."], rotation=30)
    b.set(ylabel="Final normalized HV")
    b.set_title("(b) final HV", loc="left")
    fig.tight_layout()
    _save(fig, out / "benchmark_hypervolume.pdf", 1.0)
    plt.close(fig)

    rve = t["F1_C03_C02_C01_rve"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.9))
    for cell, lab, c in (("x0", r"$\mathbf{x}_0$", "C0"), ("x_star", r"$\mathbf{x}^*$", "C1")):
        cv = rve["C03_convergence"][cell]["e_z_gpa"]
        a.plot(rve["meshes"], cv["values"], color=c, marker="o", ms=4, label=f"{lab}")
        a.axhline(cv["extrapolated"], color=c, ls=":", lw=0.9)
    a.set(xscale="log", xlabel="RVE elements across the cell", ylabel="$E_z^H$ (GPa)")
    a.set_xticks(rve["meshes"], [str(n) for n in rve["meshes"]])
    a.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    a.legend(fontsize=8, frameon=False, title="dotted: Richardson limit", title_fontsize=8,
             loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2)
    a.text(-0.16, 1.02, "(a)", transform=a.transAxes, fontsize=8)
    eps = [float(e) for e in rve["void_ratios"]]
    for cell, lab, c in (("x0", r"$\mathbf{x}_0$", "C0"), ("x_star", r"$\mathbf{x}^*$", "C1"), ("noncrossing_h25", "open cell", "C2")):
        v = rve["C02_void_sensitivity"][cell]["nu_zx_eff"]
        b.plot(eps, [v[str(e) if str(e) in v else repr(e)] for e in eps], color=c, marker="o", ms=4, label=lab)
    b.axhline(t["reference_cell_x0"]["nu_2d_beam_theory_h25"], color="C2", ls=":", lw=0.9, label="beam theory, open cell")
    b.axhline(0.0, color="0.6", lw=0.6)
    b.set(xscale="log", xlabel=r"void ratio $\varepsilon$", ylabel=r"$\nu_{zx}^H$")
    b.invert_xaxis()
    b.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=1)
    b.text(-0.16, 1.02, "(b)", transform=b.transAxes, fontsize=8)
    fig.tight_layout()
    _save(fig, out / "homogenization_convergence.pdf", 1.0)
    plt.close(fig)

    c12 = t["F1_chassis_C01_C08_C12"]["c12"]
    meshes = (("8x16", 8), ("12x24", 12), ("16x32", 16), ("24x48", 24))
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 3.4))
    ax.plot([1 / n for _, n in meshes], [c12["cases"][k]["f1_hz"] for k, _ in meshes], "o-", color="C1", label=r"$\mathbf{x}^*$")
    ax.plot([1 / n for _, n in meshes], [t["chassis_x0"]["f1_mesh_convergence_hz"][k] for k, _ in meshes], "s-", color="C0",
            label=r"$\mathbf{x}_0$")
    ext = c12["convergence"]["f1_hz"]["richardson_fine3"]["extrapolated"]
    ax.plot([0.0], [ext], "*", color="C1", ms=9, label=r"Richardson limit, $\mathbf{x}^*$")
    ax.set(xlabel=r"$1/n_{xy}$", ylabel="$f_1$ (Hz)", xlim=(-0.005, 0.135))
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    _save(fig, out / "chassis_convergence.pdf", 0.66)
    plt.close(fig)

    var, rep = t["F3_C16_surrogate_ablation"]["variants"], t["F3_C16_replicates"]["variants"]
    keys = [k for k, *_ in ABLATION]
    short = {"PG-ResNet*": "ResNet*", "PG-ResNet": "ResNet", "PG-ResNet + regime": "ResNet+reg", "MLP": "MLP",
             "GP (Mat\\'ern, ARD)": "GP", "Random forest": "RF", "Polynomial RS": "PRS"}
    names = [short[lab] + (f" {ga}/{mono}" if mono != "--" else "") for _, lab, ga, mono in ABLATION]
    dom = [("x_star_fuv_v30", r"$\mathbf{x}^*$", "C3"), ("external_crossing_cells", "crossing", "C0"), ("external_all", "global", "0.5")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 4.2), gridspec_kw={"width_ratios": [1.9, 1]})
    y = np.arange(len(keys))
    for j, (dk, lab, c) in enumerate(dom):
        vals = [100 * (var[k]["f1_bias_domains"][dk] if dk == "x_star_fuv_v30" else var[k]["f1_bias_domains"][dk]["mean"]) for k in keys]
        a.barh(y + (j - 1) * 0.27, vals, height=0.27, color=c, label=lab)
    a.set_yticks(y, names)
    a.axvline(0, color="k", lw=0.6)
    a.set(xlabel=r"Bias of $f_1$ (%)")
    a.invert_yaxis()
    a.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=3, handlelength=1.0, columnspacing=0.8)
    a.set_title("(a) bias by domain", loc="left")
    for i, k in enumerate(("resnet_ga0_mono0", "resnet_ga0.0075_mono0", "resnet_ga0_mono0.1", "resnet_ga0.0075_mono0.1")):
        e = rep[k]["ensemble_bias_pct"]
        b.errorbar(i, e["mean"], yerr=[[e["mean"] - e["ci95_low"]], [e["ci95_high"] - e["mean"]]], fmt="o",
                   color="C3" if "mono0.1" in k else "C0", capsize=3)
    b.axhline(0, color="k", lw=0.6)
    b.set_xticks(range(4), ["none", "GA", "mono", "both"], rotation=45)
    b.set(ylabel=r"Bias at $\mathbf{x}^*$, K = 5 (%)", xlabel="priors")
    b.set_title("(b) 95% CI", loc="left")
    fig.tight_layout()
    _save(fig, out / "surrogate_bias_ablation.pdf", 1.0)
    plt.close(fig)

    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

    psd = json.loads((ROOT / "data" / "processed" / "artigo_I_psd_curves.json").read_text())["cases"]
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 3.2))
    for key, lab, c in (("guided_rails_z", "guided rails, $z$", "C0"), ("guided_rails_x", "guided rails, $x$", "C1"),
                        ("clamped_feet_x", "clamped feet, $x$", "C3")):
        f = np.asarray(psd[key]["freq_hz"])
        ax.plot(f, np.sqrt(np.asarray(psd[key]["payload_g2_hz"]) / np.asarray(evaluate_nasa_gevs_psd(f))), color=c, lw=1.2, label=lab)
    ax.axhline(1.0, color="k", lw=0.8, ls="--", zorder=5, label="rigid-body motion")  # on top: the guided $x$ curve coincides with it
    ax.set(xscale="log", yscale="log", xlabel="Frequency (Hz)", ylabel=r"$|\ddot u_\mathrm{pay}/\ddot u_g|$", xlim=(20, 2000))
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    _save(fig, out / "transmissibility_function.pdf", 0.74)
    plt.close(fig)

    xs0, x0c = t["x_star"], t["reference_cell_x0"]
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 2.7))
    g = np.linspace(40, 85, 300)
    ax.fill_between(g, np.sin(np.radians(g)), 0.0, color="0.85", label=r"undefined cell, $h/l \leq \sin\theta$")
    for tl, ls_ in ((0.0, "-"), (0.05, "--"), (0.10, ":")):
        ax.plot(g, 2 * np.sin(np.radians(g)) + tl, "k", ls=ls_, lw=1.0, label=f"crossing boundary, $t/l$ = {tl:.2f}")
    ax.axvline(45.0, color="C3", lw=1.0, label="self-support limit")
    ax.add_patch(plt.Rectangle((45, 0.8), 35, 4.2, fill=False, ec="C0", lw=0.8, ls="-."))
    for (th_, hl_), mk, lab in (((x0c["theta_deg"], x0c["h_over_l"]), "D", r"$\mathbf{x}_0$"),
                                ((xs0["theta_deg"], xs0["height_h"] / xs0["length_l"]), "*", r"$\mathbf{x}^*$"),
                                ((x0c["theta_deg"], 25.0 / x0c["l_mm"]), "^", "open cell")):
        ax.plot(th_, hl_, mk, color="C1", ms=8 if mk == "*" else 5, mec="k", mew=0.4)
        ax.annotate(lab, (th_, hl_), xytext=(4, 3), textcoords="offset points", fontsize=8)
    ax.text(62, 4.6, "open cells", fontsize=8)
    ax.text(70, 1.15, "crossing cells", fontsize=8)
    ax.set(xlabel=r"$\theta$ (deg)", ylabel=r"$h/l$", xlim=(40, 85), ylim=(0, 5.2))
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, handlelength=1.6)
    fig.tight_layout()
    _save(fig, out / "crossing_design_map.pdf", 0.92)
    plt.close(fig)

    tol = t["F3_tolerance_sensitivity"]
    sw, ft = tol["finite_wall_boundary_sweep"], tol["f1_vs_thickness"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(TEXTWIDTH_IN, 2.8))
    pts = [d for d in tol["designs"] if d["kind"] not in ("finite_wall_boundary",)]
    a.scatter([d["crossing_clearance_mm"] for d in pts], [d["f1_hz"] for d in pts], s=12, color="0.55", label="tolerance runs")
    a.plot(sw["clearance_mm"], sw["f1_hz"], "o-", color="C3", ms=3.5, lw=1.2, label="boundary sweep")
    a.axvline(0.0, color="k", ls="--", lw=0.8)
    a.set(xlabel=r"$c = h - 2l\sin\theta - t$ (mm)", ylabel="$f_1$ (Hz)")
    a.legend(frameon=False, loc="lower left", handlelength=1.2)  # the lower-left corner holds no points
    a.set_title("(a) finite-wall boundary", loc="left")
    for key, lab, c in (("x_star_crossing", "crossing ($\\mathbf{x}^*$)", "C1"), ("noncrossing_c_0p30", "open, $c$ = 0.30 mm", "C0")):
        r = ft[key]
        f = np.asarray(r["f1_hz"])
        b.plot(r["t_mm"], 100 * (f / f[len(f) // 2] - 1), "o-", color=c, ms=3, lw=1.1, label=lab)
    b.set(xlabel="$t$ (mm)", ylabel=r"$\Delta f_1$ (%)")
    b.legend(frameon=False, handlelength=1.2)
    b.set_title("(b) $f_1(t)$", loc="left")
    fig.tight_layout()
    _save(fig, out / "tolerance_scatter.pdf", 1.0)
    plt.close(fig)


def _truth() -> dict:
    return json.loads((ROOT / "truth.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    truth = _truth()
    MACRO_FILE.write_text(render(macro_values(truth), truth["git_commit"]), encoding="utf-8")
    TABLE_DIR.mkdir(exist_ok=True)
    LISTING_DIR.mkdir(exist_ok=True)
    for name, src in tables(truth).items():
        (TABLE_DIR / name).write_text(src, encoding="utf-8")
    for name, src in listings().items():
        (LISTING_DIR / name).write_text(src, encoding="utf-8")
    figures(truth, OUT_DIR / "figures")
    schematic_figures(OUT_DIR / "figures")
    data_figures(truth, OUT_DIR / "figures")
    logger.info("Wrote %d macros, %d tables and %d listings to %s", len(macro_values(truth)), len(tables(truth)), len(listings()), OUT_DIR)
