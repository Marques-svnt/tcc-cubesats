"""F3 / C16: surrogate ablation (physics priors, regime feature) and baselines on identical splits.

Data base (F7-T03): the 230-row DoE, the external set (40) and x* (FUV v3.0) all use the F7-T01 converged
panel C^H (RVE 96, jitter seed 0, eps 1e-5). f1 bias in three domains: at x* (vs. FUV v3.0; FUV v2.1 and v2
kept as history), on the crossing-cell subset (finite-wall clearance h - 2 l sin(theta) - t <= 0) and the 10
nearest neighbours of x* in the external set, and over the whole external set.
Calibration: raw +-2 sigma coverage of the ensemble, split-conformal +-q sigma (alpha = 0.05) with q from each
seed's Validation split (ensemble mean and spread; the other members trained on part of it, so this q is
optimistic) and an exact 2-fold cross-conformal check on the external set (calibrate on one half, cover the other).

Phases (resumable; each job writes its own JSON under data/processed/f3_c16_runs/):
    train     10 seeds x every variant; seed s fixes the 70/15/15 split for all variants,
              checkpoints/hyperparameters chosen on Validation only, Test evaluated once
    optimize  NSGA-II (40 x 25, seed 42) + TOPSIS on each variant's 10-seed ensemble mean
    fea       16x32 / C^H-48 FEA of each variant's own optimum
    report    aggregate -> data/processed/f3_c16_surrogate_ablation.json (needs the external set)
Usage: python -m scripts.run_f3_c16_ablation [phase ...] (default: all)
"""

import json
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from src.neural.baselines import conformal_quantile, fit_baseline, interval_coverage, regime_feature
from src.neural.surrogate_model import (
    CubeSatSurrogateResNet,
    MLPSurrogate,
    SurrogateDatasetScaler,
    compute_regression_metrics,
    train_surrogate_model,
)
from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS = P / "f3_c16_runs"
MODELS = ROOT / "models" / "f3_c16"
OUT = P / "f3_c16_surrogate_ablation.json"
N_SEEDS = 10
TRAIN = {"epochs": 600, "batch_size": 16, "lr": 2e-3}  # same recipe as scripts/run_t06_retrain_and_optimize.py

# name -> (kind, options). Effective lambda_GA = lambda_phys (0.15) x ga_weight.
VARIANTS: dict[str, tuple[str, dict[str, Any]]] = {
    "resnet_ga0_mono0": ("nn", {"ga_weight": 0.0, "lambda_mono": 0.0}),
    "resnet_ga0_mono0.1": ("nn", {"ga_weight": 0.0, "lambda_mono": 0.1}),
    "resnet_ga0.0075_mono0": ("nn", {"ga_weight": 0.05, "lambda_mono": 0.0}),
    "resnet_ga0.0075_mono0.1": ("nn", {"ga_weight": 0.05, "lambda_mono": 0.1}),  # production recipe
    "resnet_ga0.15_mono0": ("nn", {"ga_weight": 1.0, "lambda_mono": 0.0}),
    "resnet_ga0.15_mono0.1": ("nn", {"ga_weight": 1.0, "lambda_mono": 0.1}),
    "resnet_ga0_mono0_regime": ("nn", {"ga_weight": 0.0, "lambda_mono": 0.0, "regime": True}),
    "resnet_ga0.0075_mono0.1_regime": ("nn", {"ga_weight": 0.05, "lambda_mono": 0.1, "regime": True}),
    "mlp_ga0_mono0": ("nn", {"ga_weight": 0.0, "lambda_mono": 0.0, "architecture": "mlp"}),
    "gp": ("sk", {}),
    "rf": ("sk", {}),
    "prs": ("sk", {}),
}


def _init_worker() -> None:
    from threadpoolctl import threadpool_limits

    threadpool_limits(limits=1)
    torch.set_num_threads(1)


def split_indices(n: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The 70/15/15 split of ``train_surrogate_model`` for this seed."""
    np.random.seed(seed)
    idx = np.random.permutation(n)
    return tuple(np.split(idx, [int(n * 0.70), int(n * 0.70) + int(n * 0.15)]))  # type: ignore[return-value]


def x_star_input() -> tuple[np.ndarray, dict]:
    """Surrogate input row of x* (FUV v2 / v2.1 geometry) and its FEA references."""
    from src.core.geometry import calculate_relative_density

    val = json.loads((P / "t06_optimization_validation.json").read_text(encoding="utf-8"))
    v21 = json.loads((P / "x_star_fuv_v21.json").read_text(encoding="utf-8"))
    v30 = json.loads((P / "x_star_fuv_v30.json").read_text(encoding="utf-8"))
    g = val["x_star"]
    rho = calculate_relative_density(g["theta_deg"], g["thickness_t"], g["length_l"], g["height_h"])
    row = np.array([[g["theta_deg"], g["thickness_t"], g["length_l"], g["height_h"], rho]], dtype=np.float32)
    keys = ("first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms")
    return row, {"fuv_v30_converged_c_h": {k: v30["fea"][k] for k in keys},  # same base as the DoE (primary)
                 "history_fuv_v21_rve192_eps1e-3": {k: v21["fea"][k] for k in keys},
                 "history_fuv_v2_rve48_regular": {k: val["scikit_fem_16x32"][k] for k in keys}}


def external_domains(xe: np.ndarray, xs: np.ndarray, n_near: int = 10) -> dict[str, np.ndarray]:
    """Row masks of the external set: all, crossing cells (finite-wall clearance <= 0), the n_near closest to x*."""
    clearance = xe[:, 3] - 2.0 * xe[:, 2] * np.sin(np.radians(xe[:, 0])) - xe[:, 1]
    d = np.linalg.norm((xe[:, :4] - xs[0, :4]) / np.array([35.0, 0.8, 6.0, 12.0]), axis=1)  # DoE ranges
    near = np.zeros(len(xe), bool)
    near[np.argsort(d)[:n_near]] = True
    return {"external_all": np.ones(len(xe), bool), "external_crossing_cells": clearance <= 0.0,
            f"external_{n_near}_nearest_x_star": near}


def bias_stats(pred: np.ndarray, ref: np.ndarray) -> dict[str, float]:
    """Mean, median and mean absolute relative error pred / ref - 1."""
    r = pred / ref - 1.0
    return {"n": int(len(r)), "mean": float(r.mean()), "median": float(np.median(r)), "mean_abs": float(np.abs(r).mean())}


def conformal_report(members: list["Member"], x: np.ndarray, y: np.ndarray, xe: np.ndarray, ye: np.ndarray,
                     ext_ids: np.ndarray, alpha: float = 0.05) -> dict[str, Any]:
    """Raw and split-conformal coverage of the ensemble on the external set (see module docstring)."""
    tgt = ("first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms")
    mu_e, sd_e, _ = ensemble_predict(members, xe)
    q_seed, cov_seed = [], []
    for s in range(N_SEEDS):
        _, va, _ = split_indices(len(x), s)
        mu_v, sd_v, _ = ensemble_predict(members, x[va])
        q = conformal_quantile(y[va], mu_v, sd_v, alpha)
        q_seed.append(q)
        cov_seed.append(interval_coverage(ye, mu_e, q * sd_e, 1.0))
    halves = [ext_ids % 2 == 0, ext_ids % 2 == 1]
    cross = np.zeros(len(tgt))
    for cal, test in (halves, halves[::-1]):
        q = conformal_quantile(ye[cal], mu_e[cal], sd_e[cal], alpha)
        cross += interval_coverage(ye[test], mu_e[test], q * sd_e[test], 1.0) * test.sum() / len(ye)
    q_seed, cov_seed = np.array(q_seed), np.array(cov_seed)
    return {"alpha": alpha, "raw_coverage_2sigma": dict(zip(tgt, interval_coverage(ye, mu_e, sd_e, 2.0).tolist(), strict=True)),
            "validation_conformal_q": {k: {"mean": float(q_seed[:, i].mean()), "min": float(q_seed[:, i].min()),
                                           "max": float(q_seed[:, i].max())} for i, k in enumerate(tgt)},
            "validation_conformal_external_coverage": {k: _stats(cov_seed[:, i].tolist()) for i, k in enumerate(tgt)},
            "external_cross_conformal_coverage": dict(zip(tgt, cross.tolist(), strict=True))}


def _features(x: np.ndarray, regime: bool) -> np.ndarray:
    return np.column_stack([x, regime_feature(x)]).astype(np.float32) if regime else np.asarray(x, dtype=np.float32)


class Member:
    """One trained seed of a variant; ``predict`` maps raw [theta, t, l, h, rho] rows to (mean, std)."""

    def __init__(self, variant: str, seed: int) -> None:
        kind, opt = VARIANTS[variant]
        self.kind, self.regime = kind, bool(opt.get("regime", False))
        if kind == "nn":
            d = 6 if self.regime else 5
            self.model = (MLPSurrogate(d, 3, 64, 3) if opt.get("architecture") == "mlp"
                          else CubeSatSurrogateResNet(d, 3, 64, 2))
            self.model.load_state_dict(torch.load(MODELS / f"{variant}_s{seed}.pt", weights_only=True))
            self.model.eval()
            self.scaler = SurrogateDatasetScaler.load_json(MODELS / f"{variant}_s{seed}.json")
        else:  # deterministic refit (cheap) instead of pickling sklearn objects
            x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
            tr, va, _ = split_indices(len(x), seed)
            self.model = fit_baseline(variant, x[tr], y[tr], x[va], y[va], seed=seed)

    def predict(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if self.kind == "nn":
            z = self.scaler.transform_x(_features(x, self.regime))
            with torch.no_grad():
                mu = self.scaler.inverse_transform_y(self.model(torch.from_numpy(z).float()).numpy())
            return mu.astype(np.float64), np.zeros_like(mu, dtype=np.float64)
        return self.model.predict(x)


def ensemble_predict(members: list[Member], x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mixture mean, mixture std sqrt(mean(sd_i^2) + var_i(mu_i)) and the member means (S, N, 3)."""
    out = [m.predict(x) for m in members]
    mus, sds = np.stack([o[0] for o in out]), np.stack([o[1] for o in out])
    return mus.mean(0), np.sqrt((sds**2).mean(0) + mus.var(0)), mus


class EnsembleModule:
    """Callable used by NSGA2Optimizer (raw inputs, identity scaler) returning the ensemble mean."""

    def __init__(self, members: list[Member]) -> None:
        self.members = members

    def __call__(self, x: torch.Tensor) -> torch.Tensor:
        return torch.from_numpy(ensemble_predict(self.members, x.numpy())[0]).float()


def _metrics(y: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    return compute_regression_metrics(np.column_stack([y, y[:, 2] / 14.1]), np.column_stack([pred, pred[:, 2] / 14.1]))


def _train_job(args: tuple[str, int]) -> str:
    variant, seed = args
    path = RUNS / f"train_{variant}_s{seed}.json"
    if path.exists():
        return variant
    kind, opt = VARIANTS[variant]
    x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
    tr, va, te = split_indices(len(x), seed)
    rec: dict[str, Any] = {"variant": variant, "seed": seed}
    if kind == "nn":
        model, scaler, hist = train_surrogate_model(
            _features(x, opt.get("regime", False)), y, random_seed=seed, device="cpu",
            ga_weight=opt["ga_weight"], lambda_mono=opt["lambda_mono"], lambda_phys=0.15,
            architecture=opt.get("architecture", "resnet"), **TRAIN)
        if hist["split_indices"]["test"] != te.tolist():
            raise RuntimeError("split mismatch between train_surrogate_model and split_indices")
        MODELS.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), MODELS / f"{variant}_s{seed}.pt")
        scaler.save_json(MODELS / f"{variant}_s{seed}.json")
        rec.update(best_epoch=hist["best_epoch"], effective_lambda_ga=0.15 * opt["ga_weight"], lambda_mono=opt["lambda_mono"])
    member = Member(variant, seed)
    if kind == "sk":
        rec["hyperparameters"] = member.model.hyperparameters
    rec["test_metrics"] = _metrics(y[te], member.predict(x[te])[0])
    RUNS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    logger.info("trained %s seed %d: test R2 f1 %.3f", variant, seed, rec["test_metrics"]["r2_f1"])
    return variant


def _optimize_job(variant: str) -> str:
    path = RUNS / f"optimum_{variant}.json"
    if path.exists():
        return variant
    from src.optimization.nsga2_optimizer import NSGA2Optimizer, select_best_flight_design_topsis

    members = [Member(variant, s) for s in range(N_SEEDS)]
    opt = NSGA2Optimizer(population_size=40, num_generations=25, random_seed=42)
    opt.surrogate_model = EnsembleModule(members)
    opt.surrogate_scaler = SurrogateDatasetScaler(np.zeros(5), np.ones(5), np.zeros(3), np.ones(3), [], [])
    pareto, _ = opt.run_optimization()
    best = select_best_flight_design_topsis(pareto)
    g = [float(v) for v in best.variables]
    _, sd, _ = ensemble_predict(members, np.array([[*g, best.relative_density]]))
    rec = {"variant": variant, "x": dict(zip(("theta_deg", "thickness_t", "length_l", "height_h"), g, strict=True)),
           "pareto_size": len(pareto), "surrogate_mass_kg": best.total_mass_kg,
           "surrogate": {"first_natural_freq_hz": best.f1_hz, "peak_3sigma_stress_mpa": best.peak_stress_mpa,
                         "payload_grms": best.payload_grms},
           "ensemble_std": dict(zip(("first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms"), sd[0].tolist(), strict=True)),
           "regime_feature": float(regime_feature(np.array([g]))[0])}
    path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    logger.info("optimum %s: %s", variant, rec["x"])
    return variant


def _fea_job(variant: str) -> str:
    path = RUNS / f"fea_{variant}.json"
    if path.exists():
        return variant
    from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design

    g = json.loads((RUNS / f"optimum_{variant}.json").read_text(encoding="utf-8"))["x"]
    fea = evaluate_chassis_design(g["theta_deg"], g["thickness_t"], g["length_l"], g["height_h"],
                                  n_div_xy=16, n_div_z=32, homogenization_mesh=96)
    path.write_text(json.dumps({"variant": variant, "fea_16x32_converged_c_h": fea}, indent=2), encoding="utf-8")
    return variant


def monotonicity_in_data(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """How often the FEA data themselves violate 'f1 grows with the analytical density rho*' (input column 4)."""
    rho, f1 = x[:, 4].astype(np.float64), y[:, 0].astype(np.float64)
    d_rho, d_f1 = rho[None, :] - rho[:, None], f1[None, :] - f1[:, None]
    pairs = d_rho > 0.02
    order = np.argsort(rho)
    step_rho, step_z = np.diff(rho[order]), np.diff(f1[order]) / f1.std()
    adj = step_rho > 0.02
    return {"rho_star_max": float(rho.max()), "n_rho_star_above_1": int((rho > 1.0).sum()),
            "fraction_pairs_f1_decreasing_with_rho": float((d_f1[pairs] < 0).mean()),
            "fraction_sorted_steps_penalized": float((step_z[adj] < -0.10).mean()), "n_sorted_steps": int(adj.sum())}


def _stats(vals: list[float]) -> dict[str, float]:
    return {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1))}


def report() -> dict:
    """Aggregates all phases with the external set and the x* references."""
    x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
    ext = pd.read_csv(P / "f3_external_test_fea.csv").sort_values("sample_id")
    if len(ext) != 40:
        raise RuntimeError(f"external set incomplete: {len(ext)} rows")
    xe = ext[["theta_deg", "thickness_t", "length_l", "height_h", "relative_density"]].to_numpy(np.float32)
    ye = ext[["first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms"]].to_numpy(np.float64)
    xs, refs = x_star_input()
    tgt = ("first_natural_freq_hz", "peak_3sigma_stress_mpa", "payload_grms")
    domains = external_domains(xe, xs)
    out: dict[str, Any] = {
        "data_base": "DoE (230), external set (40, LHS seed 2026) and x* FUV v3.0: 16x32 chassis, F7-T01 converged C^H "
                     "(RVE 96, jitter seed 0, eps 1e-5)",
        "protocol": "seed s = 0..9 fixes the 70/15/15 split (161/34/35) for every variant; NN checkpoint and baseline "
                    "hyperparameters selected on Validation only; Test once per seed; ensemble = mean of the 10 seeds",
        "training_recipe_nn": TRAIN,
        "effective_lambda_ga_note": "effective lambda_GA = lambda_phys (0.15) x ga_weight; production 0.15 x 0.05 = 0.0075",
        "n_external": int(len(ext)),
        "external_domain_sizes": {k: int(m.sum()) for k, m in domains.items()},
        "x_star": {"input": xs[0].tolist(), "fea": refs},
        "doe_coverage": {
            "n_theta_45_52": int((x[:, 0] <= 52.0).sum()), "n_total": int(len(x)),
            "uniform_expected_fraction_theta_45_52": 7.0 / 35.0,
            "n_regime_margin_abs_lt_0.05": int((np.abs(regime_feature(x)) < 0.05).sum()),
            "n_crossing_regime_feature_lt_0": int((regime_feature(x) < 0).sum()),
            "x_star_regime_feature": float(regime_feature(xs)[0]),
            **monotonicity_in_data(x, y),
            "n_within_5pct_box_of_x_star": int(np.all(np.abs((x[:, :4] - xs[0, :4]) / (np.array([35, 0.8, 6, 12]))) < 0.05, axis=1).sum()),
        },
        "variants": {},
    }
    for v in VARIANTS:
        runs = [json.loads((RUNS / f"train_{v}_s{s}.json").read_text(encoding="utf-8")) for s in range(N_SEEDS)]
        members = [Member(v, s) for s in range(N_SEEDS)]
        mu_e, sd_e, mus_e = ensemble_predict(members, xe)
        mu_x, sd_x, mus_x = ensemble_predict(members, xs)
        opt = json.loads((RUNS / f"optimum_{v}.json").read_text(encoding="utf-8"))
        fea = json.loads((RUNS / f"fea_{v}.json").read_text(encoding="utf-8"))["fea_16x32_converged_c_h"]
        keys = [k for k in runs[0]["test_metrics"] if k.startswith(("r2_", "nrmse_"))]
        rec = {
            "test_per_seed": {k: _stats([r["test_metrics"][k] for r in runs]) for k in keys},
            "external_ensemble": _metrics(ye, mu_e),
            "external_members": {k: _stats([_metrics(ye, mus_e[s])[k] for s in range(N_SEEDS)]) for k in ("r2_f1", "r2_stress", "r2_grms", "nrmse_f1_percent")},
            "external_coverage_1sigma": dict(zip(tgt, interval_coverage(ye, mu_e, sd_e, 1.0).tolist(), strict=True)),
            "external_coverage_2sigma": dict(zip(tgt, interval_coverage(ye, mu_e, sd_e, 2.0).tolist(), strict=True)),
            "external_mean_std_over_abs_error": dict(zip(tgt, (sd_e.mean(0) / np.abs(ye - mu_e).mean(0)).tolist(), strict=True)),
            "x_star_prediction": dict(zip(tgt, mu_x[0].tolist(), strict=True)),
            "x_star_ensemble_std": dict(zip(tgt, sd_x[0].tolist(), strict=True)),
            "x_star_member_f1_range_hz": [float(mus_x[:, 0, 0].min()), float(mus_x[:, 0, 0].max())],
            "x_star_bias": {base: {k: mu_x[0][i] / ref[k] - 1.0 for i, k in enumerate(tgt)} for base, ref in refs.items()},
            "f1_bias_domains": {"x_star_fuv_v30": float(mu_x[0, 0] / refs["fuv_v30_converged_c_h"]["first_natural_freq_hz"] - 1.0),
                                **{name: bias_stats(mu_e[m, 0], ye[m, 0]) for name, m in domains.items()}},
            "calibration": conformal_report(members, x, y, xe, ye, ext["sample_id"].to_numpy()),
            "own_optimum": {**opt, "fea_16x32_converged_c_h": {k: fea[k] for k in (*tgt, "m_structural_kg", "transmissibility_ratio")},
                            "bias": {k: opt["surrogate"][k] / fea[k] - 1.0 for k in tgt},
                            "mass_bias": opt["surrogate_mass_kg"] / fea["m_structural_kg"] - 1.0},
        }
        if VARIANTS[v][0] == "nn":
            rec["best_epoch"] = _stats([r["best_epoch"] for r in runs])
        else:
            rec["hyperparameters_per_seed"] = [r["hyperparameters"] for r in runs]
        out["variants"][v] = rec
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)
    return out


def main(phases: list[str], workers: int = 5) -> None:
    """Runs the requested phases in order."""
    RUNS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        if "train" in phases:
            jobs = [(v, s) for v in VARIANTS for s in range(N_SEEDS)]
            for i, _ in enumerate(pool.map(_train_job, jobs), 1):
                if i % 10 == 0:
                    logger.info("train %d/%d", i, len(jobs))
        if "optimize" in phases:
            list(pool.map(_optimize_job, VARIANTS))
        if "fea" in phases:
            list(pool.map(_fea_job, VARIANTS))
    if "report" in phases:
        report()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    _init_worker()
    args = [a for a in sys.argv[1:] if not a.isdigit()] or ["train", "optimize", "fea", "report"]
    main(args, *(int(a) for a in sys.argv[1:] if a.isdigit()))
