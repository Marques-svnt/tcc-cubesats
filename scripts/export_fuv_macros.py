"""F2/F8: exports the FUV v3.0 numbers cited in the LaTeX works as macros, from truth.json only.

Every macro holds a plain number (dot decimal) meant for siunitx, e.g. ``\\SI{\\fuvXsFone}{\\hertz}``.
Suffixes: mesh A/B/C = 48/96/192 RVE elements, X = Richardson limit; void ratio A/B/C = 1e-3/1e-4/1e-5.
Rerun after build_truth_json; tests/test_fuv_macros.py fails if the .tex is stale.

Output: Entregas-finais/03-TCC-Graduacao-UESC/pacotes/fuv-v21.tex (file name kept for the TCC preamble)
"""

import json
import logging
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
TEX_OUT = ROOT / "Entregas-finais" / "03-TCC-Graduacao-UESC" / "pacotes" / "fuv-v21.tex"
MESH = {"A": "48", "B": "96", "C": "192"}
EPS = {"A": "0.001", "B": "0.0001", "C": "1e-05"}
CELLS = {"Xz": "x0", "Xs": "x_star", "Nc": "noncrossing_h25"}
CONVERGED_XS = "x_star|96|1e-05"  # f1_rve_studies solve of the chassis tensor of x* (FUV v3.0)
NOMINAL = "guided_rails|payload_1p0kg"  # design case of the single-number macros: deployer guides, 1.0 kg payload
RVE_Q = {"Rho": ("relative_density_voxel", ".4f"), "Ex": ("e_x_gpa", ".3f"), "Ez": ("e_z_gpa", ".3f"),
         "Gxz": ("g_xz_gpa", ".3f"), "Nuzx": ("nu_zx_eff", ".3f")}


def _get(t: dict, path: str) -> Any:
    for k in path.split("/"):
        t = t[int(k)] if isinstance(t, list) else t[k]
    return t


def macro_values(t: dict) -> dict[str, str]:
    """Macro name -> formatted number."""
    rve, ch = t["F1_C03_C02_C01_rve"], t["F1_chassis_C01_C08_C12"]
    from scripts.run_f1_rve_studies import deck_checks

    solves = json.loads((ROOT / "data" / "processed" / "f1_rve_studies.json").read_text(encoding="utf-8"))["solves"]
    deck = deck_checks(solves[CONVERGED_XS]["c_matrix_gpa"])
    c11, c15, c19, c21 = t["F1_C11_local_stress"], t["F1_C15_margins"], t["F1_C19_nondominance_topsis"], t["F1_C21_memorial"]
    x0, xs, sf, sur = t["reference_cell_x0"], t["x_star"], t["stress_and_fatigue_x_star"], t["surrogate"]
    cad = json.loads((ROOT / "data" / "cad_models" / "x_star_chassis_check.json").read_text(encoding="utf-8"))
    th = math.radians(xs["theta_deg"])
    spec: list[tuple[str, Callable[[], float], str]] = [
        # material inputs (configs/material_alsi10mg.yaml)
        *[(f"fuvMat{n}", (lambda k=k: t["material"][k]), fmt) for n, k, fmt in (
            ("E", "young_modulus_gpa", ".1f"), ("Nu", "poisson_ratio", ".2f"), ("Rho", "density_kg_m3", ".0f"),
            ("Sy", "yield_mpa", ".0f"), ("Su", "ultimate_mpa", ".0f"), ("Hv", "vickers_hv_literature", ".0f"),
            ("BasquinM", "basquin_m", ".1f"), ("BasquinC", "basquin_c", ".1e"))],
        # reference cell x0
        ("fuvXzTheta", lambda: x0["theta_deg"], ".2f"), ("fuvXzThick", lambda: x0["t_mm"], ".3f"),
        ("fuvXzL", lambda: x0["l_mm"], ".2f"), ("fuvXzH", lambda: x0["h_mm"], ".2f"),
        ("fuvXzHl", lambda: x0["h_over_l"], ".3f"), ("fuvXzTwoSin", lambda: x0["two_sin_theta"], ".3f"),
        ("fuvXzNuTwoD", lambda: x0["nu_2d_beam_theory"], ".2f"), ("fuvNcNuTwoD", lambda: x0["nu_2d_beam_theory_h25"], ".2f"),
        ("fuvXzGap", lambda: x0["depowdering_gap_mm"], ".2f"),
        # selected design x* (FUV v2.1)
        ("fuvXsTheta", lambda: xs["theta_deg"], ".2f"), ("fuvXsThick", lambda: xs["thickness_t"], ".3f"),
        ("fuvXsL", lambda: xs["length_l"], ".3f"), ("fuvXsH", lambda: xs["height_h"], ".3f"),
        ("fuvXsHl", lambda: xs["height_h"] / xs["length_l"], ".4f"), ("fuvXsTwoSin", lambda: 2 * math.sin(th), ".4f"),
        ("fuvXsGap", lambda: 2 * xs["length_l"] * math.cos(th) - 2 * xs["thickness_t"], ".2f"),
        ("fuvXsRho", lambda: xs["relative_density_voxel"], ".4f"), ("fuvXsMass", lambda: xs["m_structural_kg"], ".4f"),
        ("fuvXsMassTotal", lambda: xs["m_structural_kg"] + 1.0, ".3f"),
        ("fuvXsFone", lambda: xs["first_natural_freq_hz"], ".2f"), ("fuvXsFoneAster", lambda: xs["code_aster_f1_hz"], ".2f"),
        ("fuvXsAsterDiff", lambda: xs["code_aster_max_rel_diff_first12"], ".1e"),
        ("fuvXsGrms", lambda: xs["payload_grms"], ".2f"), ("fuvXsT", lambda: xs["transmissibility_ratio"], ".3f"),
        ("fuvXsSigma", lambda: xs["peak_3sigma_stress_mpa"], ".3f"), ("fuvXsSigmaRms", lambda: sf["sigma_rms_mpa"], ".3f"),
        ("fuvXsNuZero", lambda: sf["nu0_hz"], ".1f"), ("fuvXsAlphaTwo", lambda: sf["alpha2"], ".3f"),
        ("fuvXsDdirlik", lambda: sf["d_dirlik"], ".2e"), ("fuvXsDtovo", lambda: sf["d_tovo_benasciutti"], ".2e"),
        ("fuvXsDnarrow", lambda: sf["d_narrowband"], ".2e"), ("fuvXsDsteinberg", lambda: sf["d_steinberg"], ".2e"),
        ("fuvXsMSfatDirlik", lambda: sf["ms_fatigue"]["dirlik"], ".1e"), ("fuvXsMSfatTovo", lambda: sf["ms_fatigue"]["tovo_benasciutti"], ".1e"),
        ("fuvXsMSfatNarrow", lambda: sf["ms_fatigue"]["narrowband"], ".1e"), ("fuvXsMSfatSteinberg", lambda: sf["ms_fatigue"]["steinberg"], ".1e"),
        ("fuvXsMSfatStress", lambda: sf["stress_equivalent_fatigue_margin"], ".0f"),
        ("fuvMurakamiA", lambda: sf["murakami"]["HV115"]["fatigue_limit_mpa"]["20um"], ".0f"),
        ("fuvMurakamiB", lambda: sf["murakami"]["HV115"]["fatigue_limit_mpa"]["50um"], ".0f"),
        ("fuvMurakamiC", lambda: sf["murakami"]["HV115"]["fatigue_limit_mpa"]["100um"], ".0f"),
        ("fuvXsSurFone", lambda: xs["surrogate_f1_hz"], ".2f"),
        ("fuvXsSurErr", lambda: 100 * xs["surrogate_relative_error"]["first_natural_freq_hz"], ".2f"),
        ("fuvXsFoneVtwo", lambda: t["x_star_fuv_v2_history"]["first_natural_freq_hz"], ".2f"),
        ("fuvXsRhoVtwo", lambda: t["x_star_fuv_v2_history"]["relative_density_voxel"], ".4f"),
        # surrogate
        ("fuvSurRtwoFone", lambda: sur["test_mean"]["r2_f1"], ".3f"), ("fuvSurRtwoFoneSd", lambda: sur["test_std"]["r2_f1"], ".3f"),
        ("fuvSurNrmseFone", lambda: sur["test_mean"]["nrmse_f1_percent"], ".1f"), ("fuvSurNrmseFoneSd", lambda: sur["test_std"]["nrmse_f1_percent"], ".1f"),
        ("fuvSurRtwoSigma", lambda: sur["test_mean"]["r2_stress"], ".3f"), ("fuvSurRtwoSigmaSd", lambda: sur["test_std"]["r2_stress"], ".3f"),
        ("fuvSurRtwoGrms", lambda: sur["test_mean"]["r2_grms"], ".3f"), ("fuvSurRtwoGrmsSd", lambda: sur["test_std"]["r2_grms"], ".3f"),
        ("fuvSurRtwoMean", lambda: sur["test_mean"]["r2_mean"], ".3f"), ("fuvSurRtwoMeanSd", lambda: sur["test_std"]["r2_mean"], ".3f"),
        ("fuvSurN", lambda: sur["n_samples"], ".0f"), ("fuvSurSeeds", lambda: sur["n_seeds"], ".0f"),
        ("fuvWallTime", lambda: t["fea_wall_time_C20"]["mean_s"], ".1f"), ("fuvWallTimeSd", lambda: t["fea_wall_time_C20"]["std_s"], ".1f"),
        # sub-wavelength argument: c_L = sqrt(E / rho_s), lambda at 2000 Hz, x0 RVE height 2 (h - l sin theta)
        ("fuvCl", lambda: math.sqrt(t["material"]["young_modulus_gpa"] * 1e9 / t["material"]["density_kg_m3"]), ".0f"),
        ("fuvLambdaMin", lambda: math.sqrt(t["material"]["young_modulus_gpa"] * 1e9 / t["material"]["density_kg_m3"]) / 2000.0, ".2f"),
        ("fuvCellHeight", lambda: 2 * (x0["h_mm"] - x0["l_mm"] * math.sin(math.radians(x0["theta_deg"]))), ".2f"),
        ("fuvALambda", lambda: 2 * (x0["h_mm"] - x0["l_mm"] * math.sin(math.radians(x0["theta_deg"]))) * 1e-3
         / (math.sqrt(t["material"]["young_modulus_gpa"] * 1e9 / t["material"]["density_kg_m3"]) / 2000.0), ".4f"),
        # FEA cost of the NSGA-II search that produced x* (population 40 x 25 generations, V19)
        ("fuvNsgaEvals", lambda: 40 * 25, ".0f"),
        ("fuvNsgaHours", lambda: 40 * 25 * t["fea_wall_time_C20"]["mean_s"] / 3600.0, ".0f"),
        # Bloch-Floquet x0 (kHz)
        ("fuvBlochAcMin", lambda: min(t["bloch_x0"]["band_max_hz"][:3]) / 1e3, ".0f"),
        ("fuvBlochAcMax", lambda: max(t["bloch_x0"]["band_max_hz"][:3]) / 1e3, ".0f"),
        ("fuvBlochOptMin", lambda: t["bloch_x0"]["band_min_hz"][3] / 1e3, ".0f"),
        # ELAS_ORTH constants of x* passed to both codes (converged C^H: RVE 96, jitter 0, eps 1e-5; MPa) and checks
        *[(f"fuvOrth{k.replace('_', '').replace('NU', 'Nu')}", (lambda k=k: deck["elas_orth_mpa"][k]),
           ".3f" if k.startswith("NU") else ".0f") for k in ("E_L", "E_T", "E_N", "NU_LT", "NU_LN", "NU_TN", "G_LT", "G_LN", "G_TN")],
        ("fuvOrthDelta", lambda: deck["elas_orth_mpa"]["lempriere_delta"], ".3f"),
        ("fuvOrthEigMin", lambda: min(deck["c_eigenvalues_gpa"]), ".2f"),
        ("fuvOrthResidual", lambda: deck["non_orthotropic_residual"], ".1e"),
        ("fuvRhoExactXs", lambda: rve["exact_relative_density_monte_carlo"]["x_star"]["mean"], ".4f"),
        ("fuvRhoExactXz", lambda: rve["exact_relative_density_monte_carlo"]["x0"]["mean"], ".4f"),
        # C01 chassis effect (production RVE 48 vs converged, eps 1e-5)
        ("fuvCzeroFoneEpsC", lambda: ch["c01"]["cases"]["rve96_jitter_eps1e-05"]["f1_hz"], ".2f"),
        ("fuvCzeroFoneB", lambda: ch["c01"]["cases"]["rve96_jitter_eps0.001"]["f1_hz"], ".2f"),
        # C12 chassis mesh convergence at x*
        *[(f"fuvMeshFone{n}", (lambda k=k: ch["c12"]["cases"][k]["f1_hz"]), ".2f")
          for n, k in (("A", "8x16"), ("B", "12x24"), ("C", "16x32"), ("D", "24x48"), ("LayTwo", "16x32_layers2"), ("LayThree", "16x32_layers3"))],
        *[(f"fuvMeshT{n}", (lambda k=k: ch["c12"]["cases"][k]["transmissibility"]), ".4f") for n, k in (("A", "8x16"), ("B", "12x24"), ("C", "16x32"), ("D", "24x48"))],
        *[(f"fuvMeshSigma{n}", (lambda k=k: ch["c12"]["cases"][k]["sigma_3sigma_vm_mpa"]), ".3f") for n, k in (("A", "8x16"), ("B", "12x24"), ("C", "16x32"), ("D", "24x48"))],
        ("fuvMeshFoneX", lambda: ch["c12"]["convergence"]["f1_hz"]["richardson_fine3"]["extrapolated"], ".2f"),
        ("fuvMeshFoneP", lambda: ch["c12"]["convergence"]["f1_hz"]["richardson_fine3"]["observed_order"], ".2f"),
        ("fuvMeshFoneGci", lambda: 100 * ch["c12"]["convergence"]["f1_hz"]["richardson_fine3"]["gci_fine"], ".2f"),
        ("fuvMeshFoneDisc", lambda: 100 * (xs["first_natural_freq_hz"] / ch["c12"]["convergence"]["f1_hz"]["richardson_fine3"]["extrapolated"] - 1), ".1f"),
        ("fuvMeshTX", lambda: ch["c12"]["convergence"]["transmissibility"]["richardson_fine3"]["extrapolated"], ".4f"),
        ("fuvMeshSigmaX", lambda: ch["c12"]["convergence"]["sigma_3sigma_vm_mpa"]["richardson_fine3"]["extrapolated"], ".3f"),
        # C08 three axes x two supports
        *[(f"fuvAx{s}{a.upper()}{q}", (lambda k=f"{sk}_{a}", key=key: ch["c08"]["cases"][k][key] if key != "dmax" else
                                       max(v for kk, v in ch["c08"]["cases"][k]["fatigue_120s"].items() if kk.startswith("d_"))), fmt)
          for s, sk in (("Gd", "guided_rails"), ("Cl", "clamped_feet")) for a in "xyz"
          for q, key, fmt in (("Fone", "f1_hz", ".2f"), ("Grms", "payload_grms", ".2f"), ("T", "transmissibility", ".3f"),
                              ("Sigma", "sigma_3sigma_vm_mpa", ".3f"), ("D", "dmax", ".1e"))],
        # C11 strut-level stresses (lateral governs)
        ("fuvLocSigmaPanelLat", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["panel_macro_sigma_3sigma_mpa"], ".3f"),
        ("fuvLocSigmaPanelZ", lambda: c11["cases"]["guided_rails|payload_1p0kg|z"]["panel_macro_sigma_3sigma_mpa"], ".3f"),
        ("fuvLocBoundLat", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["bound_kt_over_rho_sigma_3sigma_mpa"], ".2f"),
        ("fuvLocBoundZ", lambda: c11["cases"]["guided_rails|payload_1p0kg|z"]["bound_kt_over_rho_sigma_3sigma_mpa"], ".2f"),
        ("fuvLocRveLatB", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["rve_localization"]["96"]["local_sigma_3sigma_mpa"], ".2f"),
        ("fuvLocRveLatC", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["rve_localization"]["192"]["local_sigma_3sigma_mpa"], ".2f"),
        ("fuvLocRveZC", lambda: c11["cases"]["guided_rails|payload_1p0kg|z"]["rve_localization"]["192"]["local_sigma_3sigma_mpa"], ".2f"),
        ("fuvLocRveLatPnn", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["rve_localization"]["192"]["local_sigma_3sigma_p99_voxels_mpa"], ".1f"),
        ("fuvLocFactor", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["rve_localization"]["192"]["localization_factor_vs_panel_macro"], ".1f"),
        ("fuvLocDbound", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["fatigue_bound_120s"]["d_narrowband"], ".1e"),
        ("fuvLocDrve", lambda: c11["cases"]["guided_rails|payload_1p0kg|x"]["rve_localization"]["192"]["fatigue_120s"]["d_narrowband"], ".1e"),
        ("fuvLocKt", lambda: c11["kt"], ".0f"),
        # C15 margins: stress level (Rail/Bound/Rve/Clamp) x FS set (Pf/Pt/Rd/Na) x yield/ult
        *[(f"fuvMS{sn}{fn}{yn}", (lambda ck=ck, sk=sk, fk=fk, yk=yk: c15["combinations"][ck]["margins"][sk][fk][yk]), ".2f")
          for sn, ck, sk in (("Rail", NOMINAL, "macro_rails_frames_panels"), ("Bound", NOMINAL, "wall_bound_kt5_over_rho"),
                             ("Rve", NOMINAL, "wall_rve_localization_max"),
                             ("Clamp", "clamped_feet|payload_1p0kg", "macro_rails_frames_panels"))
          for fn, fk in (("Pf", "nasa_std_5001b_protoflight"), ("Pt", "nasa_std_5001b_prototype"),
                         ("Rd", "gsfc_std_7000b_random_test_verified"), ("Na", "gsfc_std_7000b_analysis_only_no_test"))
          for yn, yk in (("Y", "ms_yield"), ("U", "ms_ultimate"))],
        ("fuvMinMargin", lambda: c15["min_margin_design_case"], ".2f"),
        # C19
        ("fuvParetoDominators", lambda: c19["dominance_all"]["n_dominating_samples"], ".0f"),
        ("fuvParetoFrontAll", lambda: c19["dominance_all"]["pareto_front_size_with_x_star"], ".0f"),
        ("fuvParetoFrontFeas", lambda: c19["dominance_feasible"]["pareto_front_size_with_x_star"], ".0f"),
        ("fuvNfeasible", lambda: c19["n_feasible"], ".0f"),
        ("fuvTopsisRankAll", lambda: c19["topsis_fea_data"]["x_star_rank"], ".0f"),
        ("fuvTopsisNall", lambda: c19["topsis_fea_data"]["n_alternatives"], ".0f"),
        ("fuvTopsisRankFront", lambda: c19["topsis_fea_pareto_front"]["x_star_rank"], ".0f"),
        ("fuvTopsisTopFive", lambda: 100 * c19["topsis_weight_sensitivity"]["fraction_x_star_top5"], ".0f"),
        ("fuvTopsisNweights", lambda: c19["topsis_weight_sensitivity"]["n_weight_vectors"], ".0f"),
        # C21 memorial
        ("fuvOverUpright", lambda: c21["overhang_deg"]["upright"]["panel_y"]["inclined_axis_min_deg"], ".1f"),
        ("fuvOverTiltXs", lambda: c21["overhang_deg"]["tilt45_about_y"]["panel_y"]["inclined_axis_min_deg"], ".1f"),
        # CAD (STEP) of x*: python -m src.cad.x_star_chassis
        ("fuvCadMass", lambda: cad["mass_cad_kg"], ".4f"), ("fuvCadMassDiff", lambda: abs(cad["mass_diff_pct"]), ".2f"),
        ("fuvCadAngle", lambda: cad["min_strut_angle_deg"], ".1f"), ("fuvCadVolume", lambda: cad["volume_mm3"] / 1e3, ".2f"),
        ("fuvFreeLength", lambda: c21["buckling_free_length_mm"]["inclined_strut_free_length"], ".2f"),
        *[(f"fuvQs{n}", (lambda a=a, r=r: c21["quasi_static_fea_15g"][f"guided_rails|{a}"]["von_mises_max_by_region_mpa"][r]), ".3f")
          for n, a, r in (("RailZ", "z", "rail"), ("FrameZ", "z", "frame"), ("RailLat", "x", "rail"), ("FrameLat", "x", "frame"))],
        ("fuvQsStrutRveZ", lambda: c21["quasi_static_fea_15g"]["guided_rails|z"]["panel_local_rve_mpa"], ".2f"),
        ("fuvQsStrutBoundZ", lambda: c21["quasi_static_fea_15g"]["guided_rails|z"]["panel_local_bound_kt_over_rho_mpa"], ".2f"),
        ("fuvQsStrutRveLat", lambda: c21["quasi_static_fea_15g"]["guided_rails|x"]["panel_local_rve_mpa"], ".2f"),
        ("fuvQsStrutBoundLat", lambda: c21["quasi_static_fea_15g"]["guided_rails|x"]["panel_local_bound_kt_over_rho_mpa"], ".2f"),
        ("fuvQsPayload", lambda: c21["quasi_static_fea_15g"]["guided_rails|z"]["payload_mass_kg"], ".3f"),
        *[(f"fuvQa{n}", (lambda k=k, f=f: c21["quasi_static_analytic"][k][f]), fmt)
          for n, k, f, fmt in (("RailA", "preload_40N_K1", "rail_stress_mpa", ".3f"), ("RailB", "preload_55.6N_K1", "rail_stress_mpa", ".3f"),
                               ("SfYieldA", "preload_40N_K1", "rail_yield_safety_factor", ".0f"), ("SfYieldB", "preload_55.6N_K1", "rail_yield_safety_factor", ".0f"),
                               ("SfRailBuckA", "preload_40N_K1", "rail_buckling_safety_factor", ".0f"), ("SfRailBuckB", "preload_55.6N_K1", "rail_buckling_safety_factor", ".0f"),
                               ("SfStrutKone", "preload_55.6N_K1", "strut_buckling_safety_factor", ".0f"),
                               ("SfStrutKhalf", "preload_55.6N_K0.5", "strut_buckling_safety_factor", ".0f"),
                               ("SfWallKone", "preload_55.6N_K1", "vertical_wall_buckling_safety_factor", ".0f"),
                               ("SfWallKhalf", "preload_55.6N_K0.5", "vertical_wall_buckling_safety_factor", ".0f"))],
        ("fuvHeliCapacity", lambda: c21["helicoil_m3"]["pullout_capacity_n"], ".0f"),
        ("fuvHeliApplied", lambda: c21["helicoil_m3"]["applied_per_boss_n"], ".0f"),
        ("fuvHeliMS", lambda: c21["helicoil_m3"]["ms_pullout_ultimate_1.4"], ".1f"),
        ("fuvHeliRatio", lambda: c21["helicoil_m3"]["strip_to_screw_ratio"], ".2f"),
    ]
    # RVE convergence (C03), Richardson limit and void-ratio sensitivity (C02)
    for cn, ck in CELLS.items():
        for qn, (qk, fmt) in RVE_Q.items():
            conv = rve["C03_convergence"][ck][qk]
            spec += [(f"fuvRve{cn}{qn}{mn}", (lambda v=v: v), fmt) for mn, v in zip("ABC", conv["values"], strict=True)]
            if not math.isnan(conv["extrapolated"]):
                spec.append((f"fuvRve{cn}{qn}X", (lambda v=conv["extrapolated"]: v), fmt))
            spec += [(f"fuvEps{cn}{qn}{en}", (lambda ck=ck, qk=qk, e=e: rve["C02_void_sensitivity"][ck][qk][e]), fmt) for en, e in EPS.items()]
    # surrogate bias rounds
    spec += [(f"fuvBias{n}{q}", (lambda i=i, k=k, s=s: t["surrogate_bias_rounds"][i][k] * s), fmt)
             for i, n in enumerate("ABCDE")
             for q, k, s, fmt in (("Sur", "surrogate_f1_hz", 1, ".2f"), ("Fea", "fea_f1_hz", 1, ".2f"), ("Err", "relative_error", 100, ".2f"))]
    out: dict[str, str] = {}
    for name, fn, fmt in spec:
        if name in out:
            raise ValueError(f"duplicate macro {name}")
        out[name] = format(float(fn()), fmt)
    out.update(_v3_macros(t, out))
    return out


def _v3_macros(t: dict, existing: dict[str, str]) -> dict[str, str]:
    """FUV v3.0 numbers of the book (G1-G5, M1-M3, M5), same functions as the SpringerBriefs macros, renamed sb -> fuv.

    A name that already exists keeps its FUV v2.1 definition (same quantity, the format of the TCC text).
    """
    from scripts.export_springer_brief_artifacts import THERMAL, _v3_chassis_spec, _v3_spec
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

    bs, rep = t["F1_baselines"]["summary"], t["F3_C16_replicates"]
    mat, c21, hc = t["material"], t["F1_C21_memorial"], t["F1_C21_memorial"]["helicoil_m3"]
    s_wall = t["F1_C15_margins"]["combinations"]["guided_rails|payload_1p0kg"]["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"]
    spec = [*_v3_spec(t), *_v3_chassis_spec(t),
            # consistency checks of the fatigue inputs (TCC review): Basquin curve at 1e7 cycles, k_a = 0.5 sensitivity
            ("sbBasquinSe", lambda: (mat["basquin_c"] / 1e7) ** (1 / mat["basquin_m"]), ".1f"),
            ("sbFatMsKaHalf", lambda: 0.5 * c21["fatigue_stress_ratio"]["limits_mpa"]["endurance_1e7_machined"] / s_wall - 1, ".2f"),
            # smallest area factor for which the insert still outlasts the screw proof load
            ("sbHeliFaMin", lambda: hc["shear_area_factor"] / hc["strip_to_screw_ratio"], ".2f"),
            # inputs of the illustrative thermal clearance stack-up that gives the cold-soak clearance
            ("sbThWcan", lambda: THERMAL["w_can_mm"], ".2f"), ("sbThWsat", lambda: THERMAL["w_sat_mm"], ".2f"),
            ("sbThCteCan", lambda: THERMAL["cte_can"] * 1e6, ".1f"), ("sbThCteSat", lambda: THERMAL["cte_sat"] * 1e6, ".1f"),
            ("sbThDtCan", lambda: THERMAL["dt_can_cold_case_k"], ".0f"), ("sbThDtSat", lambda: THERMAL["dt_sat_cold_case_k"], ".0f"),
            ("sbBlMassRedPct", lambda: 100 * (1 - bs["x_star"]["guided_rails"]["m_structural_kg"]
                                              / bs["solid_panel_1p6mm"]["guided_rails"]["m_structural_kg"]), ".1f"),
            ("sbExtN", lambda: t["F3_C16_surrogate_ablation"]["n_external"], ".0f"),
            *[(f"sbRep{n}EnsBias{q}", (lambda v=v, k=k: rep["variants"][v]["ensemble_bias_pct"][k]), ".2f")
              for n, v in (("Prod", "resnet_ga0.0075_mono0.1"), ("Plain", "resnet_ga0_mono0"))
              for q, k in (("", "mean"), ("Lo", "ci95_low"), ("Hi", "ci95_high"))],
            *[(f"sbRepTest{n}Ens{q}", (lambda pr=pr, k=k: rep["tests_mono_on_vs_off"][pr]["ensemble_level_k5"][k]), fmt)
              for n, pr in (("A", "resnet_ga0_mono0.1_vs_resnet_ga0_mono0"), ("B", "resnet_ga0.0075_mono0.1_vs_resnet_ga0.0075_mono0"))
              for q, k, fmt in (("Diff", "mean_difference_pct", ".2f"), ("T", "paired_t_p", ".1e"))],
            ("sbRepK", lambda: rep["variants"]["resnet_ga0_mono0"]["ensemble_bias_pct"]["n"], ".0f"),
            ("sbProdCovTwo", lambda: t["F3_C16_surrogate_ablation"]["variants"]["resnet_ga0.0075_mono0.1"]["calibration"]["raw_coverage_2sigma"]["first_natural_freq_hz"], ".2f"),
            ("sbMilesW", lambda: float(evaluate_nasa_gevs_psd(t["x_star"]["first_natural_freq_hz"])), ".3f"),
            ("sbBlFoneRatioEq", lambda: bs["x_star"]["guided_rails"]["f1_hz"] / bs["solid_panel_equal_mass"]["guided_rails"]["f1_hz"], ".2f")]
    out: dict[str, str] = {}
    for name, fn, fmt in spec:
        fname = "fuv" + name[2:]
        if fname in existing or fname in out:
            continue
        out[fname] = format(float(fn()), fmt)
    return out


def render(macros: dict[str, str]) -> str:
    """LaTeX source of the macro file."""
    lines = ["% Generated by scripts/export_fuv_macros.py from truth.json (FUV v3.0). Do not edit by hand.",
             f"% git commit of truth.json: {_git_commit()}"]
    return "\n".join(lines + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]) + "\n"


def _git_commit() -> str:
    return json.loads((ROOT / "truth.json").read_text())["git_commit"]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    m = macro_values(json.loads((ROOT / "truth.json").read_text()))
    TEX_OUT.write_text(render(m), encoding="utf-8")
    logger.info("Wrote %d macros to %s", len(m), TEX_OUT)
