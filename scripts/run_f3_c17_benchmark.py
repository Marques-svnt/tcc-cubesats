"""F3 / C17: multi-seed MOO benchmark on the CURRENT surrogate (10-seed PG-ResNet ensemble, F7-T03: retrained on the
converged DoE). Default 10 seeds (F7-T03 / M6: >= 10): the converged voxel density of the mass objective (RVE 96)
costs ~1.9 s per evaluation, 12x the former RVE 32.

Minimize [m, T, -f1] with the constraint violation of NSGA2Optimizer.evaluate_population. Every
evaluation is archived in order, so all indicators are computed on the feasible archive at equal
evaluation budgets (anytime curves):
    NSGA-II, NSGA-III (pymoo, Deb feasibility rules), 1000 evaluations;
    MOEA/D (pymoo, Tchebycheff): no native constraint support, so it searches objectives normalized
        by the DoE FEA ranges plus a static penalty 100 x CV; the archive keeps the raw objectives and
        the true CV, so only truly feasible points count; 1000 evaluations;
    qLogNEHVI (BoTorch): 20 Sobol + 40 x q=2 = 100 evaluations, CV modelled as a GP outcome.
HV: objectives mapped by (f - ideal) / (ref - ideal), ref = (0.30 kg, T 1.13, f1 100 Hz) above every
DoE value (converged DoE: T_max 1.122, m_max 0.286 kg; 100 Hz = constraint g4; checked in aggregate), ideal = union
of all feasible archives.
Tests: paired two-sided Wilcoxon NSGA-II vs each algorithm (budgets 100 and 1000), Holm over the
family, Vargha-Delaney A12 (P[HV_NSGA-II > HV_other]).
Outputs: data/processed/f3_c17_runs/seed_XX.json (checkpoints), f3_c17_benchmark.json, f3_c17_benchmark_30runs.csv.
Usage: python -m scripts.run_f3_c17_benchmark [workers] [n_runs]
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

from src.optimization.benchmark_stats import (
    anytime_hv,
    holm_adjust,
    vargha_delaney_a12,
)

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS = P / "f3_c17_runs"
REF = np.array([0.30, 1.13, -100.0])
EA_BUDGET, BO_INIT, BO_ITERS, BO_Q = 1000, 20, 40, 2
ALGOS = ("NSGA-II", "NSGA-III", "MOEA/D", "qLogNEHVI")
BUDGETS = [20, 40, 60, 80, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]


def _init_worker() -> None:
    from threadpoolctl import threadpool_limits

    threadpool_limits(limits=1)
    torch.set_num_threads(1)


def _doe_ranges() -> tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(P / "real_fea_chassis_doe.csv")
    f = np.column_stack([df["m_structural_kg"], df["transmissibility_ratio"], -df["first_natural_freq_hz"]])
    return f.min(0), f.max(0)


def run_seed(seed: int) -> str:
    """Runs the four algorithms for one seed and stores their ordered evaluation archives."""
    path = RUNS / f"seed_{seed:02d}.json"
    if path.exists():
        return path.name
    from pymoo.algorithms.moo.moead import MOEAD
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.algorithms.moo.nsga3 import NSGA3
    from pymoo.core.problem import Problem
    from pymoo.optimize import minimize
    from pymoo.util.ref_dirs import get_reference_directions

    from src.optimization.nsga2_optimizer import CandidateIndividual, NSGA2Optimizer

    opt = NSGA2Optimizer(population_size=40, num_generations=25, random_seed=seed)
    lb, ub = opt.lower_b.astype(np.float64), opt.upper_b.astype(np.float64)
    lo, hi = _doe_ranges()
    archive: dict[str, list] = {}

    def evaluate(x: np.ndarray, tag: str) -> tuple[np.ndarray, np.ndarray]:
        inds = [CandidateIndividual(variables=row.astype(np.float32)) for row in np.atleast_2d(x)]
        opt.evaluate_population(inds)
        f = np.array([i.objectives for i in inds], dtype=np.float64)
        cv = np.array([i.constraint_violation if not i.is_feasible else 0.0 for i in inds])
        archive.setdefault(tag, []).extend(np.column_stack([f, cv]).tolist())
        return f, cv

    class Constrained(Problem):
        def __init__(self, tag: str) -> None:
            super().__init__(n_var=4, n_obj=3, n_ieq_constr=1, xl=lb, xu=ub)
            self.tag = tag

        def _evaluate(self, x: np.ndarray, out: dict, *a: Any, **k: Any) -> None:
            f, cv = evaluate(x, self.tag)
            out["F"], out["G"] = f, cv[:, None]

    class Penalized(Problem):
        def __init__(self) -> None:
            super().__init__(n_var=4, n_obj=3, xl=lb, xu=ub)

        def _evaluate(self, x: np.ndarray, out: dict, *a: Any, **k: Any) -> None:
            f, cv = evaluate(x, "MOEA/D")
            out["F"] = (f - lo) / (hi - lo) + 100.0 * cv[:, None]

    term = ("n_eval", EA_BUDGET)
    minimize(Constrained("NSGA-II"), NSGA2(pop_size=40), term, seed=seed, verbose=False)
    minimize(Constrained("NSGA-III"), NSGA3(ref_dirs=get_reference_directions("das-dennis", 3, n_partitions=6), pop_size=40),
             term, seed=seed, verbose=False)
    minimize(Penalized(), MOEAD(ref_dirs=get_reference_directions("das-dennis", 3, n_partitions=7), n_neighbors=10),
             term, seed=seed, verbose=False)
    _run_qlognehvi(seed, lb, ub, lambda x: evaluate(x, "qLogNEHVI"))
    rec = {"seed": seed, "archives": {a: archive[a][:EA_BUDGET] for a in ALGOS}}
    path.write_text(json.dumps(rec), encoding="utf-8")
    logger.info("seed %d done (%s)", seed, {a: len(v) for a, v in rec["archives"].items()})
    return path.name


def _run_qlognehvi(seed: int, lb: np.ndarray, ub: np.ndarray, evaluate: Any) -> None:
    from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
    from botorch.acquisition.multi_objective.objective import IdentityMCMultiOutputObjective
    from botorch.fit import fit_gpytorch_mll
    from botorch.models import SingleTaskGP
    from botorch.models.transforms.outcome import Standardize
    from botorch.optim import optimize_acqf
    from botorch.sampling import SobolQMCNormalSampler
    from gpytorch.mlls import ExactMarginalLogLikelihood

    torch.manual_seed(seed)
    unit = torch.stack([torch.zeros(4), torch.ones(4)]).double()

    def outcomes(xu: torch.Tensor) -> torch.Tensor:
        f, cv = evaluate(lb + xu.numpy() * (ub - lb))
        return torch.from_numpy(np.column_stack([-f, cv])).double()  # maximize [-m, -T, f1]; outcome 3 <= 0 feasible

    xu = torch.quasirandom.SobolEngine(4, scramble=True, seed=seed).draw(BO_INIT).double()
    y = outcomes(xu)
    for _ in range(BO_ITERS):
        model = SingleTaskGP(xu, y, outcome_transform=Standardize(m=4))
        fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood, model))
        acq = qLogNoisyExpectedHypervolumeImprovement(
            model=model, ref_point=(-REF).tolist(), X_baseline=xu,
            objective=IdentityMCMultiOutputObjective(outcomes=[0, 1, 2]), constraints=[lambda z: z[..., 3]],
            sampler=SobolQMCNormalSampler(sample_shape=torch.Size([64]), seed=seed), prune_baseline=True)
        cand, _ = optimize_acqf(acq, bounds=unit, q=BO_Q, num_restarts=4, raw_samples=128)
        xu = torch.cat([xu, cand.detach()])
        y = torch.cat([y, outcomes(cand.detach())])


def aggregate(n_runs: int) -> dict:
    """Indicators, anytime curves and tests over all seeds."""
    from pymoo.indicators.igd_plus import IGDPlus
    from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
    from scipy.stats import wilcoxon

    lo, hi = _doe_ranges()
    if np.any(hi >= REF):
        raise ValueError(f"reference point {REF} does not bound the DoE objectives (max {hi})")
    runs = [json.loads((RUNS / f"seed_{s:02d}.json").read_text(encoding="utf-8")) for s in range(42, 42 + n_runs)]
    arch = {a: [np.asarray(r["archives"][a]) for r in runs] for a in ALGOS}
    feas = np.vstack([x[x[:, 3] <= 0, :3] for a in ALGOS for x in arch[a]])
    ref_front = feas[NonDominatedSorting().do(feas, only_non_dominated_front=True)]
    ideal = ref_front.min(0)
    n_outside = int(np.any(ref_front >= REF, axis=1).sum())  # such points add no HV; reported
    igd = IGDPlus((ref_front - ideal) / (REF - ideal))
    hv = {a: np.array([anytime_hv(x[:, :3], x[:, 3], [b for b in BUDGETS if b <= len(x)], ideal, REF) for x in arch[a]])
          for a in ALGOS}

    def at(a: str, b: int) -> np.ndarray:
        return hv[a][:, BUDGETS.index(b)]

    def final_igd(x: np.ndarray, b: int) -> float:
        f = x[:b][x[:b, 3] <= 0, :3]
        return float(igd((f - ideal) / (REF - ideal))) if len(f) else float("nan")

    tests = []
    for b, others in ((100, ("NSGA-III", "MOEA/D", "qLogNEHVI")), (1000, ("NSGA-III", "MOEA/D"))):
        for o in others:
            d = at("NSGA-II", b) - at(o, b)
            p = 1.0 if np.allclose(d, 0) else float(wilcoxon(d).pvalue)
            tests.append({"budget": b, "comparison": f"NSGA-II vs {o}", "wilcoxon_p": p,
                          "a12_nsga2_better": vargha_delaney_a12(at("NSGA-II", b), at(o, b)),
                          "median_diff": float(np.median(d))})
    d = at("NSGA-II", 1000) - at("qLogNEHVI", 100)  # 10x budget for NSGA-II, same seed
    tests.append({"budget": "NSGA-II 1000 vs qLogNEHVI 100", "comparison": "NSGA-II vs qLogNEHVI",
                  "wilcoxon_p": float(wilcoxon(d).pvalue),
                  "a12_nsga2_better": vargha_delaney_a12(at("NSGA-II", 1000), at("qLogNEHVI", 100)),
                  "median_diff": float(np.median(d))})
    for t, ph in zip(tests, holm_adjust([t["wilcoxon_p"] for t in tests]), strict=True):
        t["holm_p"] = float(ph)

    rows = []
    for a in ALGOS:
        n_eval = len(arch[a][0])
        rows.append({"algorithm": a, "n_runs": n_runs, "n_evaluations": n_eval,
                     "hv_norm_at_100_mean": float(at(a, 100).mean()), "hv_norm_at_100_std": float(at(a, 100).std(ddof=1)),
                     "hv_norm_final_mean": float(hv[a][:, -1].mean()), "hv_norm_final_std": float(hv[a][:, -1].std(ddof=1)),
                     "igd_plus_final_mean": float(np.nanmean([final_igd(x, n_eval) for x in arch[a]])),
                     "igd_plus_final_std": float(np.nanstd([final_igd(x, n_eval) for x in arch[a]], ddof=1)),
                     "feasible_fraction_mean": float(np.mean([(x[:, 3] <= 0).mean() for x in arch[a]]))})
    summary = pd.DataFrame(rows)
    summary.to_csv(P / f"f3_c17_benchmark_{n_runs}runs.csv", index=False, float_format="%.6g")
    out = {
        "surrogate": "models/surrogate_ensemble (10-seed PG-ResNet, F7-T01 converged DoE of 230 rows)",
        "objectives": "minimize [m_structural_kg, T, -f1_hz]; constraints of NSGA2Optimizer.evaluate_population",
        "reference_point": REF.tolist(), "ideal_from_union": ideal.tolist(), "reference_front_size": int(len(ref_front)), "reference_front_points_outside_ref_box": n_outside,
        "budgets": BUDGETS, "summary": rows, "tests": tests,
        "anytime_hv_norm": {a: {"budgets": BUDGETS[: hv[a].shape[1]], "mean": hv[a].mean(0).tolist(),
                                "std": hv[a].std(0, ddof=1).tolist()} for a in ALGOS},
        "per_run_hv_norm_final": {a: hv[a][:, -1].tolist() for a in ALGOS},
        "settings": {"ea_budget": EA_BUDGET, "nsga_pop": 40, "nsga3_ref_dirs": "das-dennis p=6 (28)",
                     "moead_ref_dirs": "das-dennis p=7 (36), n_neighbors 10, penalty 100 x CV on DoE-normalized objectives",
                     "bo": {"init_sobol": BO_INIT, "iterations": BO_ITERS, "q": BO_Q, "mc_samples": 64}},
    }
    (P / "f3_c17_benchmark.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("C17 summary:\n%s", summary.to_string())
    return out


def main(workers: int = 6, n_runs: int = 10) -> None:
    """Runs the missing seeds in parallel, then aggregates."""
    RUNS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for name in pool.map(run_seed, range(42, 42 + n_runs)):
            logger.info("checkpoint %s", name)
    aggregate(n_runs)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(*(int(a) for a in sys.argv[1:]))
