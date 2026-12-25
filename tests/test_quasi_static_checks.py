"""Tests for quasi-static launch load and strut buckling checks."""

import math

from hypothesis import given, settings
from hypothesis import strategies as st

from src.analysis.quasi_static_checks import QuasiStaticLaunchCase, evaluate_quasi_static_launch


def test_rail_stress_is_total_axial_force_over_four_rails() -> None:
    """Invariant: sigma_rail = (n_g g m + F_spring) / (4 a_rail^2)."""
    case = QuasiStaticLaunchCase()
    res = evaluate_quasi_static_launch(case)
    force = case.load_factor_g * 9.80665 * case.cubesat_mass_kg + case.spring_preload_n
    assert math.isclose(res.axial_force_n, force)
    assert math.isclose(res.rail_stress_mpa, force / (4.0 * case.rail_side_mm**2))
    assert res.rail_buckling_safety_factor > 1.0
    assert res.strut_buckling_safety_factor > 1.0


@given(depth=st.floats(min_value=0.5, max_value=20.0, allow_nan=False))
@settings(max_examples=25, deadline=None)
def test_property_strut_buckling_margin_independent_of_panel_depth(depth: float) -> None:
    """Invariant: P_cr / P_strut = pi^2 t^2 / (12 K^2 l^2 eps sin^2 theta) does not depend on depth b."""
    ref = evaluate_quasi_static_launch(QuasiStaticLaunchCase())
    res = evaluate_quasi_static_launch(QuasiStaticLaunchCase(panel_depth_mm=depth))
    assert math.isclose(
        res.strut_buckling_safety_factor, ref.strut_buckling_safety_factor, rel_tol=1e-12
    )


def test_fixed_end_strut_has_four_times_pinned_buckling_load() -> None:
    """Invariant: Euler load scales with 1/K^2 (K = 0.5 vs K = 1.0)."""
    pinned = evaluate_quasi_static_launch(QuasiStaticLaunchCase(strut_effective_length_factor=1.0))
    fixed = evaluate_quasi_static_launch(QuasiStaticLaunchCase(strut_effective_length_factor=0.5))
    assert math.isclose(fixed.strut_critical_load_n, 4.0 * pinned.strut_critical_load_n)
