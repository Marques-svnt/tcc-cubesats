"""Property-based invariant testing suite using Hypothesis.

Verifies mechanical and mathematical invariants for 3D re-entrant auxetic geometry,
Gibson-Ashby scaling laws, Steinberg fatigue damage accumulation, and DfAM constraints
across arbitrary continuous spaces.
"""

import math

import hypothesis.strategies as st
import pytest
from hypothesis import assume, given, settings

from src.core.geometry import (
    calculate_analytical_poisson_ratio,
    calculate_relative_density,
    validate_dfam_constraints,
)
from src.core.physics import (
    calculate_gibson_ashby_modulus,
    calculate_margin_of_safety,
    calculate_steinberg_fatigue_damage,
    calculate_ultimate_margin_of_safety,
)
from src.core.settings import get_settings

_SETTINGS = get_settings()


# ===========================================================================
# Strategies for Continuous Parameter Exploration
# ===========================================================================

# Canonical auxetic parameter ranges
st_theta = st.floats(min_value=50.0, max_value=85.0, allow_nan=False, allow_infinity=False)
st_thickness = st.floats(min_value=0.50, max_value=1.80, allow_nan=False, allow_infinity=False)
st_length = st.floats(min_value=6.00, max_value=15.00, allow_nan=False, allow_infinity=False)
st_height = st.floats(min_value=8.00, max_value=20.00, allow_nan=False, allow_infinity=False)

# Extended search space for fuzzing
st_extended_theta = st.floats(min_value=46.0, max_value=88.0, allow_nan=False, allow_infinity=False)
st_positive_density = st.floats(
    min_value=0.01, max_value=0.99, allow_nan=False, allow_infinity=False
)
st_stress = st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False)
st_freq = st.floats(min_value=20.0, max_value=2000.0, allow_nan=False, allow_infinity=False)


# ===========================================================================
# Property Invariant Tests
# ===========================================================================


@given(theta=st_extended_theta, thickness_t=st_thickness, length_l=st_length, height_h=st_height)
@settings(max_examples=100)
def test_property_relative_density_is_positive(
    theta: float, thickness_t: float, length_l: float, height_h: float
) -> None:
    """Invariant: Analytical relative density must always be strictly positive."""
    assume(height_h / length_l > math.sin(math.radians(theta)) + 1e-3)
    rho_rel = calculate_relative_density(theta, thickness_t, length_l, height_h)
    assert rho_rel > 0.0
    assert not math.isnan(rho_rel)
    assert not math.isinf(rho_rel)


@given(theta=st_extended_theta, length_l=st_length, height_h=st_height)
@settings(max_examples=100)
def test_property_poisson_ratio_is_strictly_negative(
    theta: float, length_l: float, height_h: float
) -> None:
    """Invariant: in its domain of validity (h/l > sin(theta)) the 2D re-entrant Poisson ratio is negative."""
    assume(height_h / length_l > math.sin(math.radians(theta)) + 1e-3)
    nu_eff = calculate_analytical_poisson_ratio(theta, height_h, length_l)
    assert nu_eff < 0.0
    assert not math.isnan(nu_eff)
    assert not math.isinf(nu_eff)


@given(
    rho1=st_positive_density,
    delta=st.floats(min_value=0.001, max_value=0.30, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=100)
def test_property_gibson_ashby_modulus_is_strictly_monotonic(rho1: float, delta: float) -> None:
    """Invariant: Effective Young's modulus must increase monotonically with relative density."""
    rho2 = min(0.999, rho1 + delta)
    if rho2 <= rho1:
        return

    e_star1 = calculate_gibson_ashby_modulus(rho1, solid_modulus_gpa=68.0)
    e_star2 = calculate_gibson_ashby_modulus(rho2, solid_modulus_gpa=68.0)

    assert e_star1 < e_star2
    assert e_star1 > 0.0


@given(f_hz=st_freq, stress=st_stress)
@settings(max_examples=100)
def test_property_steinberg_damage_is_non_negative_and_monotonic(
    f_hz: float, stress: float
) -> None:
    """Invariant: Steinberg fatigue damage D >= 0 and strictly increases with peak stress."""
    d1, _ = calculate_steinberg_fatigue_damage(f_hz, stress, duration_seconds=120.0)
    d2, _ = calculate_steinberg_fatigue_damage(f_hz, stress * 1.05, duration_seconds=120.0)

    assert d1 >= 0.0
    assert d2 > d1
    assert not math.isnan(d1)


@given(stress=st_stress)
@settings(max_examples=100)
def test_property_margin_of_safety_monotonicity_and_root(stress: float) -> None:
    """Invariant: Margin of safety decreases monotonically with applied stress, and MS(sigma_adm) == 0."""
    allowable = 184.0  # MPa
    ms1 = calculate_margin_of_safety(stress, allowable_stress_mpa=allowable)
    ms2 = calculate_margin_of_safety(stress * 1.10, allowable_stress_mpa=allowable)

    assert ms1 > ms2
    assert math.isclose(calculate_margin_of_safety(allowable, allowable), 0.0, abs_tol=1e-7)


@given(
    theta=st.floats(min_value=20.0, max_value=44.9, allow_nan=False, allow_infinity=False),
    thickness_t=st_thickness,
    length_l=st_length,
    height_h=st_height,
)
@settings(max_examples=50)
def test_property_dfam_rejects_subcritical_overhang(
    theta: float, thickness_t: float, length_l: float, height_h: float
) -> None:
    """Invariant: DfAM validation must reject any overhang angle below threshold (45 deg)."""
    is_valid, messages = validate_dfam_constraints(
        theta_deg=theta,
        thickness_t=thickness_t,
        length_l=length_l,
        height_h=height_h,
        min_overhang_angle_deg=45.0,
    )
    assert not is_valid
    assert "overhang" in messages


@given(
    theta=st_theta,
    thickness_t=st.floats(min_value=0.01, max_value=0.49, allow_nan=False, allow_infinity=False),
    length_l=st_length,
    height_h=st_height,
)
@settings(max_examples=50)
def test_property_dfam_rejects_subcritical_thickness(
    theta: float, thickness_t: float, length_l: float, height_h: float
) -> None:
    """Invariant: DfAM validation must reject strut thicknesses below printable limit (0.50 mm)."""
    is_valid, messages = validate_dfam_constraints(
        theta_deg=theta,
        thickness_t=thickness_t,
        length_l=length_l,
        height_h=height_h,
        min_thickness_mm=0.50,
    )
    assert not is_valid
    assert "thickness" in messages


@given(
    bad_dim=st.floats(max_value=0.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=25)
def test_property_relative_density_raises_on_non_positive_dimensions(bad_dim: float) -> None:
    """Invariant: calculate_relative_density raises ValueError for non-positive dimensions."""
    with pytest.raises(ValueError, match="strictly positive"):
        calculate_relative_density(65.0, bad_dim, 10.0, 15.0)

    with pytest.raises(ValueError, match="strictly positive"):
        calculate_relative_density(65.0, 1.0, bad_dim, 15.0)

    with pytest.raises(ValueError, match="strictly positive"):
        calculate_relative_density(65.0, 1.0, 10.0, bad_dim)


@given(stress=st_stress)
@settings(max_examples=100)
def test_property_ultimate_margin_of_safety_monotonicity_and_root(stress: float) -> None:
    """Invariant: Ultimate margin of safety decreases monotonically with stress and MS_ult(allowable) == 0."""
    allowable_ult = 340.0 / 1.40  # 242.857 MPa
    ms1 = calculate_ultimate_margin_of_safety(
        stress, ultimate_strength_mpa=340.0, safety_factor_ultimate=1.40
    )
    ms2 = calculate_ultimate_margin_of_safety(
        stress * 1.10, ultimate_strength_mpa=340.0, safety_factor_ultimate=1.40
    )
    assert ms1 > ms2
    assert math.isclose(
        calculate_ultimate_margin_of_safety(
            allowable_ult, ultimate_strength_mpa=340.0, safety_factor_ultimate=1.40
        ),
        0.0,
        abs_tol=1e-5,
    )


def test_pandera_doe_and_pareto_schema_contracts() -> None:
    """Verifies strict Pandera DataFrameModel validation on DoE and Pareto CSV datasets."""
    from pathlib import Path

    from src.core.schemas import (
        AuxeticCellParameters,
        CanonicalFlightParameters,
        load_validated_doe_dataset,
        load_validated_pareto_dataset,
    )

    root = Path(__file__).resolve().parent.parent
    df_doe = load_validated_doe_dataset(root / "data" / "cubesat_fea_doe_dataset.csv")
    df_pareto = load_validated_pareto_dataset(root / "data" / "pareto_optimal_designs.csv")
    assert len(df_doe) == 250
    assert len(df_pareto) == 100

    canon = CanonicalFlightParameters()
    assert math.isclose(canon.steinberg_damage, 0.0458, rel_tol=1e-4)
    cell = AuxeticCellParameters(
        theta_deg=65.75,
        thickness_t_mm=0.613,
        length_l_mm=10.42,
        height_h_mm=14.85,
    )
    assert cell.theta_deg == 65.75


@given(
    stress=st.floats(min_value=40.0, max_value=180.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=15, deadline=None)
def test_property_flife_spectral_fatigue_non_negative_and_monotonic(stress: float) -> None:
    """Invariant: FLife Dirlik and Tovo-Benasciutti spectral damage are positive and strictly monotonic with stress."""
    from src.analysis.nasa_gevs_utils import compute_spectral_fatigue_comparison

    res1 = compute_spectral_fatigue_comparison(
        f_natural_hz=579.62,
        peak_stress_3sigma_mpa=stress,
        num_freq_points=400,
    )
    res2 = compute_spectral_fatigue_comparison(
        f_natural_hz=579.62,
        peak_stress_3sigma_mpa=stress * 1.08,
        num_freq_points=400,
    )
    assert float(res1["d_dirlik"]) > 0.0
    assert float(res1["d_tovo_benasciutti"]) > 0.0
    assert float(res2["d_dirlik"]) > float(res1["d_dirlik"])
    assert float(res2["d_tovo_benasciutti"]) > float(res1["d_tovo_benasciutti"])
    assert 0.0 < float(res1["irregularity_factor_gamma"]) <= 1.0


def test_fully_solid_rve_recovers_isotropic_alsi10mg_stiffness() -> None:
    """Verification: homogenizing a fully solid periodic RVE returns the isotropic AlSi10Mg tensor."""
    import numpy as np

    from src.analysis.bloch_floquet import ALSI10MG_NU, build_voxel_rve, homogenize_voxel_rve

    rve = build_voxel_rve(lambda x, y, z: np.ones_like(x, dtype=bool), (3.0, 2.0, 4.0), (3, 2, 4))
    c_mat, _ = homogenize_voxel_rve(rve, 68.0)
    lam = 68.0 * ALSI10MG_NU / ((1 + ALSI10MG_NU) * (1 - 2 * ALSI10MG_NU))
    mu = 68.0 / (2 * (1 + ALSI10MG_NU))
    c_iso = np.diag([lam + 2 * mu] * 3 + [mu] * 3)
    c_iso[:3, :3] += lam * (1 - np.eye(3))
    assert np.allclose(c_mat, c_iso, rtol=0.0, atol=1e-9)


@given(
    theta=st.floats(min_value=55.0, max_value=70.0, allow_nan=False, allow_infinity=False),
    thickness_t=st.floats(min_value=0.55, max_value=1.00, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=6, deadline=None)
def test_property_scikit_fem_homogenized_tensor_spd_bounded_and_auxetic(
    theta: float, thickness_t: float
) -> None:
    """Invariant: C^H is symmetric positive-definite, below the Voigt bound, and auxetic (nu_zx < 0)
    for non-self-intersecting re-entrant cells (h > 2 l sin(theta) + t)."""
    import math

    import numpy as np

    from src.analysis.bloch_floquet import E_VOID_RATIO, BlochFloquetAnalyzer

    length_l = 10.42
    height_h = 1.3 * 2.0 * length_l * math.sin(math.radians(theta)) + thickness_t
    res = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(
        theta_deg=theta,
        thickness_t=thickness_t,
        length_l=length_l,
        height_h=height_h,
        mesh_subdivisions=24,
    )
    c_mat = np.asarray(res["c_matrix_gpa"], dtype=float)
    assert c_mat.shape == (6, 6)
    assert np.allclose(c_mat, c_mat.T, atol=1e-10)
    assert res["is_symmetric_positive_definite"] is True
    voigt_e = 68.0 * (E_VOID_RATIO + (1.0 - E_VOID_RATIO) * res["relative_density_voxel"])
    assert max(res["e_x_gpa"], res["e_z_gpa"]) < voigt_e
    # Walls are extruded along y with equal phase Poisson ratios: rule of mixtures is exact
    assert math.isclose(res["e_y_gpa"], voigt_e, rel_tol=1e-9)
    assert float(res["nu_zx_eff"]) < 0.0


def test_canonical_design_struts_cross_and_are_not_auxetic() -> None:
    """Regression: at the canonical design h/l = 1.425 < 2 sin(theta) = 1.82, the inclined walls
    cross (X-bracing), so the homogenized panel is NOT auxetic (nu_zx > 0)."""
    import math

    from src.analysis.bloch_floquet import BlochFloquetAnalyzer

    assert 14.85 < 2.0 * 10.42 * math.sin(math.radians(65.75))
    res = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(mesh_subdivisions=24)
    assert res["is_symmetric_positive_definite"] is True
    assert float(res["nu_zx_eff"]) > 0.0


def test_reentrant_vs_gyroid_matched_density(tmp_path) -> None:
    """Invariant: both RVEs are SPD at the matched relative density; the gyroid is near-cubic."""
    import json

    from src.analysis.bloch_floquet import BlochFloquetAnalyzer

    out = tmp_path / "cmp.json"
    res = BlochFloquetAnalyzer().compare_reentrant_vs_tpms_gyroid(
        rho_rel=0.30,
        length_l=10.42,
        height_h=25.0,
        mesh_subdivisions=24,
        gyroid_subdivisions=12,
        output_json=out,
    )
    for name in ("reentrant", "gyroid"):
        assert abs(res[name]["relative_density_voxel"] - 0.30) < 0.01
        assert res[name]["min_eigenvalue_gpa"] > 0.0
    gyr = res["gyroid"]
    assert abs(gyr["e_x_gpa"] - gyr["e_z_gpa"]) / gyr["e_z_gpa"] < 0.05
    assert json.loads(out.read_text())["target_relative_density"] == 0.30


@given(
    delta_f1=st.floats(min_value=10.0, max_value=150.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=20, deadline=None)
def test_property_pymoo_hypervolume_pareto_dominance_monotonicity(delta_f1: float) -> None:
    """Invariant: Dominating a Pareto front strictly increases the pymoo Hypervolume indicator."""
    import numpy as np

    from src.optimization.nsga2_optimizer import CandidateIndividual, NSGA2Optimizer

    ind_base = CandidateIndividual(
        variables=np.array([65.75, 0.613, 10.42, 14.85], dtype=np.float32),
        objectives=np.array([0.150, 0.350, -550.0], dtype=np.float32),
    )
    ind_better = CandidateIndividual(
        variables=np.array([65.75, 0.613, 10.42, 14.85], dtype=np.float32),
        objectives=np.array([0.116, 0.250, -(550.0 + delta_f1)], dtype=np.float32),
    )
    hv1 = NSGA2Optimizer.compute_hypervolume([ind_base])
    hv2 = NSGA2Optimizer.compute_hypervolume([ind_better])
    assert hv1 > 0.0
    assert hv2 > hv1


def test_salib_sobol_sensitivity_and_pylife_neuber_invariants() -> None:
    """Invariant: SALib Sobol indices satisfy 0 <= S_i <= S_Ti and sum(S_i) <= 1; pylife Neuber satisfies sigma_loc * eps_loc > 0."""
    from src.analysis.rebuttal_verification_engine import evaluate_neuber_elastoplastic_notch
    from src.neural.uncertainty_quantifier import UncertaintyQuantifier

    uq = UncertaintyQuantifier()
    sobol_res = uq.compute_sobol_sensitivity(num_base_samples=64)
    for metric in ["f1_hz", "peak_stress_mpa", "transmissibility"]:
        s1_dict = sobol_res[metric]["S1"]
        st_dict = sobol_res[metric]["ST"]
        assert sum(s1_dict.values()) <= 1.0001
        for k in s1_dict:
            assert 0.0 <= s1_dict[k] <= st_dict[k] + 1e-6

    neuber_res = evaluate_neuber_elastoplastic_notch()
    assert neuber_res.neuber_local_stress_mpa <= neuber_res.linear_elastic_peak_mpa
    assert neuber_res.neuber_local_strain > 0.0
    assert neuber_res.is_fkm_compliant is True
