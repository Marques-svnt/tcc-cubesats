"""TCC-T06: retrain the PG-ResNet on the real-FEA DoE, rerun NSGA-II/TOPSIS and validate x*.

Outputs:
    models/physics_guided_surrogate.pt, models/surrogate_scaler.json
    reports/surrogate_real_fea_metrics.json
    data/processed/t06_optimization_validation.json
"""

import json
import logging
import sys
from pathlib import Path

import numpy as np
import torch

import src.agents.specialists as specialists
from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.analysis.code_aster_runner import run_chassis_modal_aster
from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design
from src.neural.surrogate_model import train_surrogate_model
from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset
from src.optimization.nsga2_optimizer import NSGA2Optimizer, select_best_flight_design_topsis

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent


def train_ensemble(epochs: int = 600, n_seeds: int = 10) -> None:
    """Trains the production seed ensemble on the current DoE and writes its test metrics."""
    x, y = load_real_fea_dataset(ROOT / "data" / "processed" / "real_fea_chassis_doe.csv")
    ens_dir = ROOT / "models" / "surrogate_ensemble"
    ens_dir.mkdir(parents=True, exist_ok=True)
    per_seed = []
    for seed in range(n_seeds):  # each seed fixes its own 70/15/15 split and initialization
        model, scaler, history = train_surrogate_model(x, y, epochs=epochs, batch_size=16, lr=2e-3, random_seed=seed)
        torch.save(model.state_dict(), ens_dir / f"member_{seed:02d}.pt")
        scaler.save_json(ens_dir / f"member_{seed:02d}.json")
        if seed == 0:  # single-model consumers (uncertainty quantifier) keep reading these files
            torch.save(model.state_dict(), ROOT / "models" / "physics_guided_surrogate.pt")
            scaler.save_json(ROOT / "models" / "surrogate_scaler.json")
        per_seed.append({"seed": seed, "best_epoch": history["best_epoch"], **history["final_test_metrics"]})
    keys = [k for k in per_seed[0] if k.startswith(("r2_", "nrmse_", "mae_"))]
    metrics = {
        "n_samples": int(len(x)),
        "n_seeds": n_seeds,
        "split": "70/15/15 per seed (seed fixes split and initialization)",
        "test_mean": {k: float(np.mean([r[k] for r in per_seed])) for k in keys},
        "test_std": {k: float(np.std([r[k] for r in per_seed], ddof=1)) for k in keys},
        "per_seed": per_seed,
    }
    (ROOT / "reports" / "surrogate_real_fea_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def main(epochs: int = 600, n_seeds: int = 10) -> None:
    """Trains a seed ensemble, runs NSGA-II/TOPSIS with it and validates x* in scikit-fem and Code_Aster."""
    train_ensemble(epochs, n_seeds)
    specialists._SURROGATE_MODEL, specialists._SURROGATE_SCALER = None, None  # reload the retrained model
    opt = NSGA2Optimizer(population_size=40, num_generations=25, random_seed=42)
    pareto, _ = opt.run_optimization()
    best = select_best_flight_design_topsis(pareto)
    theta, t, l, h = (float(v) for v in best.variables)

    fea = evaluate_chassis_design(theta, t, l, h, n_div_xy=16, n_div_z=32, homogenization_mesh=96)
    f_aster = run_chassis_modal_aster(
        ChassisModelConfig(theta_deg=theta, thickness_t_mm=t, length_l_mm=l, height_h_mm=h, n_div_xy=16, n_div_z=32),
        n_modes=4,
    )
    pred = {"first_natural_freq_hz": best.f1_hz, "peak_3sigma_stress_mpa": best.peak_stress_mpa, "payload_grms": best.payload_grms}
    errors = {k: abs(v - fea[k]) / fea[k] for k, v in pred.items()}
    out = {
        "x_star": {"theta_deg": theta, "thickness_t": t, "length_l": l, "height_h": h},
        "pareto_size": len(pareto),
        "surrogate_prediction": pred,
        "surrogate_mass_kg": best.total_mass_kg,
        "scikit_fem_16x32": fea,
        "code_aster_f1_hz": f_aster[0],
        "code_aster_vs_scikit_fem_f1_rel_diff": abs(f_aster[0] - fea["first_natural_freq_hz"]) / fea["first_natural_freq_hz"],
        "surrogate_relative_error": errors,
        "surrogate_error_below_3pct": bool(max(errors.values()) < 0.03),
    }
    path = ROOT / "data" / "processed" / "t06_optimization_validation.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s: x*=%s, errors=%s", path, out["x_star"], {k: round(v, 4) for k, v in errors.items()})


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    # "train": retrain the ensemble only (F7-T03 keeps the x* geometry of t06_optimization_validation.json)
    train_ensemble() if sys.argv[1:2] == ["train"] else main()
