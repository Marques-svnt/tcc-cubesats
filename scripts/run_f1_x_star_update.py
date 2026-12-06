"""FUV v3.0 (F7-T03): x* re-evaluated with the F7-T01 converged panel tensor C^H (RVE 96, jitter seed 0, eps 1e-5).

Same chassis model as T06/T07 (16x32 P2, guided rails, z axis, zeta 2%), spectral fatigue (4 methods),
Murakami, a Code_Aster modal check run with the same C^H, and the error of the current production surrogate
(models/surrogate_ensemble, retrained on the converged DoE) at x*. History: x_star_fuv_v21.json (RVE 192,
eps 1e-3), t06_optimization_validation.json and spectral_fatigue_and_murakami_results.json (FUV v2, RVE 48).

Output: data/processed/x_star_fuv_v30.json (Code_Aster run in data/code_aster/f7_x_star_rve96)
"""

import json
import logging
from pathlib import Path

import numpy as np

from scripts.run_f1_chassis_studies import BASE_GRMS, X_STAR_CH, x_star_converged
from scripts.run_spectral_fatigue_and_defects import DEFECTS_UM, HV_ASSUMED
from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd
from src.analysis.scikit_fem_chassis_solver import solve_chassis
from src.analysis.spectral_fatigue_flife import (
    murakami_critical_defect_um,
    murakami_fatigue_limit_mpa,
    spectral_fatigue_from_psd,
)

logger = logging.getLogger(__name__)
P = Path(__file__).resolve().parent.parent / "data" / "processed"


def main() -> None:
    """Writes the FUV v3.0 x* artifact."""
    import torch

    from src.agents.specialists import get_surrogate_artifacts
    from src.analysis.code_aster_runner import run_chassis_modal_aster
    from src.core.geometry import calculate_relative_density

    cfg = ChassisModelConfig(**x_star_converged(), n_div_xy=16, n_div_z=32)
    res = solve_chassis(cfg)
    fat = spectral_fatigue_from_psd(np.asarray(res.stress_psd_freq_hz), np.asarray(res.stress_psd_mpa2_hz))
    s3 = res.peak_3sigma_von_mises_mpa
    val = json.loads((P / "t06_optimization_validation.json").read_text())
    f_aster = run_chassis_modal_aster(cfg, n_modes=12, workdir=P.parent / "code_aster" / "f7_x_star_rve96")
    fea = {"relative_density_voxel": res.panel_relative_density, "m_structural_kg": res.structural_mass_kg,
           "first_natural_freq_hz": res.frequencies_hz[0], "frequencies_hz": res.frequencies_hz[:12],
           "peak_3sigma_stress_mpa": s3, "critical_region": res.peak_stress_region,
           "payload_grms": res.payload_grms, "transmissibility_ratio": res.payload_grms / BASE_GRMS}
    g = val["x_star"]
    row = [g["theta_deg"], g["thickness_t"], g["length_l"], g["height_h"],
           calculate_relative_density(g["theta_deg"], g["thickness_t"], g["length_l"], g["height_h"])]
    ens, sc = get_surrogate_artifacts()
    with torch.no_grad():
        mu = sc.inverse_transform_y(ens(torch.tensor([row], dtype=torch.float32)).numpy())[0]
    pred = dict(zip(("first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms"), map(float, mu), strict=True))
    out = {
        "x_star": val["x_star"], "panel_c_h": f"data/processed/f1_rve_studies.json solves[{X_STAR_CH}]",
        "chassis": "16x32 P2, guided rails, z axis, zeta 2%", "fea": fea,
        "code_aster_frequencies_hz": f_aster, "code_aster_f1_hz": f_aster[0],
        "code_aster_max_rel_diff_first12": max(abs(a - b) / b for a, b in zip(f_aster, res.frequencies_hz[:12], strict=True)),
        "surrogate_prediction": pred, "surrogate": "models/surrogate_ensemble (10 seeds, converged DoE)",
        "surrogate_relative_error": {k: (v - fea[k]) / fea[k] for k, v in pred.items()},
        "spectral_fatigue_120s": fat,
        "psd": {"freq_hz": res.stress_psd_freq_hz, "payload_g2_hz": res.payload_psd_g2_hz,
                "base_g2_hz": np.asarray(evaluate_nasa_gevs_psd(np.asarray(res.stress_psd_freq_hz))).tolist(),
                "stress_vm_mpa2_hz": res.stress_psd_mpa2_hz},
        "murakami": {"stress_ratio": -1.0, "coefficient": 1.43, "hv_assumed": list(HV_ASSUMED), **{
            f"HV{int(hv)}": {"fatigue_limit_mpa": {f"{d:g}um": float(murakami_fatigue_limit_mpa(d, hv)) for d in DEFECTS_UM},
                             "critical_sqrt_area_um_at_3sigma": murakami_critical_defect_um(s3, hv)} for hv in HV_ASSUMED}},
    }
    (P / "x_star_fuv_v30.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("x* FUV v3.0: f1=%.2f Hz, m=%.4f kg, T=%.4f, s3=%.3f MPa", fea["first_natural_freq_hz"],
                fea["m_structural_kg"], fea["transmissibility_ratio"], s3)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
