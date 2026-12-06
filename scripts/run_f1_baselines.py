"""F7-T02 (G5): x* against five baselines in the same 16x32 chassis FEA and the three supports of C11.

Designs (rails 8.5 mm and frames 3 mm unchanged; only the side panels and, for 6061, the material change):
1. solid_panel_1p6mm: solid AlSi10Mg panels, t_p = 1.6 mm.
2. solid_panel_equal_mass: solid AlSi10Mg panels, t_eq = rho_voxel(x*) 1.6 mm (same structural mass as x*).
3. open_skeleton_no_panels: rails and frames only; panel C = 1e-6 C_s, rho_panel = 1e-9 rho_s (panel local modes
   pushed far above the band, since their wave speed scales with sqrt(1e3)).
4. machined_6061_frame: Al 6061-T6 everywhere (E = 68.9 GPa, nu = 0.33, rho = 2700 kg/m^3), solid panels at t_eq.
5. purpose_designed_x_brace: square X-brace panel (45 deg, no vertical wall), wall thickness calibrated (brentq) so
   that its voxel density equals rho_voxel(x*); C^H from the same RVE solver (96, jitter 0, eps 1e-5).
Each design: random vibration along x and z (payload 1.0 kg, zeta 2 %) and a static 15 g along z with a 2.00 kg
CubeSat (panel axial compression, thin-plate buckling of the solid panels: sigma_cr = 4 pi^2 E / (12 (1 - nu^2))
(t / b)^2, simply supported, b = panel width). Plate bending stiffness ratio vs. the 1.6 mm solid panel from the
plane-stress reduced modulus along z (D ~ Q_zz t^3).
Macro stresses only: wall-level stresses of the cellular panels are in C11.

Output: data/processed/f1_baselines.json (checkpointed per case; rerun resumes).
"""

import json
import logging
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_baselines.json"
AL6061 = {"young_modulus_mpa": 68.9e3, "poisson_ratio": 0.33, "density_kg_m3": 2700.0, "yield_mpa": 276.0, "ultimate_mpa": 310.0}
TOTAL_MASS_KG = 2.00
LOAD_G = 15.0


def x_brace_tensor(rho_target: float, cell_mm: float, n: int = 96) -> dict:
    """C^H (MPa) of the square X-brace panel whose voxel density equals rho_target."""
    from scipy.optimize import brentq

    from src.analysis.bloch_floquet import (
        BlochFloquetAnalyzer,
        build_voxel_rve,
        homogenize_voxel_rve,
        x_brace_indicator,
    )

    def rve(t: float):
        return build_voxel_rve(lambda x, y, z: x_brace_indicator(x, z, cell_mm, t), (cell_mm, cell_mm / n, cell_mm), (n, 1, n))

    t = brentq(lambda t: rve(t).relative_density - rho_target, 0.01, 0.5 * cell_mm, xtol=1e-6)
    r = rve(t)
    c_mat, _ = homogenize_voxel_rve(r, BlochFloquetAnalyzer.ALSI10MG_E_GPA)
    return {"panel_c_matrix_mpa": (c_mat * 1e3).tolist(), "panel_relative_density": r.relative_density,
            "wall_thickness_mm": t, "cell_mm": cell_mm, "theta_deg": 45.0}


def designs() -> dict[str, dict]:
    """Design name -> ChassisModelConfig keyword arguments (panel and material only)."""
    from scripts.run_f1_chassis_studies import x_star, x_star_converged
    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c

    xs = x_star_converged()
    base = ChassisModelConfig()
    c_s = isotropic_c(base.solid_young_modulus_mpa, base.solid_poisson_ratio).tolist()
    t_eq = xs["panel_relative_density"] * base.panel_thickness_mm
    cell = 2.0 * x_star()["length_l_mm"] * math.cos(math.radians(x_star()["theta_deg"]))
    xb = x_brace_tensor(xs["panel_relative_density"], cell)
    return {
        "x_star": xs,
        "solid_panel_1p6mm": {"panel_c_matrix_mpa": c_s, "panel_relative_density": 1.0},
        "solid_panel_equal_mass": {"panel_c_matrix_mpa": c_s, "panel_relative_density": 1.0, "panel_thickness_mm": t_eq},
        "open_skeleton_no_panels": {"panel_c_matrix_mpa": (1e-6 * np.asarray(c_s)).tolist(), "panel_relative_density": 1e-9},
        "machined_6061_frame": {"panel_c_matrix_mpa": isotropic_c(AL6061["young_modulus_mpa"], AL6061["poisson_ratio"]).tolist(),
                                "panel_relative_density": 1.0, "panel_thickness_mm": t_eq,
                                "solid_young_modulus_mpa": AL6061["young_modulus_mpa"], "solid_poisson_ratio": AL6061["poisson_ratio"],
                                "solid_density_kg_m3": AL6061["density_kg_m3"]},
        "purpose_designed_x_brace": {k: xb[k] for k in ("panel_c_matrix_mpa", "panel_relative_density")},
    }, xb


def _run(job: tuple[str, dict]) -> tuple[str, dict]:
    from threadpoolctl import threadpool_limits

    from src.analysis.chassis_fea_interface import ChassisModelConfig
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    key, kw = job
    cfg = ChassisModelConfig(**kw)
    with threadpool_limits(limits=1):
        if key.endswith("|static15g_z"):
            m0 = solve_chassis(cfg, n_modes=1, random_vibration=False).structural_mass_kg
            res = solve_chassis(cfg.model_copy(update={"payload_mass_kg": TOTAL_MASS_KG - m0}), n_modes=6, f_cut_hz=0.0, keep_fields=True)
            szz = [float(LOAD_G * np.abs(s[2]).max()) for r, s in res.fields["static_stress_per_g"].items() if r.startswith("panel")]
            return key, {"payload_mass_kg": TOTAL_MASS_KG - m0, "panel_macro_axial_stress_15g_mpa": max(szz),
                         "static_reaction_check_kg": res.fields["static_reaction_per_unit_accel"] * 1e3,
                         "rigid_body_mass_kg": res.rigid_body_mass_kg}
        res = solve_chassis(cfg)
    return key, {"f1_hz": res.frequencies_hz[0], "frequencies_hz": res.frequencies_hz[:6],
                 "m_structural_kg": res.structural_mass_kg, "payload_grms": res.payload_grms,
                 "transmissibility": res.transmissibility, "max_top_disp_3sigma_mm": res.max_top_disp_3sigma_mm,
                 "sigma_3sigma_vm_mpa": res.peak_3sigma_von_mises_mpa, "critical_region": res.peak_stress_region,
                 "sigma_3sigma_by_region_mpa": res.peak_3sigma_by_region}


def plate_metrics(kw: dict) -> dict:
    """Plane-stress reduced modulus along z, bending-stiffness ratio vs. the 1.6 mm solid panel, thin-plate sigma_cr."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c

    cfg = ChassisModelConfig(**{k: v for k, v in kw.items() if k != "panel_relative_density"})
    s = np.linalg.inv(np.asarray(cfg.panel_c_matrix_mpa))  # RVE axes: y is the panel normal; plane stress sigma_yy = sigma_yz = sigma_xy = 0
    q_zz = 1.0 / s[2, 2]
    c_ref = isotropic_c(ChassisModelConfig().solid_young_modulus_mpa, ChassisModelConfig().solid_poisson_ratio)
    q_ref = 1.0 / np.linalg.inv(c_ref)[2, 2]
    t = cfg.panel_thickness_mm
    b = cfg.width_mm - 2.0 * cfg.rail_side_mm
    out = {"panel_thickness_mm": t, "plane_stress_modulus_z_mpa": float(q_zz),
           "bending_stiffness_ratio_vs_solid_1p6": float(q_zz * t**3 / (q_ref * 1.6**3))}
    if kw.get("panel_relative_density") == 1.0:
        e, nu = cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio
        out["thin_plate_sigma_cr_ss_mpa"] = 4.0 * math.pi**2 * e / (12.0 * (1.0 - nu**2)) * (t / b) ** 2
    return out


def main(workers: int = 3) -> None:
    """Runs (or resumes) every design x support x load case and writes the comparison."""
    from scripts.run_f1_c11_local_stress import SUPPORTS
    from scripts.run_f1_chassis_studies import x_star

    data: dict = json.loads(OUT.read_text()) if OUT.exists() else {}
    done = data.setdefault("cases", {})
    des, xb = designs()
    geom = x_star()
    jobs = {f"{d}|{s}|{a}": {**geom, **kw, "n_div_xy": 16, "n_div_z": 32, "support": s, **extra, "excitation_axis": a}
            for d, kw in des.items() for s, extra in SUPPORTS.items() for a in ("x", "z")}
    jobs |= {f"{d}|{s}|static15g_z": {**geom, **kw, "n_div_xy": 16, "n_div_z": 32, "support": s, **extra, "excitation_axis": "z"}
             for d, kw in des.items() for s, extra in SUPPORTS.items()}
    todo = [(k, kw) for k, kw in jobs.items() if k not in done]
    logger.info("baselines: %d cases to run", len(todo))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for key, r in pool.map(_run, todo):
            done[key] = r
            OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
            logger.info("%s: %s", key, {k: round(v, 4) for k, v in r.items() if isinstance(v, float)})
    plate = {d: plate_metrics(kw) for d, kw in des.items()}
    for d, p in plate.items():
        if "thin_plate_sigma_cr_ss_mpa" in p:
            p["buckling_factor_15g_2p00kg"] = {s: p["thin_plate_sigma_cr_ss_mpa"] / done[f"{d}|{s}|static15g_z"]["panel_macro_axial_stress_15g_mpa"]
                                               for s in SUPPORTS}
    summary = {d: {s: {"f1_hz": done[f"{d}|{s}|z"]["f1_hz"], "m_structural_kg": done[f"{d}|{s}|z"]["m_structural_kg"],
                       "transmissibility_z": done[f"{d}|{s}|z"]["transmissibility"],
                       "sigma_3sigma_max_xz_mpa": max(done[f"{d}|{s}|{a}"]["sigma_3sigma_vm_mpa"] for a in "xz"),
                       "max_top_disp_3sigma_x_mm": done[f"{d}|{s}|x"]["max_top_disp_3sigma_mm"],
                       "f1_ratio_to_x_star": done[f"{d}|{s}|z"]["f1_hz"] / done[f"x_star|{s}|z"]["f1_hz"],
                       "specific_f1_hz_per_kg": done[f"{d}|{s}|z"]["f1_hz"] / done[f"{d}|{s}|z"]["m_structural_kg"]}
                   for s in SUPPORTS} for d in des}
    data.update({"designs": {d: {k: v for k, v in kw.items() if k != "panel_c_matrix_mpa"} for d, kw in des.items()},
                 "x_brace": {k: v for k, v in xb.items() if k != "panel_c_matrix_mpa"}, "al6061_t6": AL6061,
                 "plate": plate, "summary": summary,
                 "note": "payload 1.0 kg for the random cases, 2.00 kg total for the static 15 g; macro stresses only"})
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main()
