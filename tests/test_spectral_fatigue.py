"""Tests for FEA-based spectral fatigue (FLife) and Murakami defect tolerance (TCC-T07)."""

import math

import numpy as np
import pytest

from src.analysis.spectral_fatigue_flife import (
    murakami_critical_defect_um,
    murakami_fatigue_limit_mpa,
    spectral_fatigue_from_psd,
)


def test_von_mises_psd_integrates_to_solver_rms() -> None:
    """Invariant: int G_vm df equals the mean-square von Mises stress used for sigma_3sigma."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    res = solve_chassis(ChassisModelConfig(n_div_xy=3, n_div_z=6), n_modes=6)
    msq = np.trapezoid(res.stress_psd_mpa2_hz, res.stress_psd_freq_hz)
    assert math.isclose(3.0 * math.sqrt(msq), res.peak_3sigma_von_mises_mpa, rel_tol=1e-3)


def test_narrowband_damage_matches_closed_form() -> None:
    """Narrowband (Rayleigh) damage = nu0 T (sqrt(2) s)^k Gamma(1 + k/2) / C for N = C S^-k."""
    f = np.linspace(95.0, 105.0, 2001)
    psd = np.full_like(f, 25.0 / 10.0)  # sigma_rms = 5 MPa, centred at ~100 Hz
    k, c, dur = 6.8, 1.2e20, 120.0
    res = spectral_fatigue_from_psd(f, psd, duration_s=dur, basquin_m=k, basquin_c=c)
    nu0 = math.sqrt(np.trapezoid(f**2 * psd, f) / np.trapezoid(psd, f))
    expected = nu0 * dur * (math.sqrt(2.0) * 5.0) ** k * math.gamma(1.0 + k / 2.0) / c
    assert res["d_narrowband"] == pytest.approx(expected, rel=1e-2)
    assert res["ms_fatigue"]["narrowband"] == pytest.approx(0.25 / res["d_narrowband"] - 1.0)


def test_dirlik_is_not_above_narrowband_for_broadband_psd() -> None:
    """Narrowband is the conservative bound for wide-band processes."""
    f = np.linspace(20.0, 2000.0, 4000)
    psd = 1.0 / (1.0 + ((f - 300.0) / 40.0) ** 2) + 0.5 / (1.0 + ((f - 1500.0) / 60.0) ** 2)
    res = spectral_fatigue_from_psd(f, psd)
    assert 0.0 < res["d_dirlik"] <= res["d_narrowband"]
    assert 0.0 < res["alpha2"] < 1.0


def test_murakami_limit_decreases_with_defect_and_critical_size_inverts_it() -> None:
    """sigma_w falls with sqrt(area); the critical defect at stress s gives sigma_w = s."""
    sizes = np.array([20.0, 50.0, 100.0])
    sw = murakami_fatigue_limit_mpa(sizes, hv=110.0)
    assert np.all(np.diff(sw) < 0.0)
    crit = murakami_critical_defect_um(60.0, hv=110.0)
    assert murakami_fatigue_limit_mpa(crit, hv=110.0) == pytest.approx(60.0, rel=1e-9)
