"""F3 (plan section 7, C16/C17/C18): surrogate ablation, baselines, calibration and benchmark statistics."""

import math

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

torch = pytest.importorskip("torch")


# ---------------------------------------------------------------- C16: loss ablation and same splits


def _toy_batch(n: int = 32, seed: int = 0):
    from src.neural.surrogate_model import fit_scaler_from_data

    rng = np.random.default_rng(seed)
    x = rng.uniform([45, 0.4, 4, 8, 0.15], [80, 1.2, 10, 20, 0.9], size=(n, 5)).astype(np.float32)
    y = np.column_stack([400 + 900 * x[:, 4], 1.6 + x[:, 1], 15 + 0.5 * x[:, 4]]).astype(np.float32)
    sc = fit_scaler_from_data(x, y)
    return (
        sc,
        torch.from_numpy(sc.transform_x(x)).float(),
        torch.from_numpy(sc.transform_y(y)).float(),
    )


def test_loss_without_priors_is_plain_mse() -> None:
    """lambda_GA = lambda_mono = 0 leaves the MSE (the 20 Hz floor is inactive for f1 > 20 Hz)."""
    from src.neural.surrogate_model import PhysicsGuidedLoss

    sc, xz, yz = _toy_batch()
    pred = yz + 0.3 * torch.randn_like(yz)
    loss, parts = PhysicsGuidedLoss(
        lambda_phys=0.15,
        lambda_mono=0.0,
        ga_weight=0.0,
        rho_mean=float(sc.x_mean[4]),
        rho_std=float(sc.x_std[4]),
    )(pred, yz, xz, sc)
    assert float(loss) == pytest.approx(parts["loss_mse"], rel=1e-6)


@settings(max_examples=20, deadline=None)
@given(w=st.floats(0.0, 2.0))
def test_effective_ga_weight_is_lambda_phys_times_ga_weight(w: float) -> None:
    """Total - MSE grows linearly in the GA coefficient: effective lambda_GA = lambda_phys * ga_weight."""
    from src.neural.surrogate_model import PhysicsGuidedLoss

    sc, xz, yz = _toy_batch(seed=1)
    pred = yz + 0.5
    kw = {
        "lambda_phys": 0.15,
        "lambda_mono": 0.0,
        "rho_mean": float(sc.x_mean[4]),
        "rho_std": float(sc.x_std[4]),
    }
    l0, p0 = PhysicsGuidedLoss(ga_weight=0.0, **kw)(pred, yz, xz, sc)
    l1, _ = PhysicsGuidedLoss(ga_weight=1.0, **kw)(pred, yz, xz, sc)
    lw, _ = PhysicsGuidedLoss(ga_weight=w, **kw)(pred, yz, xz, sc)
    ga_term = float(l1) - float(l0)
    assert ga_term > 0.0
    assert float(lw) - float(l0) == pytest.approx(w * ga_term, rel=1e-4, abs=1e-7)


def test_default_loss_keeps_the_production_effective_ga_weight() -> None:
    """Production surrogate: lambda_phys 0.15 x internal 0.05 = 0.0075 effective (FUV v2 artifacts unchanged)."""
    from src.neural.surrogate_model import PhysicsGuidedLoss

    c = PhysicsGuidedLoss()
    assert c.lambda_phys * c.ga_weight == pytest.approx(0.0075)
    assert c.lambda_mono == pytest.approx(0.10)


def test_variants_share_the_split_of_their_seed() -> None:
    """Every variant (loss, architecture, extra feature) trained with seed s sees the same 70/15/15 split."""
    from src.neural.surrogate_model import train_surrogate_model

    rng = np.random.default_rng(3)
    x = rng.uniform([45, 0.4, 4, 8, 0.15], [80, 1.2, 10, 20, 0.9], size=(40, 5)).astype(np.float32)
    y = np.column_stack([400 + 900 * x[:, 4], 1.6 + x[:, 1], 15 + 0.5 * x[:, 4]]).astype(np.float32)
    x6 = np.column_stack([x, x[:, 3] / x[:, 2]]).astype(np.float32)
    _, _, h_a = train_surrogate_model(x, y, epochs=2, random_seed=5, device="cpu")
    _, _, h_b = train_surrogate_model(
        x, y, epochs=2, random_seed=5, device="cpu", ga_weight=1.0, lambda_mono=0.0
    )
    m_c, _, h_c = train_surrogate_model(
        x6, y, epochs=2, random_seed=5, device="cpu", architecture="mlp"
    )
    assert h_a["split_indices"] == h_b["split_indices"] == h_c["split_indices"]
    assert m_c(torch.zeros(1, 6)).shape == (1, 3)


def test_regime_feature_is_the_strut_crossing_margin() -> None:
    """h/l - 2 sin(theta): zero on the crossing boundary, positive for non-crossing cells."""
    from src.neural.baselines import regime_feature

    theta, length = 48.556339, 9.246588
    x = np.array(
        [
            [theta, 0.6, length, 2 * length * math.sin(math.radians(theta)), 0.2],
            [theta, 0.6, length, 25.0, 0.2],
        ]
    )
    f = regime_feature(x)
    assert f[0] == pytest.approx(0.0, abs=1e-12)
    assert f[1] > 0.0


# ---------------------------------------------------------------- C16: baselines and calibration


def _smooth_problem(n: int, seed: int):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-1, 1, size=(n, 3))
    y = np.column_stack([1 + x[:, 0] - 2 * x[:, 1] ** 2 + 0.5 * x[:, 0] * x[:, 2], 2 + x[:, 2]])
    return x, y


@pytest.mark.parametrize("name", ["gp", "rf", "prs"])
def test_baselines_fit_a_smooth_response_selected_on_validation(name: str) -> None:
    from src.neural.baselines import fit_baseline

    x, y = _smooth_problem(150, 0)
    xv, yv = _smooth_problem(40, 1)
    xt, yt = _smooth_problem(60, 2)
    model = fit_baseline(name, x, y, xv, yv, seed=0)
    mu, sd = model.predict(xt)
    r2 = 1 - ((yt - mu) ** 2).sum(0) / ((yt - yt.mean(0)) ** 2).sum(0)
    assert mu.shape == yt.shape and sd.shape == yt.shape
    assert np.all(r2 > (0.8 if name == "rf" else 0.99))
    assert np.all(sd >= 0.0)


def test_prs_recovers_an_exact_quadratic() -> None:
    from src.neural.baselines import fit_baseline

    x, y = _smooth_problem(100, 4)
    xv, yv = _smooth_problem(30, 5)
    mu, _ = fit_baseline("prs", x, y, xv, yv, seed=0).predict(x)
    np.testing.assert_allclose(mu, y, atol=1e-3)


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(0, 10_000))
def test_interval_coverage_of_a_calibrated_gaussian(seed: int) -> None:
    """y ~ N(mu, sigma): empirical +-1 sigma / +-2 sigma coverage is 0.683 / 0.954 within sampling error."""
    from src.neural.baselines import interval_coverage

    rng = np.random.default_rng(seed)
    mu = rng.normal(size=(20_000, 1))
    sd = rng.uniform(0.5, 2.0, size=mu.shape)
    y = mu + sd * rng.normal(size=mu.shape)
    assert interval_coverage(y, mu, sd, 1.0)[0] == pytest.approx(0.6827, abs=0.015)
    assert interval_coverage(y, mu, sd, 2.0)[0] == pytest.approx(0.9545, abs=0.01)


# ---------------------------------------------------------------- C17: benchmark statistics


def test_holm_matches_the_textbook_example() -> None:
    from src.optimization.benchmark_stats import holm_adjust

    p = [0.01, 0.04, 0.03, 0.005]
    np.testing.assert_allclose(holm_adjust(p), [0.03, 0.06, 0.06, 0.02])


@settings(max_examples=50, deadline=None)
@given(p=st.lists(st.floats(0.0, 1.0), min_size=1, max_size=8))
def test_holm_is_conservative_bounded_and_order_preserving(p: list) -> None:
    from src.optimization.benchmark_stats import holm_adjust

    adj = holm_adjust(p)
    assert np.all(adj >= np.asarray(p) - 1e-15) and np.all(adj <= 1.0)
    order = np.argsort(p)
    assert np.all(np.diff(adj[order]) >= -1e-15)


@settings(max_examples=50, deadline=None)
@given(
    a=st.lists(st.floats(-10, 10), min_size=2, max_size=30),
    b=st.lists(st.floats(-10, 10), min_size=2, max_size=30),
)
def test_vargha_delaney_a12(a: list, b: list) -> None:
    from src.optimization.benchmark_stats import vargha_delaney_a12

    assert vargha_delaney_a12(a, a) == pytest.approx(0.5)
    assert vargha_delaney_a12(a, b) + vargha_delaney_a12(b, a) == pytest.approx(1.0)
    assert vargha_delaney_a12([x + 100 for x in a], b) == pytest.approx(1.0)


def test_normalized_hv_of_ideal_point_is_one_and_outside_points_score_zero() -> None:
    from src.optimization.benchmark_stats import normalized_hv

    ideal, ref = np.array([0.1, 1.0, -1500.0]), np.array([0.3, 1.12, -100.0])
    assert normalized_hv(ideal[None, :], ideal, ref) == pytest.approx(1.0)
    assert normalized_hv(np.array([[0.2, 1.13, -800.0]]), ideal, ref) == 0.0
    assert normalized_hv(np.empty((0, 3)), ideal, ref) == 0.0


@settings(max_examples=20, deadline=None)
@given(seed=st.integers(0, 10_000), scale=st.floats(0.1, 100.0), shift=st.floats(-50.0, 50.0))
def test_normalized_hv_is_invariant_to_affine_rescaling(
    seed: int, scale: float, shift: float
) -> None:
    from src.optimization.benchmark_stats import normalized_hv

    rng = np.random.default_rng(seed)
    f = rng.uniform(0, 1, size=(15, 3))
    ideal, ref = np.zeros(3), np.full(3, 1.1)
    assert normalized_hv(
        scale * f + shift, scale * ideal + shift, scale * ref + shift
    ) == pytest.approx(normalized_hv(f, ideal, ref), rel=1e-9)


@settings(max_examples=20, deadline=None)
@given(seed=st.integers(0, 10_000))
def test_anytime_hv_of_the_feasible_archive_never_decreases(seed: int) -> None:
    from src.optimization.benchmark_stats import anytime_hv

    rng = np.random.default_rng(seed)
    f = rng.uniform(0, 1.2, size=(120, 3))
    cv = (rng.random(120) < 0.3).astype(float)
    budgets = [10, 30, 60, 120]
    hv = anytime_hv(f, cv, budgets, np.zeros(3), np.full(3, 1.1))
    assert len(hv) == len(budgets)
    assert np.all(np.diff(hv) >= -1e-12)
    assert hv[0] >= 0.0 and hv[-1] <= 1.0


# ---------------------------------------------------------------- C18: FEA-in-the-loop candidate filter


@settings(max_examples=40, deadline=None)
@given(u=st.lists(st.floats(0.0, 1.0), min_size=4, max_size=4))
def test_geometric_feasibility_matches_the_optimizer_constraints(u: list) -> None:
    """The analytic filter used before any FEA call equals NSGA2Optimizer's g0-g3 (g4-g6 depend on responses)."""
    from src.optimization.benchmark_stats import geometric_violation
    from src.optimization.nsga2_optimizer import DesignVariableBounds

    b = DesignVariableBounds()
    lo, hi = b.lower_bounds().astype(float), b.upper_bounds().astype(float)
    x = lo + np.asarray(u) * (hi - lo)
    theta, t, ln, h = x
    r = math.radians(theta)
    expected = (
        (h - (ln * math.sin(r) + t) > 0.0)
        and t >= 0.5
        and 2 * ln * math.cos(r) - 2 * t >= 1.5
        and theta >= 45.0
    )
    assert (geometric_violation(x[None, :])[0] == 0.0) == expected


# ---------------------------------------------------------------- F3-Revision: tolerance sensitivity and replicates


def test_tolerance_grid_covers_the_l_pbf_tolerances_around_x_star() -> None:
    """35 unique feasible designs: the 21 F3 tolerance designs, a 9-point t sweep, and (F7-T01) a d_h sweep that
    crosses the finite-wall boundary h - 2 l sin(theta) - t = 0 from below to > +0.20 mm, with a t sweep beyond it."""
    from scripts.run_f3_xstar_tolerance_sensitivity import crossing_clearance_mm, tolerance_grid
    from src.optimization.benchmark_stats import geometric_violation

    xs = np.array([48.556339, 0.615922, 9.246588, 13.833961])
    grid = tolerance_grid(xs)
    deltas = np.array([g["delta"] for g in grid])
    assert len(grid) == len({tuple(np.round(d, 9)) for d in deltas}) == 35
    assert np.all(deltas[0] == 0.0) and grid[0]["kind"] == "nominal"
    assert np.allclose(np.abs(deltas[:21]).max(axis=0), [2.0, 0.08, 0.1, 0.1])
    c = crossing_clearance_mm(
        np.array([g["x"] for g in grid if g["kind"] == "finite_wall_boundary"])
    )
    assert c.min() < 0.0 < c.max() and c.max() > 0.20
    assert np.all(
        crossing_clearance_mm(np.array([g["x"] for g in grid if g["kind"] == "noncrossing_t"]))
        > 0.20
    )
    assert sorted(
        round(g["x"][1] - xs[1], 9)
        for g in grid
        if g["delta"][0] == g["delta"][2] == g["delta"][3] == 0.0
    ) == [-0.08, -0.06, -0.04, -0.02, 0.0, 0.02, 0.04, 0.06, 0.08]
    x = np.array([g["x"] for g in grid])
    np.testing.assert_allclose(x, xs + deltas)
    assert np.all(geometric_violation(x) == 0.0)


def test_crossing_margin_moves_as_expected_under_l_and_h_steps() -> None:
    """h/l - 2 sin(theta) grows with h and falls with l and theta."""
    from src.neural.baselines import regime_feature

    xs = np.array([[48.556339, 0.615922, 9.246588, 13.833961]])
    f0 = regime_feature(xs)[0]
    assert regime_feature(xs + [0, 0, 0, 0.1])[0] > f0 > regime_feature(xs + [0, 0, 0.1, 0])[0]
    assert regime_feature(xs + [1.0, 0, 0, 0])[0] < f0


def test_mean_ci95_matches_the_student_t_interval() -> None:
    from scipy import stats

    from scripts.run_f3_c16_replicate_ablation import mean_ci95

    v = [1.0, 2.0, 4.0, 3.0, 5.0]
    lo, hi = stats.t.interval(0.95, len(v) - 1, loc=np.mean(v), scale=stats.sem(v))
    r = mean_ci95(v)
    assert r["mean"] == pytest.approx(3.0) and r["n"] == 5
    assert (r["ci95_low"], r["ci95_high"]) == (pytest.approx(lo), pytest.approx(hi))
    assert r["std"] == pytest.approx(np.std(v, ddof=1))


def test_replicate_seeds_are_disjoint_from_the_ablation_seeds() -> None:
    from scripts.run_f3_c16_replicate_ablation import replicate_seeds

    seeds = [s for r in range(5) for s in replicate_seeds(r)]
    assert len(seeds) == len(set(seeds)) == 50
    assert min(seeds) >= 10  # seeds 0-9 are the single-replicate ablation


def test_monotonicity_statistics_on_a_monotone_and_a_reversed_dataset() -> None:
    from scripts.run_f3_c16_ablation import monotonicity_in_data

    rho = np.linspace(0.1, 2.0, 10)  # steps of 0.21 in rho and about 0.35 standard deviations in f1
    x = np.column_stack([np.zeros((10, 4)), rho])
    up = monotonicity_in_data(x, np.column_stack([1000 * rho, rho, rho]))
    down = monotonicity_in_data(x, np.column_stack([-1000 * rho, rho, rho]))
    assert (
        up["fraction_pairs_f1_decreasing_with_rho"] == 0.0
        and down["fraction_pairs_f1_decreasing_with_rho"] == 1.0
    )
    assert (
        up["fraction_sorted_steps_penalized"] == 0.0
        and down["fraction_sorted_steps_penalized"] == 1.0
    )
    assert up["n_rho_star_above_1"] == int((rho > 1).sum())


@settings(max_examples=50, deadline=None)
@given(n=st.integers(20, 200), alpha=st.sampled_from([0.05, 0.1, 0.2]), seed=st.integers(0, 10_000))
def test_conformal_quantile_is_the_finite_sample_order_statistic(
    n: int, alpha: float, seed: int
) -> None:
    """F7-T03 (G4): q is the ceil((n+1)(1-alpha))-th smallest normalized score, so at least that many calibration
    points lie inside mu +- q sd; q scales with sd (normalized scores) and is invariant to shifting mu and y."""
    from src.neural.baselines import conformal_quantile

    rng = np.random.default_rng(seed)
    mu, sd = rng.normal(size=(n, 2)), rng.uniform(0.5, 2.0, (n, 2))
    y = mu + sd * rng.standard_t(4, size=(n, 2))
    q = conformal_quantile(y, mu, sd, alpha)
    k = int(np.ceil((n + 1) * (1 - alpha)))
    # compare normalized scores: |y - mu| <= q sd can miss the defining point itself by one ulp of (a / sd) sd
    assert np.all((np.abs(y - mu) / sd <= q).sum(axis=0) >= k)
    np.testing.assert_allclose(conformal_quantile(y + 3.0, mu + 3.0, sd, alpha), q)
    np.testing.assert_allclose(conformal_quantile(2.0 * y, 2.0 * mu, 2.0 * sd, alpha), q)


def test_conformal_quantile_rejects_too_small_calibration_sets() -> None:
    from src.neural.baselines import conformal_quantile

    with pytest.raises(ValueError):
        conformal_quantile(
            np.zeros((10, 1)), np.zeros((10, 1)), np.ones((10, 1)), alpha=0.05
        )  # needs n >= 19


def test_external_domains_split_crossing_cells_and_neighbours() -> None:
    """F7-T03 (G4): crossing cells by the finite-wall clearance h - 2 l sin(theta) - t <= 0; 10 nearest to x*."""
    from scripts.run_f3_c16_ablation import external_domains

    xs = np.array([[48.556, 0.616, 9.247, 13.834, 0.0]])
    xe = np.array([[48.556, 0.616, 9.247, 13.834 + d, 0.0] for d in np.linspace(-1.0, 1.0, 21)])
    dom = external_domains(xe, xs)
    clearance = xe[:, 3] - 2 * xe[:, 2] * np.sin(np.radians(xe[:, 0])) - xe[:, 1]
    np.testing.assert_array_equal(dom["external_crossing_cells"], clearance <= 0.0)
    assert dom["external_10_nearest_x_star"].sum() == 10 and dom["external_10_nearest_x_star"][10]
    assert dom["external_all"].all()


def test_c16_c17_artifacts_are_internally_consistent() -> None:
    """F7-T03 (C16/C17): conformal multipliers are positive and coverages are fractions of the 40 external designs
    (raw 2 sigma coverage equals the stored external 2 sigma coverage); C17 means and stds are those of the stored runs."""
    import json
    from pathlib import Path

    p = Path(__file__).resolve().parent.parent / "data" / "processed"
    c16 = json.loads((p / "f3_c16_surrogate_ablation.json").read_text())
    n_ext = c16["n_external"]
    for v in c16["variants"].values():
        cal = v["calibration"]
        assert cal["raw_coverage_2sigma"] == v["external_coverage_2sigma"]
        for target, q in cal["validation_conformal_q"].items():
            assert 0.0 < q["min"] <= q["mean"] <= q["max"]
            assert 0.0 <= cal["validation_conformal_external_coverage"][target]["mean"] <= 1.0
            assert (cal["external_cross_conformal_coverage"][target] * n_ext) == pytest.approx(
                round(cal["external_cross_conformal_coverage"][target] * n_ext), abs=1e-9
            )
        assert v["f1_bias_domains"]["external_all"]["n"] == n_ext
    c17 = json.loads((p / "f3_c17_benchmark.json").read_text())
    for row in c17["summary"]:
        runs = np.asarray(c17["per_run_hv_norm_final"][row["algorithm"]])
        assert len(runs) == row["n_runs"] >= 10
        assert row["hv_norm_final_mean"] == pytest.approx(runs.mean(), rel=1e-12)
        assert row["hv_norm_final_std"] == pytest.approx(runs.std(ddof=1), rel=1e-9)
        assert np.all((runs > 0.0) & (runs <= 1.0))


def test_c18_completed_seeds_counts_only_leading_seeds_with_both_routes_finished(
    tmp_path, monkeypatch
) -> None:
    """F7-T04: the partial C18 report uses seeds 0 .. k-1 whose BO reached N_ITER and whose surrogate CSV exists."""
    import pandas as pd

    import scripts.run_f3_c18_fea_bo as c18

    monkeypatch.setattr(c18, "RUNS", tmp_path)
    pd.DataFrame({"iteration": [0, c18.N_ITER]}).to_csv(c18._bo_csv(0), index=False)
    pd.DataFrame({"x": [1]}).to_csv(c18._sur_csv(0), index=False)
    pd.DataFrame({"iteration": [0, c18.N_ITER - 1]}).to_csv(
        c18._bo_csv(1), index=False
    )  # BO still running
    pd.DataFrame({"x": [1]}).to_csv(c18._sur_csv(1), index=False)
    pd.DataFrame({"iteration": [0, c18.N_ITER]}).to_csv(
        c18._bo_csv(2), index=False
    )  # gap at seed 1: not counted
    pd.DataFrame({"x": [1]}).to_csv(c18._sur_csv(2), index=False)
    assert c18.completed_seeds(10) == 1
    assert c18.completed_seeds(0) == 0


# ---------------------------------------------------------------- tolerance summary covers only the x* tolerance runs


def test_tolerance_summary_excludes_the_boundary_sweeps() -> None:
    """The summary behind the book and the papers is taken over the 21 print-tolerance runs, not the 35-design grid."""
    import json
    from pathlib import Path

    from scripts.run_f3_xstar_tolerance_sensitivity import SWEEP_KINDS

    path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "processed"
        / "f3_xstar_tolerance_sensitivity.json"
    )
    if not path.exists():
        pytest.skip("tolerance study not run")
    d = json.loads(path.read_text(encoding="utf-8"))
    tol = [r for r in d["designs"] if r["kind"] not in SWEEP_KINDS]
    s = d["summary"]
    assert s["n_designs"] == len(tol) < s["n_designs_total"] == len(d["designs"])
    assert s["f1_min_hz"] == min(r["f1_hz"] for r in tol) > 0.9 * s["f1_nominal_hz"]
    assert s["ms_yield_min"] == min(r["ms_yield"] for r in tol)
