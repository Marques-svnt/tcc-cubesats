"""F3 / C18: qLogNEHVI directly on the FEA vs surrogate-assisted NSGA-II at the same FEA cost, N_SEEDS seeds (M6).

FEA base: 16x32 chassis, F7-T01 converged panel C^H (RVE 96, jitter seed 0, eps 1e-5) = the DoE base,
so both routes and the 230-row DoE are scored by the same solver. Seed s drives the Sobol design and the
candidate pool of the BO and the DoE subset and network seeds (10 s .. 10 s + 9) of the surrogate route. Objectives from the FEA:
minimize [m_structural_kg, T, -f1]; geometric constraints g0-g3 are analytic and enforced before
any FEA call (candidates outside them are never evaluated). Response constraints g4-g6 are checked
post hoc on the FEA results.
    bo         qLogNEHVI: 12 Sobol + 22 x q=4 = 100 FEA; acquisition maximized over 4096 scrambled-Sobol
               points that pass g0-g3 (optimize_acqf_discrete); GP on [-m, -T, f1], ref = C17 ref point.
    surrogate  same budget: 80 DoE rows (random subset, seed 0) -> 10-seed PG-ResNet ensemble
               (80/15 split per seed, Val checkpoint) -> NSGA-II 40 x 25 + 20 front designs spread in
               mass -> 20 FEA; the route is scored on all 100 FEA results.
    report     real normalized HV per seed (FEA objectives, C17 normalization, one ideal point common to every seed
               and route), mean +- s.d. over seeds, paired Wilcoxon (BO vs surrogate route, same seed), mean anytime
               curve of the BO, best design by TOPSIS (0.35/0.45/0.20); full 230-row DoE + x* for reference
               -> data/processed/f3_c18_fea_bo.json
Checkpoints (resumable): data/processed/f3_c18_runs/bo_seed_XX.csv, surrogate_seed_XX.csv.
Usage: python -m scripts.run_f3_c18_fea_bo [phase ...] [workers]
"""

import json
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from scripts.regenerate_real_fea_dataset import _evaluate, _init_worker
from scripts.run_f3_c17_benchmark import REF
from src.core.schemas import CubeSatFeaDatasetSchema
from src.optimization.benchmark_stats import geometric_violation, normalized_hv

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS, OUT = P / "f3_c18_runs", P / "f3_c18_fea_bo.json"
N_INIT, N_ITER, Q, N_CAND, N_SEEDS = 12, 22, 4, 4096, 10
N_DOE_SUB, N_FRONT = 80, 20
MESH = (16, 32, 96)
GEOM = ["theta_deg", "thickness_t", "length_l", "height_h"]


def _bounds() -> tuple[np.ndarray, np.ndarray]:
    from src.optimization.nsga2_optimizer import DesignVariableBounds

    b = DesignVariableBounds()
    return b.lower_bounds().astype(np.float64), b.upper_bounds().astype(np.float64)


def objectives(df: pd.DataFrame) -> np.ndarray:
    """FEA objective matrix [m, T, -f1] (minimized)."""
    return np.column_stack([df["m_structural_kg"], df["transmissibility_ratio"], -df["first_natural_freq_hz"]])


def response_ok(df: pd.DataFrame) -> np.ndarray:
    """Post-hoc g4-g6 on FEA responses (f1 >= 100 Hz, MS_yield >= 0 at 184 MPa, Steinberg D <= 0.25)."""
    f1, s = df["first_natural_freq_hz"].to_numpy(), df["peak_3sigma_stress_mpa"].to_numpy()
    n = 120.0 * f1
    d = sum(c * n / (1.2e20 * np.maximum(k * s, 1.0) ** -6.8) for c, k in ((0.683, 0.333), (0.271, 0.667), (0.0433, 1.0)))
    return (f1 >= 100.0) & (184.0 / s - 1.0 >= 0.0) & (d <= 0.25)


def _run_fea(pool: ProcessPoolExecutor, x: np.ndarray, csv: Path, tag: dict) -> None:
    """Evaluates the rows of x in parallel and appends them (with tags) to the checkpoint CSV."""
    rows = list(pool.map(_evaluate, [(xi, MESH) for xi in x]))
    df = CubeSatFeaDatasetSchema.validate(pd.DataFrame(rows)).assign(**tag)
    df.to_csv(csv, mode="a", header=not csv.exists(), index=False)


def _bo_csv(seed: int) -> Path:
    return RUNS / f"bo_seed_{seed:02d}.csv"


def _sur_csv(seed: int) -> Path:
    return RUNS / f"surrogate_seed_{seed:02d}.csv"


def candidate_pool(seed: int) -> np.ndarray:
    """Scrambled-Sobol points in the design box that pass g0-g3."""
    lb, ub = _bounds()
    x = lb + torch.quasirandom.SobolEngine(4, scramble=True, seed=seed).draw(N_CAND).double().numpy() * (ub - lb)
    return x[geometric_violation(x) == 0.0]


def run_bo(pool: ProcessPoolExecutor, seed: int) -> None:
    """qLogNEHVI loop on the FEA; resumes from the evaluations CSV of this seed."""
    from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
    from botorch.fit import fit_gpytorch_mll
    from botorch.models import SingleTaskGP
    from botorch.models.transforms.outcome import Standardize
    from botorch.optim import optimize_acqf_discrete
    from botorch.sampling import SobolQMCNormalSampler
    from gpytorch.mlls import ExactMarginalLogLikelihood

    lb, ub = _bounds()
    cand = candidate_pool(seed)
    csv = _bo_csv(seed)
    logger.info("C18 seed %d candidate pool: %d of %d Sobol points pass g0-g3", seed, len(cand), N_CAND)
    if not csv.exists():
        _run_fea(pool, cand[:N_INIT], csv, {"iteration": 0})
    while (it := int(pd.read_csv(csv)["iteration"].max())) < N_ITER:
        df = pd.read_csv(csv)
        xu = torch.from_numpy((df[GEOM].to_numpy() - lb) / (ub - lb))
        y = torch.from_numpy(-objectives(df))
        torch.manual_seed(1000 * seed + it)
        model = SingleTaskGP(xu, y, outcome_transform=Standardize(m=3))
        fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood, model))
        acq = qLogNoisyExpectedHypervolumeImprovement(
            model=model, ref_point=(-REF).tolist(), X_baseline=xu, prune_baseline=True,
            sampler=SobolQMCNormalSampler(sample_shape=torch.Size([128]), seed=1000 * seed + it))
        seen = {tuple(np.round(r, 9)) for r in df[GEOM].to_numpy()}
        free = np.array([c for c in cand if tuple(np.round(c, 9)) not in seen])
        pick, _ = optimize_acqf_discrete(acq, q=Q, choices=torch.from_numpy((free - lb) / (ub - lb)))
        x_new = lb + pick.numpy() * (ub - lb)
        _run_fea(pool, x_new, csv, {"iteration": it + 1})
        logger.info("C18 seed %d BO iteration %d/%d: %d FEA", seed, it + 1, N_ITER, len(df) + Q)


def run_surrogate_route(pool: ProcessPoolExecutor, seed: int) -> None:
    """Surrogate route with the same FEA budget (80 DoE rows reused + 20 front validations)."""
    csv = _sur_csv(seed)
    if csv.exists():
        return
    from src.neural.surrogate_model import SurrogateEnsemble, train_surrogate_model
    from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset
    from src.optimization.nsga2_optimizer import NSGA2Optimizer

    x, y = load_real_fea_dataset(P / "real_fea_chassis_doe.csv")
    sub = np.random.default_rng(seed).choice(len(x), N_DOE_SUB, replace=False)
    members = []
    for s in range(10 * seed, 10 * seed + 10):
        m, sc, _ = train_surrogate_model(x[sub], y[sub], epochs=600, batch_size=16, lr=2e-3, random_seed=s,
                                         device="cpu", train_ratio=0.80, val_ratio=0.15)
        members.append((m.eval(), sc))
    ens = SurrogateEnsemble(members).eval()
    opt = NSGA2Optimizer(population_size=40, num_generations=25, random_seed=42 + seed)
    opt.surrogate_model, opt.surrogate_scaler = ens, ens.identity_scaler()
    pareto, _ = opt.run_optimization()
    pareto.sort(key=lambda ind: ind.total_mass_kg)
    pick = np.unique(np.linspace(0, len(pareto) - 1, min(N_FRONT, len(pareto))).round().astype(int))
    x_front = np.array([pareto[i].variables for i in pick], dtype=np.float64)
    doe = pd.read_csv(P / "real_fea_chassis_doe.csv").iloc[sub].assign(source="doe_subset")
    tmp = csv.with_suffix(".front.csv")
    tmp.unlink(missing_ok=True)  # a front interrupted mid-way is recomputed whole
    _run_fea(pool, x_front, tmp, {"source": "nsga2_front"})
    front = pd.read_csv(tmp)
    front["surrogate_f1_hz"] = [pareto[i].f1_hz for i in pick]
    pd.concat([doe, front], ignore_index=True).to_csv(csv, index=False)
    tmp.unlink()


def _route(df: pd.DataFrame, ideal: np.ndarray) -> dict:
    from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

    from src.optimization.nsga2_optimizer import topsis_closeness

    ok = (geometric_violation(df[GEOM].to_numpy()) == 0.0) & response_ok(df)
    f = objectives(df)[ok]
    nd = NonDominatedSorting().do(f, only_non_dominated_front=True)
    best = df[ok].iloc[nd].iloc[int(np.argmax(topsis_closeness(
        np.column_stack([f[nd, 0], f[nd, 1], -f[nd, 2]]), (0.35, 0.45, 0.20), (False, False, True))))]
    return {"n_fea": int(len(df)), "n_feasible": int(ok.sum()), "n_nondominated": int(len(nd)),
            "hv_norm": normalized_hv(f, ideal, REF),
            "best_topsis": {k: float(best[k]) for k in (*GEOM, "m_structural_kg", "transmissibility_ratio", "first_natural_freq_hz",
                                                        "peak_3sigma_stress_mpa")}}


def completed_seeds(n_seeds: int = N_SEEDS) -> int:
    """Leading seeds 0 .. k-1 whose BO loop reached N_ITER and whose surrogate route CSV exists (both routes finished)."""
    k = 0
    while k < n_seeds and _sur_csv(k).exists() and _bo_csv(k).exists() and pd.read_csv(_bo_csv(k))["iteration"].max() >= N_ITER:
        k += 1
    return k


def report(n_seeds: int = N_SEEDS) -> dict:
    """Real HV of each route and seed on the FEA objectives, with an ideal point common to every seed and route.

    Uses the k = completed_seeds(n_seeds) seeds finished so far, so it can run while later seeds are still going.
    """
    from scipy.stats import wilcoxon

    planned, n_seeds = n_seeds, completed_seeds(n_seeds)
    if n_seeds < 1:
        raise RuntimeError("C18: no seed has finished both routes yet")
    ddof = 1 if n_seeds >= 2 else 0
    bo = [pd.read_csv(_bo_csv(s)) for s in range(n_seeds)]
    sur = [pd.read_csv(_sur_csv(s)) for s in range(n_seeds)]
    doe = pd.read_csv(P / "real_fea_chassis_doe.csv")
    xs = json.loads((P / "x_star_fuv_v30.json").read_text(encoding="utf-8"))
    full = pd.concat([doe, pd.DataFrame([{**{k: xs["x_star"][k] for k in GEOM}, **xs["fea"]}])], ignore_index=True)

    def feasible_f(d: pd.DataFrame) -> np.ndarray:
        return objectives(d)[(geometric_violation(d[GEOM].to_numpy()) == 0.0) & response_ok(d)]

    ideal = np.vstack([feasible_f(d) for d in (*bo, *sur, full)]).min(0)
    routes = {"qlognehvi_on_fea": [_route(d, ideal) for d in bo], "surrogate_nsga2_same_cost": [_route(d, ideal) for d in sur]}
    hv = {k: np.array([r["hv_norm"] for r in v]) for k, v in routes.items()}
    anytime = []
    for d in bo:
        ok, f = (geometric_violation(d[GEOM].to_numpy()) == 0.0) & response_ok(d), objectives(d)
        anytime.append([normalized_hv(f[:n][ok[:n]], ideal, REF) for n in range(N_INIT, len(d) + 1, Q)])
    fronts = [d[d["source"] == "nsga2_front"] for d in sur]
    bias = np.concatenate([(fr["surrogate_f1_hz"] / fr["first_natural_freq_hz"] - 1).to_numpy() for fr in fronts])
    diff = hv["qlognehvi_on_fea"] - hv["surrogate_nsga2_same_cost"]
    out = {
        "fea_base": "16x32 chassis, F7-T01 converged panel C^H (RVE 96, jitter 0, eps 1e-5) = DoE base",
        "n_seeds": n_seeds, "n_seeds_planned": planned, "reference_point": REF.tolist(), "ideal_common": ideal.tolist(),
        "settings": {"bo": {"init_sobol": N_INIT, "iterations": N_ITER, "q": Q, "candidates": N_CAND, "mc_samples": 128},
                     "surrogate": {"doe_rows": N_DOE_SUB, "front_validations": N_FRONT, "members": 10}},
        "hv_norm": {k: {"per_seed": v.tolist(), "mean": float(v.mean()), "std": float(v.std(ddof=ddof))} for k, v in hv.items()},
        "paired_bo_minus_surrogate": {"mean": float(diff.mean()), "std": float(diff.std(ddof=ddof)),
                                      "n_bo_better": int((diff > 0).sum()),
                                      "wilcoxon_p": float(wilcoxon(diff).pvalue) if n_seeds >= 2 and np.any(diff != 0) else float("nan")},
        "bo_anytime_hv_norm": {"n_fea": list(range(N_INIT, len(bo[0]) + 1, Q)), "mean": np.mean(anytime, axis=0).tolist(),
                               "std": np.std(anytime, axis=0, ddof=ddof).tolist()},
        "surrogate_front_f1_bias": {"mean": float(bias.mean()), "min": float(bias.min()), "max": float(bias.max()), "n": int(len(bias))},
        "routes_per_seed": routes,
        "full_doe_230_plus_x_star": _route(full, ideal),
    }
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s: HV BO %.4f +- %.4f, surrogate %.4f +- %.4f, Wilcoxon p = %.3g", OUT,
                hv["qlognehvi_on_fea"].mean(), hv["qlognehvi_on_fea"].std(ddof=ddof),
                hv["surrogate_nsga2_same_cost"].mean(), hv["surrogate_nsga2_same_cost"].std(ddof=ddof),
                out["paired_bo_minus_surrogate"]["wilcoxon_p"])
    return out


def main(phases: list[str], workers: int = 4, n_seeds: int = N_SEEDS) -> None:
    """Runs the requested phases for seeds 0 .. n_seeds - 1."""
    RUNS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for seed in range(n_seeds):
            if "bo" in phases:
                run_bo(pool, seed)
            if "surrogate" in phases:
                run_surrogate_route(pool, seed)
    if "report" in phases:
        report(n_seeds)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    torch.set_num_threads(2)
    args = [a for a in sys.argv[1:] if not a.isdigit()] or ["bo", "surrogate", "report"]
    main(args, *(int(a) for a in sys.argv[1:] if a.isdigit()))
