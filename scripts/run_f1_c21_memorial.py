"""C21: engineering memorial for x* (plan section 7).

1. Overhang angles per member family, upright and 45 deg build orientation (V05).
2. Quasi-static +-15 g on each axis with a 2.00 kg CubeSat (V13) for the three supports of C11: chassis FEA
   (payload = 2.00 kg - structure, smeared on the rails), macro stresses per region, strut-level panel stresses
   (RVE localization, K_t/rho bound) and the mean axial stress of each wall family; analytical rail compression
   with the P-POD spring preload (40 N and 55.6 N).
3. Euler buckling of the inclined struts (real free length of the crossing cell) and of the vertical walls with the
   governing compressive wall stress (F7-T02, M5): RVE mean axial stress per wall family under 15 g and under the
   3-sigma random response (C11, every support and payload case), next to the analytic rail-strain case.
4. Helicoil M3 pull-out of the PC/104 bosses.
5. Fatigue (F7-T02, M5) as stress ratios: the 3-sigma wall stress against the 1e7-cycle fatigue limit reduced by the
   Marin surface factor (as-forged curve, a proxy for the as-built L-PBF skin) and against Murakami limits
   (HV 100/115/125, sqrt(area) 20/50/100 um). Spectral damages (C11) stay as secondary information; the
   stress-equivalent margin (0.25 / D)^(1/m) - 1 is not used as a margin.

Output: data/processed/f1_c21_memorial.json
"""

import json
import logging
import math
from dataclasses import asdict
from pathlib import Path

import numpy as np

from scripts.run_f1_c11_local_stress import KT, _localization
from scripts.run_f1_chassis_studies import x_star, x_star_converged
from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c
from src.analysis.quasi_static_checks import QuasiStaticLaunchCase, evaluate_quasi_static_launch
from src.analysis.scikit_fem_chassis_solver import _VM_Q, solve_chassis
from src.analysis.strut_localization import local_vm_forms, max_local_msq
from src.core.geometry import inclined_strut_free_length, member_overhang_angles
from src.core.settings import get_settings

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_c21_memorial.json"
TOTAL_MASS_KG = 2.00  # V13, conservative
# Marin surface factor k_a = a S_ut^b, "as-forged" (Budynas & Nisbett, Shigley's MED 10th ed., Table 6-2); shortcut:
# a wrought-surface curve as a proxy for the as-built L-PBF skin, replace with as-built AlSi10Mg S-N data when available
MARIN_AS_FORGED = (272.0, -0.995)
LOAD_G = 15.0
PRELOADS_N = (40.0, 55.6)  # V13: one value must be chosen and cited; both reported
# Helicoil M3x0.5, engagement 1.5 D (TCC section 4). shortcut: STI tapped major diameter 3.65 mm and a 0.5
# shear-area factor are engineering estimates; replace with the insert catalogue / FED-STD-H28 thread areas.
HELICOIL = {"d_sti_mm": 3.65, "engagement_mm": 4.5, "shear_area_factor": 0.5, "n_bosses": 4, "load_sharing_bosses": 2,
            "screw_tensile_area_mm2": 5.03, "screw_proof_mpa": 450.0}  # M3 A2-70 (ISO 3506-1)


def quasi_static_fea(loc: dict) -> dict:
    """Static 15 g per support and axis from the chassis FEA (static residual of the solver, 1 g -> 15 g)."""
    from scripts.run_f1_c11_local_stress import FAMILIES, SUPPORTS, structural_mass_kg
    from src.analysis.strut_localization import family_axial_forms

    m_struct = structural_mass_kg()
    out: dict = {}
    for support, extra in SUPPORTS.items():
        for axis in "xyz":
            cfg = ChassisModelConfig(**x_star_converged(), n_div_xy=16, n_div_z=32, support=support, **extra,
                                     payload_mass_kg=TOTAL_MASS_KG - m_struct, excitation_axis=axis)
            res = solve_chassis(cfg, n_modes=6, f_cut_hz=0.0, keep_fields=True)
            fl = res.fields
            vm = {reg: float(LOAD_G * np.sqrt(np.einsum("ae,ab,be->e", s, _VM_Q, s)).max()) for reg, s in fl["static_stress_per_g"].items()}
            c_h = fl["c_panel_rve_axes"]
            c_s = isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio)
            forms = local_vm_forms(loc["a"], c_s)
            w = family_axial_forms(loc["a"], c_s, loc["family"], cfg.theta_deg)
            panel_macro, local, axial = 0.0, 0.0, np.zeros(3)
            for eps in fl["static_panel_strain_per_g"].values():
                sig = c_h @ eps
                panel_macro = max(panel_macro, float(LOAD_G * np.sqrt(np.einsum("ae,ab,be->e", sig, _VM_Q, sig)).max()))
                local = max(local, LOAD_G * math.sqrt(max_local_msq(np.einsum("ae,be->eab", eps, eps), forms)[0]))
                axial = np.maximum(axial, LOAD_G * np.abs(w @ eps).max(axis=1))  # +-15 g: either sign is compressive
            out[f"{support}|{axis}"] = {
                "payload_mass_kg": cfg.payload_mass_kg, "rigid_body_mass_kg": res.rigid_body_mass_kg,
                "static_reaction_check_kg": fl["static_reaction_per_unit_accel"] * 1e3,
                "von_mises_max_by_region_mpa": vm, "governing_region": max(vm, key=vm.get), "panel_macro_vm_mpa": panel_macro,
                "panel_local_bound_kt_over_rho_mpa": panel_macro * KT / res.panel_relative_density,
                "panel_local_rve_mpa": local,
                "wall_mean_axial_compression_mpa": dict(zip(FAMILIES, axial.tolist(), strict=True))}
            logger.info("C21 15 g %s|%s: %s", support, axis, {k: round(v, 3) for k, v in vm.items()})
    return out


def wall_buckling(geom: dict, qs: dict, c11: dict) -> dict:
    """Euler factor sigma_cr / sigma_comp of each wall family, sigma_cr = pi^2 E t^2 / (12 (K L)^2) (thin in-plane axis)."""
    from scripts.run_f1_c11_local_stress import FAMILIES

    e_s = get_settings().alsi10mg.material.young_modulus_gpa * 1e3
    t = geom["thickness_t_mm"]
    lengths = {"vertical_wall": geom["height_h_mm"],
               **dict.fromkeys(FAMILIES[1:], inclined_strut_free_length(geom["theta_deg"], geom["length_l_mm"], geom["height_h_mm"]))}
    demand = {"quasi_static_15g": {k: v["wall_mean_axial_compression_mpa"] for k, v in qs.items()},
              "random_3sigma": {k: v["wall_mean_axial_sigma_3sigma_mpa"] for k, v in c11["governing"].items()}}
    out: dict = {"free_length_mm": lengths, "critical_stress_mpa": {}, "factors": {}}
    for k_eff in (1.0, 0.5):
        crit = {fam: math.pi**2 * e_s * t**2 / (12.0 * (k_eff * lengths[fam]) ** 2) for fam in FAMILIES}
        out["critical_stress_mpa"][f"K{k_eff:g}"] = crit
        out["factors"][f"K{k_eff:g}"] = {load: {case: {fam: crit[fam] / d[fam] for fam in FAMILIES} for case, d in cases.items()}
                                         for load, cases in demand.items()}
    out["governing"] = {kk: min(((load, case, fam, f) for load, cases in v.items() for case, d in cases.items() for fam, f in d.items()),
                                key=lambda r: r[3]) for kk, v in out["factors"].items()}
    return out


def fatigue_stress_ratios(c11: dict) -> dict:
    """MS = limit / sigma_3sigma - 1 against the surface-reduced 1e7 fatigue limit and Murakami limits."""
    from scripts.run_spectral_fatigue_and_defects import DEFECTS_UM, HV_ASSUMED
    from src.analysis.spectral_fatigue_flife import murakami_fatigue_limit_mpa

    mat = get_settings().alsi10mg
    a, b = MARIN_AS_FORGED
    k_a = a * mat.strength_limits.ultimate_tensile_strength_mpa**b
    sigma_e = mat.fatigue_properties.fatigue_strength_limit_mpa
    limits = {"endurance_1e7_machined": sigma_e, "endurance_1e7_as_built_marin": k_a * sigma_e,
              **{f"murakami_HV{hv:g}_{d:g}um": float(murakami_fatigue_limit_mpa(d, hv)) for hv in HV_ASSUMED for d in DEFECTS_UM}}
    cases = {}
    for key, g in c11["governing"].items():
        stresses = {"wall_rve_localization_max": g["max_local_rve_sigma_3sigma_mpa"],
                    "wall_rve_localization_p99": g["max_local_rve_p99_sigma_3sigma_mpa"],
                    "wall_bound_kt5_over_rho": g["bound_kt_over_rho_sigma_3sigma_mpa"],
                    "macro": g["macro_sigma_3sigma_mpa"]}
        cases[key] = {"sigma_3sigma_mpa": stresses,
                      "ms": {sn: {ln: lim / sig - 1.0 for ln, lim in limits.items()} for sn, sig in stresses.items()}}
    worst = min(((k, sn, ln, m) for k, c in cases.items() for sn, d in c["ms"].items() for ln, m in d.items()), key=lambda r: r[3])
    return {"marin_as_forged_a_b": MARIN_AS_FORGED, "k_a": k_a, "limits_mpa": limits,
            "amplitude": "3-sigma von Mises taken as a fully reversed amplitude (R = -1)", "cases": cases,
            "min_ms": {"case": worst[0], "stress": worst[1], "limit": worst[2], "ms": worst[3]},
            "primary_metric": "stress ratio vs. surface-reduced endurance limit and Murakami; spectral damage is secondary"}


def main() -> None:
    """Writes the C21 memorial."""
    mat = get_settings().alsi10mg
    geom = x_star()
    c11 = json.loads((OUT.parent / "f1_c11_local_stress.json").read_text())
    th, t, length, h = geom["theta_deg"], geom["thickness_t_mm"], geom["length_l_mm"], geom["height_h_mm"]
    free = inclined_strut_free_length(th, length, h)
    analytic = {
        f"preload_{p:g}N_K{k:g}": asdict(evaluate_quasi_static_launch(QuasiStaticLaunchCase(
            cubesat_mass_kg=TOTAL_MASS_KG, load_factor_g=LOAD_G, spring_preload_n=p, theta_deg=th, thickness_t_mm=t,
            length_l_mm=length, height_h_mm=h, strut_free_length_mm=free, strut_effective_length_factor=k)))
        for p in PRELOADS_N for k in (1.0, 0.5)
    }
    hc = HELICOIL
    tau_u = mat.strength_limits.ultimate_tensile_strength_mpa / math.sqrt(3.0)  # von Mises shear ultimate
    capacity = tau_u * hc["shear_area_factor"] * math.pi * hc["d_sti_mm"] * hc["engagement_mm"]
    # conservative: the whole 2.00 kg on the stack bosses, carried by 2 of the 4 bosses
    f_boss = TOTAL_MASS_KG * LOAD_G * 9.80665 / hc["load_sharing_bosses"]
    f_screw = hc["screw_tensile_area_mm2"] * hc["screw_proof_mpa"]
    out = {
        "x_star": geom,
        "overhang_deg": {"upright": member_overhang_angles(th, 0.0), "tilt45_about_y": member_overhang_angles(th, 45.0),
                         "x0_tilt45_about_y": member_overhang_angles(65.75, 45.0), "limit_deg": 45.0},
        "buckling_free_length_mm": {"inclined_strut_free_length": free, "l": length,
                                    "h_over_l": h / length, "two_sin_theta": 2 * math.sin(math.radians(th))},
        "quasi_static_analytic": analytic,
        "quasi_static_fea_15g": (qs := quasi_static_fea(_localization(96))),
        "wall_buckling": wall_buckling(geom, qs, c11),
        "fatigue_stress_ratio": fatigue_stress_ratios(c11),
        "helicoil_m3": {**hc, "tau_ult_mpa": tau_u, "pullout_capacity_n": capacity,
                        "applied_per_boss_n": f_boss, "ms_pullout_ultimate_1.4": capacity / (1.4 * f_boss) - 1,
                        "screw_proof_load_n": f_screw, "strip_to_screw_ratio": capacity / f_screw},
    }
    OUT.write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main()
