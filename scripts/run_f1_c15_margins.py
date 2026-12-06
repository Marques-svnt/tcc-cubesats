"""C15: margins of safety of x* under the verified factor-of-safety sets (V07), macro and strut-level stresses,
for each support (guided rails, elastic guides 1e3 N/mm, clamped feet) and payload case (1.0 kg, 2.00 kg total) of C11.

Sources read from the standards themselves (F1, 2026-10-18):
- NASA-STD-5001B w/Change 3 (2022-10-24), Table 1 (metallic): prototype 1.4 ult / 1.0 yield; protoflight 1.4 / 1.25.
  Section 4.1.2.3 [FSR 15-16]: the "no-test" option needs project-specific factors approved by the Technical
  Authority; the standard gives no numerical no-test factors. No additive-manufacturing factor is given.
- GSFC-STD-7000B (2021-04-28), Table 2.2-3: random/acoustic metallic yield 1.6, ultimate 1.8 (applied to the
  3-sigma peak, note 4; note 5: assumes qualification = acceptance + 3 dB); note 3: if qualified by analysis only,
  2.0 on yield and 2.6 on ultimate.
The random-vibration stresses here are at the qualification level (14.1 Grms), which is conservative w.r.t. note 5.

Output: data/processed/f1_c15_margins.json
"""

import json
import logging
from pathlib import Path

from src.core.settings import get_settings

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
FS_SETS = {
    "nasa_std_5001b_protoflight": (1.25, 1.4),
    "nasa_std_5001b_prototype": (1.0, 1.4),
    "gsfc_std_7000b_random_test_verified": (1.6, 1.8),
    "gsfc_std_7000b_analysis_only_no_test": (2.0, 2.6),
}


def main() -> None:
    """Margins MS = sigma_allow / (FS sigma) - 1 per support x payload case (F7-T02), every stress level and FS set."""
    s = get_settings().alsi10mg.strength_limits
    c11 = json.loads((P / "f1_c11_local_stress.json").read_text())

    def ms(sig: float) -> dict:
        return {fs: {"ms_yield": s.yield_strength_mpa / (fy * sig) - 1, "ms_ultimate": s.ultimate_tensile_strength_mpa / (fu * sig) - 1}
                for fs, (fy, fu) in FS_SETS.items()}

    combos = {}
    for key, g in c11["governing"].items():
        stresses = {"macro_rails_frames_panels": g["macro_sigma_3sigma_mpa"],
                    "wall_bound_kt5_over_rho": g["bound_kt_over_rho_sigma_3sigma_mpa"],
                    "wall_rve_localization_max": g["max_local_rve_sigma_3sigma_mpa"],
                    "wall_rve_localization_p99": g["max_local_rve_p99_sigma_3sigma_mpa"]}
        margins = {name: ms(sig) for name, sig in stresses.items()}
        wall = {k: v for k, v in margins.items() if k.startswith("wall_")}
        combos[key] = {"macro_governing_case": g["macro_case"], "macro_governing_region": g["macro_region"],
                       "sigma_3sigma_mpa": stresses, "margins": margins,
                       "governing_stress": max(stresses, key=stresses.get),
                       "min_wall_margin": min(m for d in wall.values() for v in d.values() for m in v.values()),
                       "min_wall_margin_analysis_only_yield": min(d["gsfc_std_7000b_analysis_only_no_test"]["ms_yield"] for d in wall.values())}
    out = {"yield_mpa": s.yield_strength_mpa, "ultimate_mpa": s.ultimate_tensile_strength_mpa,
           "fs_sets_yield_ultimate": FS_SETS, "combinations": combos,
           "min_margin_all": min(c["min_wall_margin"] for c in combos.values()),
           "min_margin_case": min(combos, key=lambda k: combos[k]["min_wall_margin"]),
           # design supports only (clamped feet = boundary-condition sensitivity, as before F7-T02)
           "min_margin_design_case": min(c["min_wall_margin"] for k, c in combos.items() if not k.startswith("clamped_feet"))}
    (P / "f1_c15_margins.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("C15: min wall-level margin %.2f (%s)", out["min_margin_all"], out["min_margin_case"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
