"""Spectral fatigue of an FEA stress PSD (FLife) and Murakami defect tolerance (TCC-T07).

Damage over the exposure T for the Basquin curve N = C S^-k (S = stress amplitude) is computed
from the one-sided von Mises stress PSD G(f) with Dirlik (1985), Tovo-Benasciutti (2005) and the
narrow-band (Rayleigh) model of ``ladisk/FLife``, and with Steinberg's 3-band rule at the
zero-upcrossing rate nu0 = sqrt(m2/m0) and sigma_3sigma = 3 sqrt(m0).
"""

import logging
import math
import sys
from typing import Any

import numpy as np

from src.core.physics import calculate_steinberg_fatigue_damage
from src.core.settings import get_settings

logger = logging.getLogger(__name__)
_FAT = get_settings().alsi10mg.fatigue_properties


def spectral_fatigue_from_psd(
    freqs_hz: np.ndarray,
    stress_psd_mpa2_hz: np.ndarray,
    duration_s: float = 120.0,
    basquin_m: float = _FAT.basquin_exponent_m,
    basquin_c: float = _FAT.basquin_constant_c,
    damage_limit: float = _FAT.steinberg_cumulative_damage_limit,
) -> dict[str, Any]:
    """Fatigue damage of a stress PSD by Dirlik, Tovo-Benasciutti, narrow-band and Steinberg.

    Args:
        freqs_hz: Frequency grid (Hz).
        stress_psd_mpa2_hz: One-sided stress PSD (MPa^2/Hz).
        duration_s: Exposure duration (s); 120 s per axis for GEVS qualification.
        basquin_m: Basquin exponent k.
        basquin_c: Basquin constant C.
        damage_limit: Allowed cumulative damage (0.25, NASA-HDBK-7005).

    Returns:
        Spectral moments, irregularity factor, damages and fatigue margins ``0.25 / D - 1``.
    """
    from unittest.mock import MagicMock

    sys.modules.setdefault("pyvistaqt", MagicMock())  # FLife imports an optional GUI backend
    import FLife

    f = np.asarray(freqs_hz, dtype=float)
    g = np.asarray(stress_psd_mpa2_hz, dtype=float)
    if f.shape != g.shape or np.any(g < 0.0) or duration_s <= 0.0:
        raise ValueError(
            "PSD must be non-negative, on the frequency grid, with a positive duration."
        )
    sd = FLife.SpectralData(input={"PSD": g, "f": f})
    m0, m1 = float(np.trapezoid(g, f)), float(np.trapezoid(f * g, f))
    m2, m4 = float(np.trapezoid(f**2 * g, f)), float(np.trapezoid(f**4 * g, f))
    nu0 = math.sqrt(m2 / m0)

    damages = {
        name: duration_s / float(est(sd).get_life(C=basquin_c, k=basquin_m))
        for name, est in (
            ("dirlik", FLife.Dirlik),
            ("tovo_benasciutti", FLife.TovoBenasciutti),
            ("narrowband", FLife.Narrowband),
        )
    }
    damages["steinberg"], _ = calculate_steinberg_fatigue_damage(
        f_natural_hz=nu0,
        peak_3sigma_stress_mpa=3.0 * math.sqrt(m0),
        duration_seconds=duration_s,
        basquin_m=basquin_m,
        basquin_c=basquin_c,
    )
    out = {
        "m0": m0,
        "m1": m1,
        "m2": m2,
        "m4": m4,
        "sigma_rms_mpa": math.sqrt(m0),
        "nu0_hz": nu0,
        "peak_rate_hz": math.sqrt(m4 / m2),
        "alpha2": m2 / math.sqrt(m0 * m4),
        **{f"d_{k}": float(v) for k, v in damages.items()},
        "ms_fatigue": {k: damage_limit / v - 1.0 for k, v in damages.items()},
    }
    logger.info(
        "Spectral fatigue: sigma_rms=%.3f MPa, alpha2=%.3f, D=%s",
        out["sigma_rms_mpa"],
        out["alpha2"],
        {k: f"{v:.3e}" for k, v in damages.items()},
    )
    return out


def murakami_fatigue_limit_mpa(
    sqrt_area_um: Any, hv: float, stress_ratio: float = -1.0, coeff: float = 1.43
) -> Any:
    """Murakami fatigue limit sigma_w = c (HV + 120) / sqrt(area)^(1/6) ((1 - R) / 2)^0.226.

    Args:
        sqrt_area_um: Defect size sqrt(area) in micrometres (scalar or array).
        hv: Vickers hardness of the matrix.
        stress_ratio: Load ratio R (-1 for fully reversed random vibration).
        coeff: 1.43 for surface defects, 1.56 for internal defects.

    Returns:
        Fatigue limit in MPa.
    """
    return (
        coeff
        * (hv + 120.0)
        / np.power(sqrt_area_um, 1.0 / 6.0)
        * ((1.0 - stress_ratio) / 2.0) ** 0.226
    )


def murakami_critical_defect_um(
    stress_amplitude_mpa: float,
    hv: float,
    stress_ratio: float = -1.0,
    coeff: float = 1.43,
) -> float:
    """Largest defect sqrt(area) (um) whose Murakami fatigue limit still equals the applied amplitude.

    Raises:
        ValueError: If ``stress_amplitude_mpa`` is non-positive.

    Note:
        Murakami's empirical relation is physically calibrated for typical additive-manufacturing
        defects (tens to hundreds of micrometres). At very low stress amplitudes, the 6th-power
        inversion diverges to unphysically large values (e.g. > 1e6 um, larger than the structure);
        callers should treat values well above the wall thickness as "non-critical / no defect
        threshold within the physical geometry" (see TCC-09).
    """
    if stress_amplitude_mpa <= 0.0:
        raise ValueError(
            f"stress_amplitude_mpa must be strictly positive, got {stress_amplitude_mpa}"
        )
    critical_um = float(
        (coeff * (hv + 120.0) * ((1.0 - stress_ratio) / 2.0) ** 0.226 / stress_amplitude_mpa) ** 6
    )
    if critical_um > 1.0e6:
        logger.debug(
            "Murakami critical defect (%.2e um) at stress_amplitude=%.3f MPa exceeds 1 m; "
            "outside physical defect-tolerance regime.",
            critical_um,
            stress_amplitude_mpa,
        )
    return critical_um
