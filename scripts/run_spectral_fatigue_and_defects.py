"""TCC-T07: spectral fatigue of the FEA stress PSD at x* and Murakami defect tolerance.

Output: data/processed/spectral_fatigue_and_murakami_results.json
"""

import json
import logging
from pathlib import Path

import numpy as np

from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd
from src.analysis.scikit_fem_chassis_solver import solve_chassis
from src.analysis.spectral_fatigue_flife import (
    murakami_critical_defect_um,
    murakami_fatigue_limit_mpa,
    spectral_fatigue_from_psd,
)

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
# Nominal 115 HV0.3 (orchestrator decision, Kempen et al. 2012; Read et al. 2015) with the 100-125 HV bracket
HV_ASSUMED = (100.0, 115.0, 125.0)
DEFECTS_UM = [20.0, 50.0, 100.0]


def main() -> None:
    """Runs the 16x32 FEA at the T06 x*, the four fatigue methods and the Murakami assessment."""
    x = json.loads((ROOT / "data" / "processed" / "t06_optimization_validation.json").read_text())["x_star"]
    cfg = ChassisModelConfig(theta_deg=x["theta_deg"], thickness_t_mm=x["thickness_t"], length_l_mm=x["length_l"],
                             height_h_mm=x["height_h"], n_div_xy=16, n_div_z=32)
    res = solve_chassis(cfg)
    fat = spectral_fatigue_from_psd(np.asarray(res.stress_psd_freq_hz), np.asarray(res.stress_psd_mpa2_hz))
    s3 = res.peak_3sigma_von_mises_mpa
    murakami = {
        f"HV{int(hv)}": {
            "fatigue_limit_mpa": {f"{d:g}um": float(murakami_fatigue_limit_mpa(d, hv)) for d in DEFECTS_UM},
            "critical_sqrt_area_um_at_3sigma": murakami_critical_defect_um(s3, hv),
        }
        for hv in HV_ASSUMED
    }
    out = {
        "x_star": x,
        "fea": {"f1_hz": res.frequencies_hz[0], "sigma_3sigma_vm_mpa": s3, "critical_region": res.peak_stress_region,
                "payload_grms": res.payload_grms, "transmissibility": res.transmissibility},
        "spectral_fatigue_120s": fat,
        "murakami": {"stress_ratio": -1.0, "coefficient": 1.43, "hv_assumed": list(HV_ASSUMED), **murakami},
        "psd": {"freq_hz": res.stress_psd_freq_hz, "payload_g2_hz": res.payload_psd_g2_hz,
                "base_g2_hz": np.asarray(evaluate_nasa_gevs_psd(np.asarray(res.stress_psd_freq_hz))).tolist(),
                "stress_vm_mpa2_hz": res.stress_psd_mpa2_hz},
        "note": "Stresses are homogenized (macro) von Mises stresses; strut-level stresses need RVE localization.",
    }
    path = ROOT / "data" / "processed" / "spectral_fatigue_and_murakami_results.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s", path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
