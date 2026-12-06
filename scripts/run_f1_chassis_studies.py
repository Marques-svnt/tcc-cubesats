"""F1 chassis studies at x* (plan section 7), full GEVS random vibration per case.

C^H of the panels: F7-T01 converged RVE (X_STAR_CH: 96, jitter seed 0, epsilon 1e-5) for every study but C01.
C01: effect of the panel tensor C^H (production RVE 48 regular sub-grid vs converged jittered RVE) on f1, T, sigma.
C12: chassis mesh convergence (4 in-plane meshes, Richardson) and P2 layers across the 1.6 mm wall.
C08: three excitation axes x guided rails / elastic guides (1e3 N/mm) / clamped feet.
guide (F7-T02, G2): elastic deployer guides, k_guide in {1e2, 1e3, 1e4, 1e5} N/mm, x and z excitation.
damping (F7-T02): modal damping zeta in {0.01, 0.02, 0.05}, guided rails, x and z excitation.
Lateral rail-top excursions (3 sigma) are compared with the unilateral P-POD clearance (nominal and cold soak) of the
Chapter 1 thermal stack-up (scripts/export_springer_brief_artifacts.py::_thermal).

Usage: python -m scripts.run_f1_chassis_studies [c01] [c12] [c08] [guide] [damping]   (default: all; resumable)
Output: data/processed/f1_chassis_studies.json (checkpointed after every case).
"""

import json
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from src.analysis.mesh_convergence import richardson_extrapolation

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_chassis_studies.json"
BASE_GRMS = 14.1  # V14: T = G_rms,payload / 14.1
MESHES_C12 = ((8, 16), (12, 24), (16, 32), (24, 48))
X_STAR_CH = "x_star|96|1e-05"  # F7-T01: panel C^H of x* from the converged RVE (96, jitter seed 0, eps 1e-5)
GUIDE_K_N_PER_MM = (1e2, 1e3, 1e4, 1e5)
DAMPING = (0.01, 0.02, 0.05)


def x_star() -> dict:
    """x* from the T06 validation artifact, as ChassisModelConfig fields."""
    x = json.loads((ROOT / "data" / "processed" / "t06_optimization_validation.json").read_text())["x_star"]
    return {"theta_deg": x["theta_deg"], "thickness_t_mm": x["thickness_t"], "length_l_mm": x["length_l"], "height_h_mm": x["height_h"]}


def rve_tensor(key: str) -> dict:
    """Panel C^H (MPa) and voxel density of x* from the F1 RVE study (key 'x_star|<mesh>|<eps>')."""
    r = json.loads((ROOT / "data" / "processed" / "f1_rve_studies.json").read_text())["solves"][key]
    return {"panel_c_matrix_mpa": (np.asarray(r["c_matrix_gpa"]) * 1e3).tolist(), "panel_relative_density": r["relative_density_voxel"]}


def x_star_converged() -> dict:
    """x* geometry with the F7-T01 converged panel tensor (ChassisModelConfig fields)."""
    return {**x_star(), **rve_tensor(X_STAR_CH)}


def cases(study: str) -> dict[str, dict]:
    """Case name -> ChassisModelConfig keyword arguments (16x32 production mesh unless stated)."""
    base = {**x_star_converged(), "n_div_xy": 16, "n_div_z": 32}
    if study == "c01":
        prod = {**x_star(), "n_div_xy": 16, "n_div_z": 32, "homogenization_mesh": 48,
                "homogenization_jitter_seed": None, "homogenization_void_ratio": 1e-3}
        return {"rve48_regular_production": prod,
                **{f"rve{k.split('|')[1]}_jitter_eps{k.split('|')[2]}": {**prod, **rve_tensor(k)}
                   for k in ("x_star|96|0.001", "x_star|192|0.001", "x_star|96|1e-05")}}
    if study == "c12":
        return {**{f"{a}x{b}": {**base, "n_div_xy": a, "n_div_z": b} for a, b in MESHES_C12},
                **{f"16x32_layers{k}": {**base, "n_through_thickness": k} for k in (2, 3)}}
    if study == "c08":
        return {f"{s}_{a}": {**base, "support": s, "excitation_axis": a, "guide_stiffness_n_per_mm": 1e3}
                for s in ("guided_rails", "elastic_guides", "clamped_feet") for a in "xyz"}
    if study == "guide":
        return {f"k{k:g}_{a}": {**base, "support": "elastic_guides", "guide_stiffness_n_per_mm": k, "excitation_axis": a}
                for k in GUIDE_K_N_PER_MM for a in "xz"}
    if study == "damping":
        return {f"zeta{z:g}_{a}": {**base, "damping_ratio": z, "excitation_axis": a} for z in DAMPING for a in "xz"}
    raise ValueError(f"Unknown study {study!r}")


def _run(job: tuple[str, dict]) -> tuple[str, dict]:
    from threadpoolctl import threadpool_limits

    from src.analysis.chassis_fea_interface import ChassisModelConfig, build_chassis_mesh
    from src.analysis.scikit_fem_chassis_solver import solve_chassis
    from src.analysis.spectral_fatigue_flife import spectral_fatigue_from_psd

    key, kw = job
    cfg = ChassisModelConfig(**kw)
    with threadpool_limits(limits=1):
        res = solve_chassis(cfg)
    fat = spectral_fatigue_from_psd(np.asarray(res.stress_psd_freq_hz), np.asarray(res.stress_psd_mpa2_hz))
    cm = build_chassis_mesh(cfg)
    return key, {
        "config": {k: v for k, v in kw.items() if k != "panel_c_matrix_mpa"},
        "n_tets": int(cm.mesh.t.shape[1]), "n_modes": len(res.frequencies_hz),
        "frequencies_hz": res.frequencies_hz[:12], "f1_hz": res.frequencies_hz[0],
        "effective_mass_fraction_cumulative": float(np.sum(res.effective_mass_fraction_z)),
        "m_structural_kg": res.structural_mass_kg, "panel_relative_density": res.panel_relative_density,
        "payload_grms": res.payload_grms, "transmissibility": res.payload_grms / BASE_GRMS,
        "max_top_disp_3sigma_mm": res.max_top_disp_3sigma_mm,
        "sigma_3sigma_vm_mpa": res.peak_3sigma_von_mises_mpa, "critical_region": res.peak_stress_region,
        "sigma_3sigma_by_region_mpa": res.peak_3sigma_by_region,
        "fatigue_120s": {k: fat[k] for k in ("sigma_rms_mpa", "nu0_hz", "alpha2", "d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg")},
    }


def summarize(done: dict) -> dict:
    """Richardson on the C12 in-plane sequence (n = n_div_xy)."""
    seq = [k for k in (f"{a}x{b}" for a, b in MESHES_C12) if k in done]
    if len(seq) < 3:
        return {}
    n = [done[k]["config"]["n_div_xy"] for k in seq]
    return {q: {"values": [done[k][q] for k in seq], "n_div_xy": n,
                **{f"richardson_{label}": richardson_extrapolation(n[i:i + 3], [done[k][q] for k in seq[i:i + 3]])
                   for label, i in (("coarse3", 0), ("fine3", len(seq) - 3))}}
            for q in ("f1_hz", "payload_grms", "transmissibility", "sigma_3sigma_vm_mpa")}


def clearance_check(done: dict) -> dict:
    """Lateral (x, y) 3-sigma rail-top excursions vs. the unilateral P-POD clearance, nominal and cold soak."""
    from scripts.export_springer_brief_artifacts import _thermal

    th = _thermal()
    gaps = {"nominal": 0.5 * th["gapnom"], "cold_soak": th["unilateral"]}
    lateral = {k: v["max_top_disp_3sigma_mm"] for k, v in done.items()
               if v["config"].get("excitation_axis", "z") in "xy" and "max_top_disp_3sigma_mm" in v}
    return {"unilateral_clearance_mm": gaps,
            "cases": {k: {"max_top_disp_3sigma_mm": d, **{f"ratio_to_{g}": d / c for g, c in gaps.items()},
                          "contact_at_3sigma": {g: bool(d > c) for g, c in gaps.items()}} for k, d in lateral.items()}}


def main(studies: list[str], workers: int = 3) -> None:
    """Runs (or resumes) the requested studies."""
    data: dict = json.loads(OUT.read_text()) if OUT.exists() else {}
    for study in studies:
        done = data.setdefault(study, {"cases": {}})["cases"]
        todo = [(k, kw) for k, kw in cases(study).items() if k not in done]
        logger.info("%s: %d cases to run", study, len(todo))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for key, r in pool.map(_run, todo):
                done[key] = r
                OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
                logger.info("%s/%s: f1=%.2f Hz T=%.4f s3=%.3f MPa (%s)", study, key, r["f1_hz"], r["transmissibility"],
                            r["sigma_3sigma_vm_mpa"], r["critical_region"])
        if study == "c12":
            data[study]["convergence"] = summarize(done)
        if study in ("c08", "guide"):
            data[study]["p_pod_clearance"] = clearance_check(done)
        OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(sys.argv[1:] or ["c01", "c12", "c08", "guide", "damping"])
