"""C11: strut-level stresses in the panels of x* (V10) for every support and payload case (F7-T02: G2, M1, M5).

Combinations: support in {guided_rails, elastic_guides (k_guide = 1e3 N/mm), clamped_feet} x payload case in
{nominal 1.0 kg, CubeSat total 2.00 kg (payload = 2.00 kg - structure, CalPoly CDS limit, as in the 15 g case)}
x excitation axis {x, y, z}; 16x32 chassis, F7-T01 converged panel C^H, zeta 2 %.
(a) Bound: Sigma_panel / rho * K_t (K_t = 5) on the max panel macro stress Sigma (3 sigma von Mises).
(b) RVE localization: local stress C_s A_v E in solid voxels (phi >= 0.5) of the jittered x* RVE (96, 192),
    max and 99th percentile over voxels.
(c) Mean axial stress of each wall family (vertical, two inclined) per panel element, 3 sigma: buckling demand.
Fatigue (120 s/axis) with the local stress PSD at the critical (panel element, voxel) and with the macro panel PSD
scaled by (K_t / rho)^2.

Output: data/processed/f1_c11_local_stress.json
"""

import json
import logging
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_c11_local_stress.json"
KT = 5.0
RVE_MESHES = (96, 192)
G0 = 9806.65
SUPPORTS = {"guided_rails": {}, "elastic_guides": {"guide_stiffness_n_per_mm": 1e3}, "clamped_feet": {}}
TOTAL_MASS_KG = 2.00  # CalPoly CDS Rev. 14.1 1U limit, same as the 15 g quasi-static case (C21)
FAMILIES = ("vertical_wall", "inclined_upper", "inclined_lower")


def _localization(n: int) -> dict:
    """Strain localization A_v (solid voxels), wall family and voxel density of the x* RVE on n elements."""
    from scripts.run_f1_chassis_studies import x_star
    from src.analysis.bloch_floquet import (
        BlochFloquetAnalyzer,
        reentrant_wall_family,
        strain_localization,
    )

    x = x_star()
    rve = BlochFloquetAnalyzer.build_reentrant_rve(x["theta_deg"], x["thickness_t_mm"], x["length_l_mm"], x["height_h_mm"], n)
    solid = rve.phi >= 0.5
    cx, _, cz = rve.mesh.p[:, rve.mesh.t].mean(axis=1)
    family = reentrant_wall_family(cx, cz, x["theta_deg"], x["length_l_mm"], x["height_h_mm"])[solid]
    return {"a": strain_localization(rve, 68.0)[solid], "family": family, "rho_voxel": rve.relative_density,
            "n_solid": int(solid.sum())}


def _case(job: tuple[str, dict, dict]) -> tuple[str, dict]:
    from threadpoolctl import threadpool_limits

    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c
    from src.analysis.scikit_fem_chassis_solver import _VM_Q, solve_chassis
    from src.analysis.spectral_fatigue_flife import spectral_fatigue_from_psd
    from src.analysis.strut_localization import family_axial_forms, local_vm_forms, max_local_msq

    key, kw, locs = job
    cfg = ChassisModelConfig(**kw)
    with threadpool_limits(limits=1):
        res = solve_chassis(cfg, keep_fields=True)
    fl = res.fields
    c_s, c_h = isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio), fl["c_panel_rve_axes"]
    h, f, psd = fl["h"], fl["freq_hz"], fl["base_psd_g2_hz"]
    rho = res.panel_relative_density

    def psd_of(s_modal: np.ndarray) -> np.ndarray:  # (modes, 6) stress per modal coordinate -> vm PSD
        s_f = s_modal.T @ h * G0
        return np.real(np.einsum("af,ab,bf->f", s_f.conj(), _VM_Q, s_f)) * psd

    # (a) macro panel stress and the K_t / rho bound
    m_h = c_h.T @ _VM_Q @ c_h
    msq_m, reg_m, e_m = -1.0, "", -1
    for reg, cov in fl["panel_strain_cov"].items():
        msq = np.einsum("ab,eba->e", m_h, cov)
        if msq.max() > msq_m:
            msq_m, reg_m, e_m = float(msq.max()), reg, int(np.argmax(msq))
    sigma_panel = 3.0 * np.sqrt(msq_m)
    fat_bound = spectral_fatigue_from_psd(f, psd_of(fl["panel_strain_modal"][reg_m][:, :, e_m] @ c_h.T) * (KT / rho) ** 2)
    out = {"config": {k: v for k, v in kw.items() if k != "panel_c_matrix_mpa"},
           "f1_hz": res.frequencies_hz[0], "panel_relative_density_chassis": rho,
           "m_structural_kg": res.structural_mass_kg, "rigid_body_mass_kg": res.rigid_body_mass_kg,
           "payload_grms": res.payload_grms, "max_top_disp_3sigma_mm": res.max_top_disp_3sigma_mm,
           "sigma_3sigma_by_region_mpa": res.peak_3sigma_by_region, "macro_critical_region": res.peak_stress_region,
           "panel_macro_sigma_3sigma_mpa": float(sigma_panel), "panel_macro_critical_region": reg_m,
           "bound_kt_over_rho_sigma_3sigma_mpa": float(sigma_panel * KT / rho),
           "fatigue_bound_120s": {k: fat_bound[k] for k in ("sigma_rms_mpa", "d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg")},
           "rve_localization": {}}
    # (b) RVE localization and (c) mean axial wall stress per family
    for n, loc in locs.items():
        forms = local_vm_forms(loc["a"], c_s)
        best = max((max_local_msq(fl["panel_strain_cov"][reg], forms) + (reg,) for reg in fl["panel_strain_cov"]), key=lambda t: t[0])
        msq, e, v, reg = best
        s_modal = np.einsum("ab,bc,ic->ia", c_s, loc["a"][v], fl["panel_strain_modal"][reg][:, :, e])
        fat = spectral_fatigue_from_psd(f, psd_of(s_modal))
        # voxel peaks at staircase corners grow with refinement: also report the 99th percentile over voxels
        per_voxel = np.max(fl["panel_strain_cov"][reg].transpose(0, 2, 1).reshape(-1, 36)[e:e + 1] @ forms.reshape(len(forms), 36).T, axis=0)
        w = family_axial_forms(loc["a"], c_s, loc["family"], cfg.theta_deg)
        axial = {fam: float(3.0 * np.sqrt(max(np.einsum("a,eab,b->e", w[k], cov, w[k]).max() for cov in fl["panel_strain_cov"].values())))
                 for k, fam in enumerate(FAMILIES)}
        out["rve_localization"][str(n)] = {
            "local_sigma_3sigma_mpa": float(3.0 * np.sqrt(msq)), "region": reg,
            "local_sigma_3sigma_p99_voxels_mpa": float(3.0 * np.sqrt(np.percentile(per_voxel, 99))),
            "localization_factor_vs_panel_macro": float(3.0 * np.sqrt(msq) / sigma_panel),
            "wall_mean_axial_sigma_3sigma_mpa": axial,
            "fatigue_120s": {k: fat[k] for k in ("sigma_rms_mpa", "nu0_hz", "alpha2", "d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg")},
        }
    logger.info("C11 %s: Sigma_panel=%.3f MPa, bound=%.2f MPa, local=%s, governing region %s", key, sigma_panel,
                sigma_panel * KT / rho, {k: round(v["local_sigma_3sigma_mpa"], 2) for k, v in out["rve_localization"].items()},
                res.peak_stress_region)
    return key, out


def combinations(m_struct_kg: float) -> dict[str, dict]:
    """Case key 'support|payload_case|axis' -> ChassisModelConfig keyword arguments."""
    from scripts.run_f1_chassis_studies import x_star_converged

    masses = {"payload_1p0kg": 1.0, "total_2p00kg": TOTAL_MASS_KG - m_struct_kg}
    return {f"{s}|{m}|{a}": {**x_star_converged(), "n_div_xy": 16, "n_div_z": 32, "support": s, **extra,
                             "payload_mass_kg": mp, "excitation_axis": a}
            for s, extra in SUPPORTS.items() for m, mp in masses.items() for a in "xyz"}


def structural_mass_kg() -> float:
    """Structural mass of x* (16x32 chassis, converged panel tensor)."""
    from scripts.run_f1_chassis_studies import x_star_converged
    from src.analysis.chassis_fea_interface import ChassisModelConfig
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    return solve_chassis(ChassisModelConfig(**x_star_converged(), n_div_xy=16, n_div_z=32), n_modes=1,
                         random_vibration=False).structural_mass_kg


def main(workers: int = 3) -> None:
    """Runs the localization of the x* RVE and the 18 chassis responses."""
    locs = {str(n): _localization(n) for n in RVE_MESHES}
    m_struct = structural_mass_kg()
    combos = combinations(m_struct)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cases = dict(pool.map(_case, [(k, kw, locs) for k, kw in combos.items()]))
    governing = {}
    for s in SUPPORTS:
        for m in ("payload_1p0kg", "total_2p00kg"):
            group = {k: v for k, v in cases.items() if k.startswith(f"{s}|{m}|")}
            macro = max(group, key=lambda k: max(group[k]["sigma_3sigma_by_region_mpa"].values()))
            local = max(group, key=lambda k: max(group[k]["rve_localization"][str(n)]["local_sigma_3sigma_mpa"] for n in RVE_MESHES))
            governing[f"{s}|{m}"] = {
                "macro_case": macro, "macro_region": group[macro]["macro_critical_region"],
                "macro_sigma_3sigma_mpa": max(group[macro]["sigma_3sigma_by_region_mpa"].values()),
                "bound_kt_over_rho_sigma_3sigma_mpa": max(v["bound_kt_over_rho_sigma_3sigma_mpa"] for v in group.values()),
                "local_case": local,
                "max_local_rve_sigma_3sigma_mpa": max(v["rve_localization"][str(n)]["local_sigma_3sigma_mpa"] for v in group.values() for n in RVE_MESHES),
                "max_local_rve_p99_sigma_3sigma_mpa": max(v["rve_localization"][str(n)]["local_sigma_3sigma_p99_voxels_mpa"] for v in group.values() for n in RVE_MESHES),
                "wall_mean_axial_sigma_3sigma_mpa": {fam: max(v["rve_localization"][str(n)]["wall_mean_axial_sigma_3sigma_mpa"][fam]
                                                              for v in group.values() for n in RVE_MESHES) for fam in FAMILIES},
            }
    out = {"kt": KT, "rve_meshes": list(RVE_MESHES), "rve_voxel_sampling": "stratified jitter, seed 0, epsilon 1e-5",
           "rve_solid_voxels": {n: {"n": v["n_solid"], "rho_voxel": v["rho_voxel"],
                                    "per_family": {fam: int((v["family"] == k).sum()) for k, fam in enumerate(FAMILIES)}}
                                for n, v in locs.items()},
           "chassis": "16x32 P2, F7-T01 converged C^H (RVE 96, jitter 0, eps 1e-5), zeta 2%",
           "structural_mass_kg": m_struct, "total_mass_case_kg": TOTAL_MASS_KG,
           "cases": cases, "governing": governing}
    gov = max(cases.values(), key=lambda r: r["bound_kt_over_rho_sigma_3sigma_mpa"])
    out["governing_all"] = {"bound_sigma_3sigma_mpa": gov["bound_kt_over_rho_sigma_3sigma_mpa"],
                            "max_local_rve_sigma_3sigma_mpa": max(g["max_local_rve_sigma_3sigma_mpa"] for g in governing.values())}
    OUT.write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main()
