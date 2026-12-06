"""Sensitivity of the wall fatigue margin to the 1e7-cycle endurance limit and to the ultimate strength in Marin's factor.

MS = limit / sigma_3sigma - 1 is linear in the limit, so the stresses of the C21 memorial are reused: no new FEA round.
The 75 MPa base value, sigma_u of the material config (EOS as-manufactured, vertical) and the base margins of ``f1_c21_memorial.json`` are not changed.
Every input below is a source value; derived values are computed here, never typed.
"""

import json
import logging
from pathlib import Path

from src.analysis.spectral_fatigue_flife import murakami_fatigue_limit_mpa
from src.core.settings import get_settings

logger = logging.getLogger(__name__)

P = Path(__file__).resolve().parent.parent / "data" / "processed"
STRAUSS = ("L. Strauss, G. Loewisch, Prediction of fatigue lifetime and fatigue limit of aluminum parts produced by PBF-LB/M using a "
           "statistical defect distribution, Prog. Addit. Manuf. 9 (2024) 1299-1308, doi:10.1007/s40964-024-00577-1")
EOS = "EOS GmbH, EOS Aluminium AlSi10Mg, Material Data Sheet, status 01/2022, section EOS M 290 | 30 um"
# Source inputs (machined, vertically built, as-built microstructure, R = -1, 1e7 cycles unless noted)
INPUTS = {
    "strauss_nominal_amplitude_mpa": (115.0, STRAUSS + "; Sect. 4.1, tension-compression R = -1, includes +44 MPa residual stress as mean stress"),
    "strauss_equivalent_10pct_mpa": (116.9, STRAUSS + "; Table 3, experimental equivalent fatigue limit at 10 % crack probability"),
    "strauss_equivalent_50pct_mpa": (136.3, STRAUSS + "; Table 3, experimental equivalent fatigue limit at 50 % crack probability"),
    "strauss_haigh_m": (0.4872, STRAUSS + "; Sect. 4.1, mean-stress sensitivity"),
    "strauss_residual_stress_mpa": (44.0, STRAUSS + "; Sect. 3, surface residual stress in the build direction"),
    "eos_density_min_g_cm3": (2.67, EOS + "; density, minimum average (34 samples), as manufactured"),
    "eos_sr_yield_mpa": (200.0, EOS + "; typical properties after the recommended stress relief (90 min at 270 C): YS 200 MPa"),
    "eos_sr_uts_mpa": (310.0, EOS + "; typical properties after the recommended stress relief (90 min at 270 C): TS 310 MPa"),
    "eos_typical_lower_limit_mpa": (110.0, EOS + "; typical lower limit of fatigue strength, as manufactured, machined, HCF ASTM E466-15, 20 million cycles"),
}
SIGMA_U_MPA = {  # EOS M 290 | 30 um alternatives to the design value (as manufactured, vertical = 460): T6 vertical, as manufactured horizontal
    "eos_t6_vertical": 310.0, "eos_as_manufactured_horizontal": 450.0,
}
STRESSES = ("wall_bound_kt5_over_rho", "wall_rve_localization_max")


def main() -> None:
    """Writes ``f1_fatigue_limit_sensitivity.json`` from the stresses stored in the C21 memorial."""
    c21 = json.loads((P / "f1_c21_memorial.json").read_text(encoding="utf-8"))["fatigue_stress_ratio"]
    k_a, (a, b) = c21["k_a"], c21["marin_as_forged_a_b"]
    base = c21["limits_mpa"]["endurance_1e7_machined"]
    val = {k: v[0] for k, v in INPUTS.items()}
    # Haigh (Strauss Eq. 5) with sigma_m = 0: nominal amplitude = equivalent amplitude - m * sigma_r
    nominal_10pct = val["strauss_equivalent_10pct_mpa"] - val["strauss_haigh_m"] * val["strauss_residual_stress_mpa"]
    limits = {"design_75": base, "alt_strauss_10pct_nominal": nominal_10pct, "alt_eos_110": val["eos_typical_lower_limit_mpa"],
              "alt_strauss_nominal_115": val["strauss_nominal_amplitude_mpa"], "alt_strauss_10pct_equivalent": val["strauss_equivalent_10pct_mpa"],
              "alt_strauss_50pct_equivalent": val["strauss_equivalent_50pct_mpa"]}
    out = {"inputs": {k: {"value": v, "source": s} for k, (v, s) in INPUTS.items()},
           "derived": {"strauss_10pct_nominal_mpa": {"value": nominal_10pct, "formula": "equivalent_10pct - m * residual_stress (Strauss Eq. 5, sigma_m = 0); computed here"}},
           "k_a": k_a, "marin_a_b": [a, b], "machined_limits_mpa": limits, "as_built_limits_mpa": {n: k_a * v for n, v in limits.items()},
           "murakami_HV100_sqrt_area": {f"{d:g}um": float(murakami_fatigue_limit_mpa(d, 100.0)) for d in (100.0, 129.0)},
           "cases": {}, "sigma_u_sensitivity": {}}
    mat_su = {"design": get_settings().alsi10mg.strength_limits.ultimate_tensile_strength_mpa, **SIGMA_U_MPA}
    for case, d in c21["cases"].items():
        out["cases"][case] = {
            s: {n: {"machined": v / d["sigma_3sigma_mpa"][s] - 1.0, "as_built_marin": k_a * v / d["sigma_3sigma_mpa"][s] - 1.0}
                for n, v in limits.items()}
            for s in STRESSES
        }
        out["sigma_u_sensitivity"][case] = {
            n: {"k_a": a * su**b, "se_as_built_mpa": a * su**b * base,
                "ms_wall_bound": a * su**b * base / d["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"] - 1.0}
            for n, su in mat_su.items()}
    out["sigma_u_mpa"] = mat_su
    # Wall margin if the part keeps the EOS stress-relieved strengths instead of the as-manufactured ones (same stresses, same factors)
    c15 = json.loads((P / "f1_c15_margins.json").read_text(encoding="utf-8"))
    fy, fu = c15["fs_sets_yield_ultimate"]["gsfc_std_7000b_analysis_only_no_test"]
    sy, su = val["eos_sr_yield_mpa"], val["eos_sr_uts_mpa"]
    out["stress_relieved_scenario"] = {
        "sigma_y_mpa": sy, "sigma_u_mpa": su,
        "ms_wall_bound": {c: min(sy / (fy * d["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"]), su / (fu * d["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"])) - 1.0
                          for c, d in c15["combinations"].items()}}
    (P / "f1_fatigue_limit_sensitivity.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote f1_fatigue_limit_sensitivity.json")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
