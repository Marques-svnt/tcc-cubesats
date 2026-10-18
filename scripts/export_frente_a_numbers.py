"""Exports the FEA-independent engineering numbers cited in the manuscripts (Frente A).

Output: data/processed/frente_a_engineering_checks.json
"""

from dataclasses import asdict
import json
import logging
import math
from pathlib import Path

from src.analysis.bloch_floquet import BlochFloquetAnalyzer
from src.analysis.quasi_static_checks import QuasiStaticLaunchCase, evaluate_quasi_static_launch
from src.core.physics import calculate_steinberg_fatigue_damage

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "frente_a_engineering_checks.json"


def main() -> None:
    """Computes and writes the Frente A numbers."""
    analyzer = BlochFloquetAnalyzer()
    theta, t, l, h = 65.75, 0.613, 10.42, 14.85
    disp = analyzer.compute_dispersion_relation(theta, t, l, h, num_k_samples=30)
    bands = disp.dispersion_bands_hz
    d_total, d_bands = calculate_steinberg_fatigue_damage(f_natural_hz=579.62, peak_3sigma_stress_mpa=166.91)
    data = {
        "canonical_geometry": {"theta_deg": theta, "t_mm": t, "l_mm": l, "h_mm": h},
        "h_over_l": h / l,
        "two_sin_theta": 2.0 * math.sin(math.radians(theta)),
        "depowdering_gap_mm": 2.0 * l * math.cos(math.radians(theta)) - 2.0 * t,
        "noncrossing_h25_homogenization": {
            k: v
            for k, v in analyzer.compute_orthotropic_homogenized_tensor(theta, t, l, 25.0).items()
            if "matrix" not in k
        },
        "dispersion_canonical": {
            "band_min_hz": [min(b) for b in bands],
            "band_max_hz": [max(b) for b in bands],
            "n_complete_gaps": len(disp.bandgaps),
        },
        "quasi_static_15g": {
            f"K_{k}": asdict(evaluate_quasi_static_launch(QuasiStaticLaunchCase(strut_effective_length_factor=k)))
            for k in (1.0, 0.5)
        },
        # Reference load case inherited from the reduced dynamic model (pending TCC-T05)
        "steinberg_reference_case": {"f_hz": 579.62, "sigma_3sigma_mpa": 166.91, "damage_total": d_total, **d_bands},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
