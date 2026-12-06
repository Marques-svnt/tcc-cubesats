"""F7 revision (hypothesis 2): thickness of the solid AlSi10Mg side panel that matches the first frequency of x*.

For each support (guided rails, clamped feet) the panel thickness t_p of the solid-panel chassis is found by
root-finding (brentq) so that f1 equals the f1 of x* (same 16x32 chassis model, rails and frames unchanged).
Reports t_p, the structural mass and the mass ratio to x*. Clamped feet is the meaningful stiffness metric:
the guided-rail f1 of x* is a panel plate mode with an effective mass of ~1e-5 of the total.
Output: data/processed/f1_equivalent_solid_panel.json.
Usage: python -m scripts.run_f1_equivalent_solid_panel
"""

import json
import logging
from pathlib import Path

from scipy.optimize import brentq

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_equivalent_solid_panel.json"
T_BRACKET_MM = (0.2, 1.6)  # from below the equal-mass sheet (0.354 mm) up to the 1.6 mm reference panel


def main() -> dict:
    """Solves the matching thickness for the guided and the clamped support and writes the JSON."""
    from scripts.run_f1_baselines import _run
    from scripts.run_f1_c11_local_stress import SUPPORTS
    from scripts.run_f1_chassis_studies import x_star
    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c

    base = json.loads((ROOT / "data" / "processed" / "f1_baselines.json").read_text())["cases"]
    c_s = isotropic_c(ChassisModelConfig().solid_young_modulus_mpa, ChassisModelConfig().solid_poisson_ratio).tolist()
    out: dict = {"bracket_mm": T_BRACKET_MM, "supports": {}}
    for support in ("guided_rails", "clamped_feet"):
        target = base[f"x_star|{support}|z"]["f1_hz"]
        m_star = base[f"x_star|{support}|z"]["m_structural_kg"]
        cache: dict[float, dict] = {}

        def solve(t: float, support: str = support, cache: dict[float, dict] = cache) -> dict:
            kw = {**x_star(), "panel_c_matrix_mpa": c_s, "panel_relative_density": 1.0, "panel_thickness_mm": t,
                  "n_div_xy": 16, "n_div_z": 32, "support": support, **SUPPORTS[support], "excitation_axis": "z"}
            return cache.setdefault(t, _run((f"solid|{support}|z", kw))[1])

        t_eq = brentq(lambda t, target=target: solve(t)["f1_hz"] - target, *T_BRACKET_MM, xtol=1e-3)
        r = solve(t_eq)
        out["supports"][support] = {"target_f1_hz": target, "t_equivalent_mm": t_eq, "f1_hz": r["f1_hz"],
                                    "m_structural_kg": r["m_structural_kg"], "m_x_star_kg": m_star,
                                    "mass_ratio_to_x_star": r["m_structural_kg"] / m_star}
        logger.info("%s: %s", support, out["supports"][support])
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main()
