"""F3-Revision: K = 5 independent replicates of the 10-seed ensembles for the central ablation variants.

Variants: effective lambda_GA in {0, 0.0075} x lambda_mono in {0, 0.1} (PG-ResNet, production recipe).
Replicate r uses seeds 10 + 10 r ... 19 + 10 r (disjoint from the seeds 0-9 of the single-replicate
ablation); each seed fixes its own 70/15/15 split, so replicates differ in splits and initialization,
and the four variants of a replicate share the same splits (paired design).
Per variant: ensemble f1 bias at x* (vs. x* FUV v3.0, the same converged base as the DoE), on the crossing
cells and the 10 nearest neighbours of x* in the external set, and over the whole external set, per replicate,
with mean, s.d. and Student-t 95% CI over the K replicates (the inferential unit); member-level statistics over
the 50 members are descriptive only (members of a replicate share the DoE: pseudo-replication, F7-T03 / G4).
Tests (lambda_mono 0.1 vs 0 at equal lambda_GA): paired t-test and Wilcoxon signed-rank on the K
ensemble biases (Wilcoxon with K = 5 cannot go below p = 0.0625 two-sided); member-level tests kept as descriptive.
Also: pooled test R^2 of the stored production ensemble (models/surrogate_ensemble), i.e. all ten
members' test predictions scored together, next to the mean of the per-seed R^2.
Checkpoints: data/processed/f3_c16_replicate_runs/<variant>_s<seed>.json. Output:
data/processed/f3_c16_replicate_ablation.json. Usage: python -m scripts.run_f3_c16_replicate_ablation [workers]
"""

import json
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import torch
from scipy import stats

from scripts.run_f3_c16_ablation import (
    TRAIN,
    VARIANTS,
    _init_worker,
    _metrics,
    external_domains,
    split_indices,
    x_star_input,
)
from src.neural.surrogate_model import compute_regression_metrics, train_surrogate_model
from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS, OUT = P / "f3_c16_replicate_runs", P / "f3_c16_replicate_ablation.json"
K = 5
CENTRAL = ["resnet_ga0_mono0", "resnet_ga0_mono0.1", "resnet_ga0.0075_mono0", "resnet_ga0.0075_mono0.1"]
PAIRS = [("resnet_ga0_mono0.1", "resnet_ga0_mono0"), ("resnet_ga0.0075_mono0.1", "resnet_ga0.0075_mono0")]


def replicate_seeds(r: int) -> list[int]:
    """Seeds of replicate r (disjoint from the ablation seeds 0-9)."""
    return list(range(10 + 10 * r, 20 + 10 * r))


def mean_ci95(values: list[float]) -> dict[str, float]:
    """Mean, sample s.d. and two-sided Student-t 95% confidence interval of the mean."""
    v = np.asarray(values, dtype=np.float64)
    half = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return {"n": int(len(v)), "mean": float(v.mean()), "std": float(v.std(ddof=1)),
            "ci95_low": float(v.mean() - half), "ci95_high": float(v.mean() + half)}


def _job(args: tuple[str, int]) -> str:
    variant, seed = args
    path = RUNS / f"{variant}_s{seed}.json"
    if path.exists():
        return path.name
    opt = VARIANTS[variant][1]
    x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
    model, scaler, hist = train_surrogate_model(x, y, random_seed=seed, device="cpu", ga_weight=opt["ga_weight"],
                                                lambda_mono=opt["lambda_mono"], lambda_phys=0.15, **TRAIN)
    xs, _ = x_star_input()
    xe, _ = _external()
    _, _, te = split_indices(len(x), seed)
    model.eval()
    with torch.no_grad():
        pred = scaler.inverse_transform_y(model(torch.from_numpy(scaler.transform_x(np.vstack([xs, xe, x[te]]))).float()).numpy())
    rec = {"variant": variant, "seed": seed, "best_epoch": hist["best_epoch"], "x_star_f1_hz": float(pred[0, 0]),
           "external_f1_hz": pred[1:1 + len(xe), 0].tolist(), "test_metrics": _metrics(y[te], pred[1 + len(xe):])}
    RUNS.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path.name


def _external() -> tuple[np.ndarray, np.ndarray]:
    """External set inputs [theta, t, l, h, rho*] and FEA f1, ordered by sample_id."""
    import pandas as pd

    ext = pd.read_csv(P / "f3_external_test_fea.csv").sort_values("sample_id")
    return (ext[["theta_deg", "thickness_t", "length_l", "height_h", "relative_density"]].to_numpy(np.float32),
            ext["first_natural_freq_hz"].to_numpy(np.float64))


def _paired(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    d = a - b
    return {"n_pairs": int(len(d)), "mean_difference_pct": float(100 * d.mean()),
            "paired_t_p": float(stats.ttest_rel(a, b).pvalue), "wilcoxon_p": float(stats.wilcoxon(a, b).pvalue)}


def stored_ensemble_pooled_r2() -> dict[str, Any]:
    """Pooled vs per-seed-mean test R^2 of the stored production ensemble (seed s = its own split)."""
    from src.agents.specialists import get_surrogate_artifacts

    ens, _ = get_surrogate_artifacts()
    x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
    ys, ps, per_seed = [], [], []
    for s, (m, sc) in enumerate(zip(ens.models, ens.scalers, strict=True)):
        te = split_indices(len(x), s)[2]
        with torch.no_grad():
            p = sc.inverse_transform_y(m(torch.from_numpy(sc.transform_x(x[te])).float()).numpy())
        ys.append(y[te])
        ps.append(p)
        per_seed.append(compute_regression_metrics(y[te], p, ["f1", "stress", "grms"]))
    pooled = compute_regression_metrics(np.vstack(ys), np.vstack(ps), ["f1", "stress", "grms"])
    keys = ("r2_f1", "r2_stress", "r2_grms")
    return {"n_test_pairs": int(sum(len(v) for v in ys)), "pooled": {k: pooled[k] for k in keys},
            "per_seed_mean": {k: float(np.mean([r[k] for r in per_seed])) for k in keys},
            "per_seed_std": {k: float(np.std([r[k] for r in per_seed], ddof=1)) for k in keys}}


def main(workers: int = 4) -> dict:
    """Trains the missing members in parallel, then aggregates."""
    jobs = [(v, s) for r in range(K) for s in replicate_seeds(r) for v in CENTRAL]
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for i, _ in enumerate(pool.map(_job, jobs), 1):
            if i % 20 == 0:
                logger.info("replicate ablation %d/%d", i, len(jobs))
    xs, refs = x_star_input()
    f_ref = refs["fuv_v30_converged_c_h"]["first_natural_freq_hz"]
    xe, ye = _external()
    domains = external_domains(xe, xs)
    load = {(v, s): json.loads((RUNS / f"{v}_s{s}.json").read_text(encoding="utf-8")) for v, s in jobs}
    member = {v: np.array([load[v, s]["x_star_f1_hz"] / f_ref - 1 for r in range(K) for s in replicate_seeds(r)]) for v in CENTRAL}
    ens = {v: np.array([np.mean([load[v, s]["x_star_f1_hz"] for s in replicate_seeds(r)]) / f_ref - 1 for r in range(K)]) for v in CENTRAL}
    ens_ext = {v: np.array([np.mean([load[v, s]["external_f1_hz"] for s in replicate_seeds(r)], axis=0) for r in range(K)]) for v in CENTRAL}
    dom_bias = {v: {name: mean_ci95([100 * float((ens_ext[v][r][m] / ye[m] - 1).mean()) for r in range(K)])
                    for name, m in domains.items()} for v in CENTRAL}
    out = {
        "protocol": f"K = {K} replicates x 10 seeds (seeds 10-59), per-seed 70/15/15 splits shared by the four variants; "
                    "ensemble = mean of the 10 members; bias = prediction / FEA - 1 at x* (FUV v3.0, converged C^H = DoE base); "
                    "inference at the replicate level (K = 5); member level descriptive (pseudo-replication)",
        "external_domain_sizes": {k: int(m.sum()) for k, m in domains.items()},
        "fea_f1_x_star_hz": f_ref, "training_recipe": TRAIN,
        "variants": {v: {"effective_lambda_ga": 0.15 * VARIANTS[v][1]["ga_weight"], "lambda_mono": VARIANTS[v][1]["lambda_mono"],
                         "ensemble_bias_per_replicate": ens[v].tolist(), "ensemble_bias_pct": mean_ci95(list(100 * ens[v])),
                         "member_bias_pct_descriptive": mean_ci95(list(100 * member[v])),
                         "ensemble_f1_bias_pct_by_external_domain": dom_bias[v],
                         "test_r2_f1": mean_ci95([load[v, s]["test_metrics"]["r2_f1"] for r in range(K) for s in replicate_seeds(r)])}
                     for v in CENTRAL},
        "tests_mono_on_vs_off": {f"{a}_vs_{b}": {"ensemble_level_k5": _paired(ens[a], ens[b]),
                                                 "member_level_50_pseudo_replicated": _paired(member[a], member[b]),
                                                 "ensemble_level_k5_external_crossing": _paired(
                                                     np.array([(ens_ext[a][r][domains["external_crossing_cells"]] / ye[domains["external_crossing_cells"]] - 1).mean() for r in range(K)]),
                                                     np.array([(ens_ext[b][r][domains["external_crossing_cells"]] / ye[domains["external_crossing_cells"]] - 1).mean() for r in range(K)]))}
                                 for a, b in PAIRS},
        "stored_production_ensemble_test_r2": stored_ensemble_pooled_r2(),
    }
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    _init_worker()
    main(*(int(a) for a in sys.argv[1:]))
