"""F1 (plan section 7): verification helpers for C01, C02, C03, C08, C11, C12, C15, C19, C21."""

import math

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st


@settings(max_examples=50, deadline=None)
@given(
    f_exact=st.floats(1.0, 1e3),
    coef=st.floats(0.05, 5.0).flatmap(lambda c: st.sampled_from([c, -c])),
    p=st.floats(0.5, 4.0),
    ratios=st.tuples(st.floats(1.3, 2.5), st.floats(1.3, 2.5)),
)
def test_richardson_recovers_order_and_limit_of_a_power_law(
    f_exact: float, coef: float, p: float, ratios: tuple
) -> None:
    """For f(h) = f_exact + c h^p (any refinement ratios) the observed order and the limit are exact."""
    from src.analysis.mesh_convergence import richardson_extrapolation

    n = np.array([10.0, 10.0 * ratios[0], 10.0 * ratios[0] * ratios[1]])
    f = f_exact + coef * (1.0 / n) ** p
    r = richardson_extrapolation(n, f)
    assert r["monotonic"]
    assert r["observed_order"] == pytest.approx(p, rel=1e-6)
    assert r["extrapolated"] == pytest.approx(f_exact, rel=1e-8, abs=1e-10)
    assert r["gci_fine"] >= 0.0


def test_richardson_flags_oscillatory_convergence() -> None:
    from src.analysis.mesh_convergence import richardson_extrapolation

    r = richardson_extrapolation([10, 20, 40], [1.0, 1.1, 1.05])
    assert not r["monotonic"]
    assert math.isnan(r["observed_order"])


def test_void_ratio_one_gives_the_solid_isotropic_tensor() -> None:
    """C02: with epsilon = 1 the void phase is solid, so C^H must be the isotropic AlSi10Mg tensor."""
    from src.analysis.bloch_floquet import BlochFloquetAnalyzer, homogenize_voxel_rve
    from src.analysis.chassis_fea_interface import isotropic_c

    rve = BlochFloquetAnalyzer.build_reentrant_rve(65.75, 0.613, 10.42, 14.85, 8)
    c_mat, _ = homogenize_voxel_rve(rve, 68.0, void_ratio=1.0)
    np.testing.assert_allclose(c_mat, isotropic_c(68.0, 0.33), atol=1e-6)
    soft = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(
        mesh_subdivisions=8, void_ratio=1e-5
    )
    assert soft["void_ratio"] == 1e-5 and soft["is_symmetric_positive_definite"]


@settings(max_examples=30, deadline=None)
@given(
    e=st.tuples(*[st.floats(0.5, 50.0)] * 3),
    g=st.tuples(*[st.floats(0.2, 20.0)] * 3),
    nu=st.tuples(*[st.floats(-0.3, 0.3)] * 3),
)
def test_orthotropic_constants_round_trip(e: tuple, g: tuple, nu: tuple) -> None:
    """C01: the 9 ELAS_ORTH constants written to the Code_Aster deck rebuild the same C."""
    from src.analysis.code_aster_runner import orth_constants, orth_stiffness

    s = np.diag([1 / e[0], 1 / e[1], 1 / e[2], 1 / g[2], 1 / g[1], 1 / g[0]])  # G_TN, G_LN, G_LT
    s[0, 1] = s[1, 0] = -nu[0] / e[0]
    s[0, 2] = s[2, 0] = -nu[1] / e[0]
    s[1, 2] = s[2, 1] = -nu[2] / e[1]
    c = np.linalg.inv(s)
    if np.linalg.eigvalsh(c).min() <= 0:
        return
    o = orth_constants(c)
    np.testing.assert_allclose(orth_stiffness(o), c, rtol=1e-9, atol=1e-9 * np.abs(c).max())
    assert o["lempriere_delta"] > 0.0


def _coarse(**kw: object) -> "ChassisModelConfig":  # noqa: F821
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    return ChassisModelConfig(n_div_xy=4, n_div_z=8, homogenization_mesh=8, **kw)


def test_through_thickness_layers_refine_the_panels() -> None:
    """C12: n_through_thickness P2 layers across the 1.6 mm panel wall."""
    from src.analysis.chassis_fea_interface import build_chassis_mesh

    for k in (1, 2, 3):
        cm = build_chassis_mesh(_coarse(n_through_thickness=k))
        x = cm.mesh.p[0]
        assert np.unique(np.round(x[(x > 1e-9) & (x < 1.6 - 1e-9)], 9)).size == k - 1


def test_lateral_axes_are_symmetric_and_reactions_balance_inertia() -> None:
    """C08: x and y excitation of the square chassis give the same response; static reactions = m g."""
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    res = {
        a: solve_chassis(_coarse(excitation_axis=a), n_modes=12, f_cut_hz=3000.0, keep_fields=True)
        for a in "xyz"
    }
    assert res["x"].payload_grms == pytest.approx(res["y"].payload_grms, rel=1e-6)
    assert res["x"].peak_3sigma_von_mises_mpa == pytest.approx(
        res["y"].peak_3sigma_von_mises_mpa, rel=1e-6
    )
    for a, r in res.items():
        assert r.fields["static_reaction_per_unit_accel"] == pytest.approx(
            r.rigid_body_mass_kg * 1e-3, rel=1e-8
        ), a
        assert max(r.peak_3sigma_by_region.values()) == r.peak_3sigma_von_mises_mpa


def test_clamped_feet_cantilever_is_softer_than_guided_rails() -> None:
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    f_g = solve_chassis(_coarse(), n_modes=4, random_vibration=False).frequencies_hz[0]
    f_c = solve_chassis(
        _coarse(support="clamped_feet"), n_modes=4, random_vibration=False
    ).frequencies_hz[0]
    assert 0.0 < f_c < f_g


def test_panel_strain_covariance_reproduces_the_macro_stress() -> None:
    """C11 input: Sigma_vm^2 = tr(C^T Q C R_e) from the exported macro-strain covariance R_e (RVE axes)."""
    from src.analysis.scikit_fem_chassis_solver import _VM_Q, solve_chassis

    r = solve_chassis(_coarse(), n_modes=12, f_cut_hz=3000.0, keep_fields=True)
    c = r.fields["c_panel_rve_axes"]
    m = c.T @ _VM_Q @ c
    for reg in ("panel_x", "panel_y"):
        msq = np.einsum("ab,eba->e", m, r.fields["panel_strain_cov"][reg])
        assert 3.0 * math.sqrt(msq.max()) == pytest.approx(r.peak_3sigma_by_region[reg], rel=1e-8)


@pytest.mark.parametrize("n", [48, 96])
def test_jittered_voxel_sampling_converges_to_the_exact_solid_fraction(n: int) -> None:
    """C03 root cause: regular sub-sampling aliases the grid-aligned vertical wall; jitter removes the bias."""
    from src.analysis.bloch_floquet import BlochFloquetAnalyzer, reentrant_wall_indicator

    x = (48.556339263916016, 0.615922212600708, 9.246587753295898, 13.83396053314209)
    th = math.radians(x[0])
    ax, az = 2 * x[2] * math.cos(th), 2 * (x[3] - x[2] * math.sin(th))
    rng = np.random.default_rng(1)
    exact = reentrant_wall_indicator(
        rng.random(4_000_000) * ax, rng.random(4_000_000) * az, *x
    ).mean()
    rve = BlochFloquetAnalyzer.build_reentrant_rve(*x, n, jitter_seed=0)
    assert rve.relative_density == pytest.approx(
        exact, rel=5e-3
    )  # regular sub-grid: +4.2% (48), -1.4% (96)


@settings(max_examples=40, deadline=None)
@given(st.integers(0, 10_000), st.tuples(*[st.floats(0.05, 1.0)] * 3))
def test_topsis_never_ranks_a_dominated_design_above_its_dominator(seed: int, w: tuple) -> None:
    """C19: TOPSIS closeness is monotone with respect to Pareto dominance (mass, T minimized; f1 maximized)."""
    from src.optimization.nsga2_optimizer import topsis_closeness

    rng = np.random.default_rng(seed)
    m = rng.uniform([0.1, 1.0, 300.0], [0.3, 1.2, 1500.0], size=(30, 3))
    worse = m[0] * np.array([1.05, 1.02, 0.9])  # dominated by row 0
    cl = topsis_closeness(np.vstack([m, worse]), w, benefit=(False, False, True))
    assert np.all((cl >= 0.0) & (cl <= 1.0))
    assert cl[0] >= cl[-1]


@settings(max_examples=40, deadline=None)
@given(theta=st.floats(30.0, 80.0))
def test_upright_build_overhang_equals_the_cell_angle(theta: float) -> None:
    """C21/V05: build axis = launch axis -> inclined struts at theta, vertical walls at 90 deg, in both panel pairs."""
    from src.core.geometry import member_overhang_angles

    a = member_overhang_angles(theta, build_tilt_deg=0.0)
    for panel in ("panel_x", "panel_y"):
        assert a[panel]["inclined_axis_min_deg"] == pytest.approx(theta)
        assert a[panel]["vertical_axis_deg"] == pytest.approx(90.0)
    tilted = member_overhang_angles(theta, build_tilt_deg=45.0)
    assert tilted["panel_y"]["inclined_axis_min_deg"] == pytest.approx(abs(theta - 45.0), abs=1e-9)


def test_free_length_of_crossing_struts() -> None:
    """C21: a crossing strut is cut at s = (h/2)/(l sin) by its own cell's mirror strut and, by symmetry,
    at 1 - s by the neighbour cell's descending strut; non-crossing cells keep l."""
    from src.core.geometry import inclined_strut_free_length

    th, length = 65.75, 10.42
    assert inclined_strut_free_length(th, length, 25.0) == pytest.approx(length)
    s = 14.85 / 2 / (length * math.sin(math.radians(th)))
    assert inclined_strut_free_length(th, length, 14.85) == pytest.approx(
        length * max(1 - s, 2 * s - 1)
    )


def test_vertical_wall_buckling_uses_full_strain_and_height() -> None:
    from src.analysis.quasi_static_checks import QuasiStaticLaunchCase, evaluate_quasi_static_launch

    c = QuasiStaticLaunchCase(height_h_mm=14.85)
    r = evaluate_quasi_static_launch(c)
    p = c.young_modulus_mpa * c.thickness_t_mm * c.panel_depth_mm * r.panel_axial_strain
    p_cr = (
        math.pi**2
        * c.young_modulus_mpa
        * c.panel_depth_mm
        * c.thickness_t_mm**3
        / 12
        / (c.height_h_mm) ** 2
    )
    assert r.vertical_wall_buckling_safety_factor == pytest.approx(p_cr / p)
    shorter = evaluate_quasi_static_launch(c.model_copy(update={"strut_free_length_mm": 5.0}))
    assert shorter.strut_buckling_safety_factor > r.strut_buckling_safety_factor


def test_rve_strain_localization_averages_to_identity_and_to_c_h() -> None:
    """C11: <A> = I (periodic fluctuations average out) and <C(x) A(x)> = C^H (Hill-Mandel)."""
    from src.analysis.bloch_floquet import (
        ALSI10MG_NU,
        E_VOID_RATIO,
        BlochFloquetAnalyzer,
        homogenize_voxel_rve,
        strain_localization,
    )
    from src.analysis.chassis_fea_interface import isotropic_c

    rve = BlochFloquetAnalyzer.build_reentrant_rve(48.56, 0.616, 9.247, 13.834, 16, jitter_seed=0)
    a = strain_localization(rve, 68.0)
    c_h, _ = homogenize_voxel_rve(rve, 68.0)
    np.testing.assert_allclose(a.mean(axis=0), np.eye(6), atol=1e-6)
    frac = E_VOID_RATIO + (1 - E_VOID_RATIO) * rve.phi
    c_avg = np.einsum("e,ab,ebc->ac", frac, isotropic_c(68.0, ALSI10MG_NU), a) / len(frac)
    np.testing.assert_allclose(c_avg, c_h, rtol=1e-6, atol=1e-6 * np.abs(c_h).max())


def test_max_local_msq_matches_direct_quadratic_form() -> None:
    from src.analysis.chassis_fea_interface import isotropic_c
    from src.analysis.scikit_fem_chassis_solver import _VM_Q
    from src.analysis.strut_localization import local_vm_forms, max_local_msq

    rng = np.random.default_rng(3)
    a = rng.normal(size=(7, 6, 6))
    eps = rng.normal(size=(11, 5, 6))  # 11 elements, 5 modes
    cov = np.einsum("eia,eib->eab", eps, eps)
    c = isotropic_c(68e3, 0.33)
    val, e, v = max_local_msq(cov, local_vm_forms(a, c), chunk=4)
    direct = np.array(
        [
            [
                sum((c @ a[j] @ eps[i, k]) @ _VM_Q @ (c @ a[j] @ eps[i, k]) for k in range(5))
                for j in range(7)
            ]
            for i in range(11)
        ]
    )
    assert val == pytest.approx(direct.max(), rel=1e-10) and (e, v) == np.unravel_index(
        direct.argmax(), direct.shape
    )


def test_direct_cell_solve_matches_preconditioned_cg() -> None:
    """F7-T01: the splu cell problems reproduce the former Jacobi-CG C^H at epsilon = 1e-3 (|dC| < 1e-9 max|C|)."""
    from scipy.sparse.linalg import LinearOperator, cg

    from src.analysis.bloch_floquet import BlochFloquetAnalyzer, _periodic_map, _solve_cell_problems

    rve = BlochFloquetAnalyzer.build_reentrant_rve(48.56, 0.616, 9.247, 13.834, 16)
    basis, k_mat, u_lu, u_macro = _solve_cell_problems(rve, 68.0, 1e-3)
    p_map = _periodic_map(rve, basis)[:, 3:]
    k_red = (p_map.T @ k_mat @ p_map).tocsr()
    rhs = -(p_map.T @ (k_mat @ u_macro))
    precond = LinearOperator(k_red.shape, matvec=lambda v: v / k_red.diagonal())
    chi = np.column_stack(
        [
            cg(k_red, rhs[:, j], rtol=1e-13, maxiter=100 * k_red.shape[0], M=precond)[0]
            for j in range(6)
        ]
    )
    c_lu, c_cg = (
        (u.T @ (k_mat @ u_macro)) / np.prod(rve.dims_mm) for u in (u_lu, u_macro + p_map @ chi)
    )
    assert np.abs(c_lu - c_cg).max() < 1e-9 * np.abs(c_lu).max()


def test_chassis_invariant_cache_is_exact() -> None:
    """F7-T01: cached mesh/rail/frame matrices give the region-by-region assembly and the same response (< 1e-11)."""
    from skfem import Basis, ElementTetP2, ElementVector, asm

    from src.analysis import scikit_fem_chassis_solver as s

    a = _coarse()
    b = _coarse(
        theta_deg=55.0, thickness_t_mm=0.7, length_l_mm=8.0, height_h_mm=16.0, payload_mass_kg=1.7
    )
    s._invariant_part.cache_clear()
    cold = s.solve_chassis(b, n_modes=12, f_cut_hz=3000.0)
    s._invariant_part.cache_clear()
    s.solve_chassis(a, n_modes=12, f_cut_hz=3000.0)
    warm = s.solve_chassis(b, n_modes=12, f_cut_hz=3000.0)
    assert s._invariant_part.cache_info().hits >= 1
    for key in (
        "frequencies_hz",
        "payload_grms",
        "transmissibility",
        "peak_3sigma_von_mises_mpa",
        "structural_mass_kg",
    ):
        np.testing.assert_allclose(
            getattr(warm, key), getattr(cold, key), rtol=1e-11, atol=0.0, err_msg=key
        )
    for reg, v in cold.peak_3sigma_by_region.items():
        assert warm.peak_3sigma_by_region[reg] == pytest.approx(v, rel=1e-11), reg

    cm, _, k_mat, m_mat, *_, mat = s._assemble(b)  # warm cache
    elem = ElementVector(ElementTetP2())
    c = {
        "rail": mat.c_rail,
        "frame": mat.c_rail,
        "panel_x": mat.c_panel_x,
        "panel_y": mat.c_panel_y,
    }
    rho = {
        "rail": mat.rho_rail,
        "frame": mat.rho_solid,
        "panel_x": mat.rho_panel,
        "panel_y": mat.rho_panel,
    }
    k_ref = sum(
        asm(s._stiffness_form(c[n]), Basis(cm.mesh, elem, elements=i))
        for n, i in cm.regions.items()
    )
    m_ref = sum(
        asm(s._mass_form(rho[n]), Basis(cm.mesh, elem, elements=i)) for n, i in cm.regions.items()
    )
    assert abs(k_mat - k_ref).max() <= 1e-11 * abs(k_ref).max()
    assert abs(m_mat - m_ref).max() <= 1e-11 * abs(m_ref).max()


def test_elastic_guides_converge_to_rigid_guides() -> None:
    """F7-T02 (G2): f1 grows with the guide stiffness towards the rigid guides; soft guides give the lateral
    rigid-body mode of the CubeSat on the springs (feet held in z only), f = sqrt(k / m) / 2 pi."""
    import math

    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    def run(**kw: object):
        return solve_chassis(_coarse(**kw), n_modes=4, random_vibration=False)

    soft, mid, stiff = (
        run(support="elastic_guides", guide_stiffness_n_per_mm=k) for k in (1e2, 1e4, 1e10)
    )
    assert soft.frequencies_hz[0] < mid.frequencies_hz[0] < stiff.frequencies_hz[0]
    assert stiff.frequencies_hz[0] == pytest.approx(run().frequencies_hz[0], rel=1e-3)
    f_rigid = math.sqrt(1e2 * 1e3 / soft.rigid_body_mass_kg) / (2 * math.pi)  # N/mm -> N/m
    assert soft.frequencies_hz[0] == pytest.approx(f_rigid, rel=0.02)


@pytest.mark.parametrize("support", ["guided_rails", "elastic_guides", "clamped_feet"])
def test_static_reactions_balance_inertia_for_every_support(support: str) -> None:
    """Static 1 g along x: fixed-DOF reactions plus guide spring forces carry the whole rigid-body mass."""
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    r = solve_chassis(
        _coarse(support=support, excitation_axis="x"), n_modes=6, f_cut_hz=0.0, keep_fields=True
    )
    assert r.fields["static_reaction_per_unit_accel"] == pytest.approx(
        r.rigid_body_mass_kg * 1e-3, rel=1e-8
    )


def test_lateral_rail_top_excursion_falls_with_guide_stiffness() -> None:
    """max_top_disp_3sigma_mm (x excitation): elastic guides 1e3 > 1e5 N/mm > rigid guides > 0; clamped feet > rigid."""
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    def d(**kw: object) -> float:
        return solve_chassis(
            _coarse(excitation_axis="x", **kw), n_modes=12, f_cut_hz=3000.0
        ).max_top_disp_3sigma_mm

    rigid = d()
    assert (
        d(support="elastic_guides", guide_stiffness_n_per_mm=1e3)
        > d(support="elastic_guides", guide_stiffness_n_per_mm=1e5)
        > rigid
        > 0.0
    )
    assert d(support="clamped_feet") > rigid


def test_x_brace_rve_is_square_symmetric_and_spd() -> None:
    """F7-T02 (G5): the 45 deg X-brace C^H is SPD with C_xx = C_zz and C_xz-shear coupling free (square symmetry)."""
    from src.analysis.bloch_floquet import build_voxel_rve, homogenize_voxel_rve, x_brace_indicator

    n, a = 24, 12.0
    rve = build_voxel_rve(lambda x, y, z: x_brace_indicator(x, z, a, 1.0), (a, a / n, a), (n, 1, n))
    c, _ = homogenize_voxel_rve(rve, 68.0)
    assert np.linalg.eigvalsh(c).min() > 0.0
    assert c[0, 0] == pytest.approx(
        c[2, 2], rel=2e-2
    )  # jittered voxels break the symmetry only at sampling level
    assert rve.relative_density == pytest.approx(
        2 * np.sqrt(2) / a - 2 / a**2, rel=0.03
    )  # two strips minus 2 crossings


def test_family_axial_forms_reduce_to_the_solid_projection() -> None:
    """With A_v = I every voxel carries the macro stress: w_k = n_k^T (C_s E) n_k; families tile the solid voxels."""
    from src.analysis.bloch_floquet import BlochFloquetAnalyzer, reentrant_wall_family
    from src.analysis.chassis_fea_interface import isotropic_c
    from src.analysis.strut_localization import family_axial_forms

    x = (48.56, 0.616, 9.247, 13.834)
    rve = BlochFloquetAnalyzer.build_reentrant_rve(*x, 32)
    solid = rve.phi >= 0.5
    cx, _, cz = rve.mesh.p[:, rve.mesh.t].mean(axis=1)
    fam = reentrant_wall_family(cx, cz, x[0], x[2], x[3])[solid]
    assert set(np.unique(fam)) == {0, 1, 2}
    c_s = isotropic_c(68e3, 0.33)
    w = family_axial_forms(np.broadcast_to(np.eye(6), (int(solid.sum()), 6, 6)), c_s, fam, x[0])
    e = np.array([1e-4, -2e-4, 3e-4, 1e-4, -1e-4, 2e-4])
    sig = c_s @ e
    s_t = np.array([[sig[0], sig[5], sig[4]], [sig[5], sig[1], sig[3]], [sig[4], sig[3], sig[2]]])
    th = np.radians(x[0])
    for k, n in enumerate(([0, 0, 1], [np.cos(th), 0, -np.sin(th)], [np.cos(th), 0, np.sin(th)])):
        assert w[k] @ e == pytest.approx(np.asarray(n) @ s_t @ np.asarray(n), rel=1e-12)


def _artifact(name: str) -> dict:
    import json
    from pathlib import Path

    return json.loads(
        (Path(__file__).resolve().parent.parent / "data" / "processed" / name).read_text()
    )


def test_chassis_studies_artifact_guides_damping_and_clearance() -> None:
    """F7-T02 (G2): f1 rises with k_guide below the rigid-guide value; 3-sigma stress falls with damping;
    lateral excursions are compared with the thermal stack-up clearances; the Code_Aster C01 check is kept."""
    d = _artifact("f1_chassis_studies.json")
    guided = d["c08"]["cases"]["guided_rails_z"]["f1_hz"]
    f1 = [d["guide"]["cases"][f"k{k:g}_z"]["f1_hz"] for k in (1e2, 1e3, 1e4, 1e5)]
    assert all(np.diff(f1) > 0.0) and f1[-1] < guided
    s = [d["damping"]["cases"][f"zeta{z:g}_x"]["sigma_3sigma_vm_mpa"] for z in (0.01, 0.02, 0.05)]
    assert all(np.diff(s) < 0.0)
    clr = d["guide"]["p_pod_clearance"]
    assert clr["unilateral_clearance_mm"]["nominal"] == pytest.approx(0.20, abs=1e-9)
    assert (
        0.0
        < clr["unilateral_clearance_mm"]["cold_soak"]
        < clr["unilateral_clearance_mm"]["nominal"]
    )
    for case in clr["cases"].values():
        assert case["contact_at_3sigma"]["nominal"] == (
            case["max_top_disp_3sigma_mm"] > clr["unilateral_clearance_mm"]["nominal"]
        )
    assert "clamped_feet_x" in d["c08"]["p_pod_clearance"]["cases"]
    assert "code_aster_rve192" in d["c01"]
    assert d["c01"]["cases"]["rve48_regular_production"]["f1_hz"] == pytest.approx(
        868.788157, rel=1e-8
    )  # FUV v2 history


def test_c11_c15_artifacts_cover_every_support_and_payload() -> None:
    """F7-T02 (G2, M1): 3 supports x 2 payload cases x 3 axes; the 2.00 kg case carries exactly 2.00 kg; margins
    and the governing region are recorded per combination and follow MS = S_y / (FS sigma) - 1."""
    c11, c15 = _artifact("f1_c11_local_stress.json"), _artifact("f1_c15_margins.json")
    assert len(c11["cases"]) == 18 and len(c11["governing"]) == len(c15["combinations"]) == 6
    for key, case in c11["cases"].items():
        if "|total_2p00kg|" in key:
            assert case["rigid_body_mass_kg"] == pytest.approx(2.00, rel=1e-9)
        loc = case["rve_localization"]["192"]
        assert loc["local_sigma_3sigma_p99_voxels_mpa"] <= loc["local_sigma_3sigma_mpa"]
        assert all(v > 0.0 for v in loc["wall_mean_axial_sigma_3sigma_mpa"].values())
    for comb in c15["combinations"].values():
        sig = comb["sigma_3sigma_mpa"]["wall_bound_kt5_over_rho"]
        assert comb["margins"]["wall_bound_kt5_over_rho"]["gsfc_std_7000b_analysis_only_no_test"][
            "ms_yield"
        ] == pytest.approx(c15["yield_mpa"] / (2.0 * sig) - 1.0, rel=1e-12)
        assert comb["macro_governing_region"] in ("rail", "frame", "panel_x", "panel_y")
    assert c15["min_margin_design_case"] == min(
        c["min_wall_margin"] for k, c in c15["combinations"].items() if not k.startswith("clamped")
    )


def test_c21_memorial_buckling_and_fatigue_use_wall_stresses() -> None:
    """F7-T02 (M5): reactions carry 2.00 kg in every 15 g case; Euler factors use sigma_cr = pi^2 E t^2 / (12 (K L)^2)
    over the wall-family demand; fatigue margins are stress ratios against k_a sigma_e and the Murakami limits."""
    import math

    c = _artifact("f1_c21_memorial.json")
    assert len(c["quasi_static_fea_15g"]) == 9
    for v in c["quasi_static_fea_15g"].values():
        assert v["static_reaction_check_kg"] == pytest.approx(v["rigid_body_mass_kg"], rel=1e-8)
        assert v["rigid_body_mass_kg"] == pytest.approx(2.00, rel=1e-9)
    b, xs = c["wall_buckling"], c["x_star"]
    crit = b["critical_stress_mpa"]["K1"]["vertical_wall"]
    assert crit == pytest.approx(
        math.pi**2 * 68e3 * xs["thickness_t_mm"] ** 2 / (12 * xs["height_h_mm"] ** 2), rel=1e-12
    )
    factors = [
        f for cases in b["factors"]["K1"].values() for d in cases.values() for f in d.values()
    ]
    assert b["governing"]["K1"][3] == min(factors) > 0.0
    f = c["fatigue_stress_ratio"]
    assert 0.0 < f["k_a"] < 1.0 and f["limits_mpa"][
        "endurance_1e7_as_built_marin"
    ] == pytest.approx(75.0 * f["k_a"])
    worst = f["min_ms"]
    sig = f["cases"][worst["case"]]["sigma_3sigma_mpa"][worst["stress"]]
    assert worst["ms"] == pytest.approx(f["limits_mpa"][worst["limit"]] / sig - 1.0)


def test_resolved_panel_artifact_homogenization_error_is_bounded_and_shrinks() -> None:
    """F7-T02 (M2): the plate mesh is converged (< 1 % in f1); the C^H plate and the resolved walls carry the same
    mass; |df1| shrinks with the voxel resolution N; reported differences are b / a - 1 of the stored values."""
    d = _artifact("f1_resolved_panel.json")["runs"]
    ns = sorted(int(n) for n in d)
    assert ns == [16, 32, 48]
    for n in ns:
        r = d[str(n)]
        coarse, fine = r["homogenized"]["meshes"].values()
        assert abs(coarse["f1_hz"] / fine["f1_hz"] - 1) < 0.01
        rel = r["relative_difference_homogenized_vs_resolved"]
        assert rel["f1"] == pytest.approx(fine["f1_hz"] / r["resolved"]["f1_hz"] - 1, rel=1e-12)
        assert abs(rel["mass"]) < 0.01
    df1 = [abs(d[str(n)]["relative_difference_homogenized_vs_resolved"]["f1"]) for n in ns]
    assert df1[0] > df1[1] > df1[2]


def test_baselines_artifact_is_mass_consistent() -> None:
    """F7-T02 (G5): 6 designs x 3 supports x (x, z, static 15 g); the equal-mass panel and the X-brace match the
    structural mass of x*; D ratio of the equal-mass panel = (t_eq / 1.6)^3; every static case carries 2.00 kg."""
    d = _artifact("f1_baselines.json")
    assert len(d["cases"]) == 6 * 3 * 3
    s = d["summary"]
    for sup in ("guided_rails", "elastic_guides", "clamped_feet"):
        m = s["x_star"][sup]["m_structural_kg"]
        for name in ("solid_panel_equal_mass", "purpose_designed_x_brace"):
            assert s[name][sup]["m_structural_kg"] == pytest.approx(m, rel=2e-3)
        assert (
            s["solid_panel_1p6mm"][sup]["m_structural_kg"]
            > m
            > s["open_skeleton_no_panels"][sup]["m_structural_kg"]
        )
    t_eq = d["plate"]["solid_panel_equal_mass"]["panel_thickness_mm"]
    assert d["plate"]["solid_panel_equal_mass"][
        "bending_stiffness_ratio_vs_solid_1p6"
    ] == pytest.approx((t_eq / 1.6) ** 3, rel=1e-9)
    for k, v in d["cases"].items():
        if k.endswith("static15g_z"):
            assert v["static_reaction_check_kg"] == pytest.approx(2.00, rel=1e-8)


def test_c19_artifact_fronts_are_non_dominated_and_formulations_share_the_guided_solve() -> None:
    """F7-T03 (C19): each stored Pareto front is mutually non-dominated, x* is on it iff no feasible row dominates it,
    TOPSIS ranks lie inside their pools, and Formulation B's guided solve reproduces the DoE f1 of Formulation A."""
    d = _artifact("f1_c19_nondominance_topsis.json")
    for form in (d, d["formulation_b"]):
        f = np.asarray(form["pareto_front"]["objectives"]) * np.where(form["benefit"], -1.0, 1.0)
        dom = np.all(f[:, None] <= f[None], axis=2) & np.any(f[:, None] < f[None], axis=2)
        assert not dom.any()
        assert (
            form["pareto_front"]["x_star_on_front"]
            == form["dominance_feasible"]["x_star_non_dominated"]
        )
        assert (
            form["pareto_front"]["n_points"]
            == form["dominance_feasible"]["pareto_front_size_with_x_star"]
            == len(f)
        )
        assert (
            1 <= form["topsis_fea_pareto_front"]["x_star_rank"] <= form["pareto_front"]["n_points"]
        )
        assert (
            1 <= form["topsis_fea_data"]["x_star_rank"] <= form["topsis_fea_data"]["n_alternatives"]
        )
        s = form["topsis_weight_sensitivity"]
        assert 0.0 <= s["fraction_x_star_rank1"] <= s["fraction_x_star_top5"] <= 1.0
    diag = d["formulation_a_diagnostics"]
    assert diag["f1_guided_formB_vs_doe_max_rel_diff"] < 1e-9
    span = (
        diag["transmissibility_max"] - diag["transmissibility_min"]
    )  # range is normalized by the DoE mean
    assert (
        span / diag["transmissibility_max"]
        <= diag["transmissibility_relative_range"]
        <= span / diag["transmissibility_min"]
    )
    xb = d["formulation_b"]["x_star_responses"]
    assert xb["f1_guided_hz"] == pytest.approx(
        d["x_star_objectives"]["first_natural_freq_hz"], rel=1e-9
    )
    from src.core.settings import get_settings

    sy = get_settings().alsi10mg.strength_limits.yield_strength_mpa
    fb = d["formulation_b"]
    assert fb["x_star_ms_wall"] == pytest.approx(
        sy / (fb["fs_wall"] * xb["wall_bound_sigma_3sigma_mpa"]) - 1.0, rel=1e-12
    )
    assert xb["f1_clamped_feet_hz"] == pytest.approx(
        d["formulation_b"]["x_star_objectives"]["f1_clamped_feet_hz"], rel=1e-12
    )


def test_equivalent_solid_panel_matches_the_target_frequency_and_mass_scales_with_thickness() -> (
    None
):
    """Item E: the root-finding result reproduces the target f1 and the structural mass is linear in the panel thickness."""
    import json
    from pathlib import Path

    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "processed"
        / "f1_equivalent_solid_panel.json"
    )
    if not path.exists():
        pytest.skip("equivalent solid panel study not run")
    d = json.loads(path.read_text(encoding="utf-8"))["supports"]
    for s in d.values():
        assert s["f1_hz"] == pytest.approx(s["target_f1_hz"], rel=1e-4)
        assert s["mass_ratio_to_x_star"] == pytest.approx(s["m_structural_kg"] / s["m_x_star_kg"])
    slope = (d["guided_rails"]["m_structural_kg"] - d["clamped_feet"]["m_structural_kg"]) / (
        d["guided_rails"]["t_equivalent_mm"] - d["clamped_feet"]["t_equivalent_mm"]
    )
    assert slope == pytest.approx(
        0.0956, rel=0.01
    )  # 4 panels x 0.0239 kg/mm: (0.2863 - 0.1672) / (1.6 - 0.354)
