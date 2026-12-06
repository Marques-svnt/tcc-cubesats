"""Active refinement of the real-FEA DoE near the Pareto front and the x* corner (TCC-T06).

Adds n_corner LHS samples in theta 50-55 deg, t 0.4-0.8 mm, l 9-10 mm, h 8-14 mm and n_front
designs from the current surrogate's NSGA-II front (evenly spread in mass), evaluates them with
the 16x32 / C^H-96 (jitter 0, epsilon 1e-5) FEA and appends them to data/processed/real_fea_chassis_doe.csv.
"""

import logging
import sys

import numpy as np
import pandas as pd
from scipy.stats import qmc

from scripts.regenerate_real_fea_dataset import OUT, _evaluate, _init_worker
from src.core.schemas import CubeSatFeaDatasetSchema
from src.optimization.nsga2_optimizer import NSGA2Optimizer

logger = logging.getLogger(__name__)


def _defined(x: np.ndarray) -> np.ndarray:
    return x[:, 3] > x[:, 2] * np.sin(np.radians(x[:, 0])) + x[:, 1]


def main(n_corner: int = 15, n_front: int = 15, seed: int = 7, workers: int = 6) -> None:
    """Samples the corner box and the Pareto front, runs the FEA and appends the rows."""
    from concurrent.futures import ProcessPoolExecutor

    box = qmc.scale(qmc.LatinHypercube(d=4, seed=seed).random(4 * n_corner), [50.0, 0.4, 9.0, 8.0], [55.0, 0.8, 10.0, 14.0])
    corner = box[_defined(box)][:n_corner]

    pareto, _ = NSGA2Optimizer(population_size=40, num_generations=25, random_seed=seed).run_optimization()
    front = np.array([ind.variables for ind in sorted(pareto, key=lambda i: i.total_mass_kg)], dtype=float)
    front = front[_defined(front)]
    front = front[np.unique(np.linspace(0, len(front) - 1, n_front).round().astype(int))]

    x = np.vstack([corner, front])
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        rows = list(pool.map(_evaluate, [(xi, (16, 32, 96)) for xi in x]))
    new = pd.DataFrame(rows)
    df = CubeSatFeaDatasetSchema.validate(pd.concat([pd.read_csv(OUT), new], ignore_index=True))
    df.to_csv(OUT, index=False)
    logger.info("Appended %d samples (%d corner, %d front): %d total in %s", len(new), len(corner), len(front), len(df), OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(*(int(a) for a in sys.argv[1:]))


def extend_theta(n: int = 40, seed: int = 11, workers: int = 6) -> None:
    """Appends n LHS samples with theta in [45, 52] deg (other variables over the full DoE ranges).

    Resumable: every finished sample is written to ``PARTIAL`` at once; a rerun (same seed) skips
    the points already there, and the rows are merged into the DoE only when all n are done.
    """
    from concurrent.futures import ProcessPoolExecutor

    box = qmc.scale(qmc.LatinHypercube(d=4, seed=seed).random(4 * n), [45.0, 0.4, 4.0, 8.0], [52.0, 1.2, 10.0, 20.0])
    x = box[_defined(box)][:n]
    partial = OUT.with_name("doe_extend_theta_partial.csv")
    done = pd.read_csv(partial) if partial.exists() else pd.DataFrame()
    done_keys = {tuple(np.round(r, 6)) for r in done[["theta_deg", "thickness_t", "length_l", "height_h"]].to_numpy()} if len(done) else set()
    todo = [xi for xi in x if tuple(np.round(xi, 6)) not in done_keys]
    logger.info("extend_theta: %d done, %d to run", len(x) - len(todo), len(todo))
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for row in pool.map(_evaluate, [(xi, (16, 32, 96)) for xi in todo]):
            pd.DataFrame([row]).to_csv(partial, mode="a", header=not partial.exists(), index=False)
    rows = pd.read_csv(partial)
    df = CubeSatFeaDatasetSchema.validate(pd.concat([pd.read_csv(OUT), rows], ignore_index=True))
    df.to_csv(OUT, index=False)
    partial.unlink()
    logger.info("Appended %d samples with theta in [45, 52]: %d total in %s", len(rows), len(df), OUT)
