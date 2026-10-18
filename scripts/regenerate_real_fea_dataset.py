"""Regenerates the surrogate DoE with the real 3D chassis FEA (TCC-T06).

Latin Hypercube over theta in [45, 80] deg (base DoE drawn in [50, 80], extended by refine_doe_near_front.extend_theta), t in [0.4, 1.2] mm, l in [4, 10] mm, h in [8, 20] mm;
cells with h <= l sin(theta) + t (no re-entrant RVE with a free core) are discarded before the FEA.
Default fidelity = production mesh (16x32 chassis, C^H on 48 elements), same as the x* validation.
Output: data/processed/real_fea_chassis_doe.csv (validated by CubeSatFeaDatasetSchema).
"""

from concurrent.futures import ProcessPoolExecutor
import logging
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import qmc
from threadpoolctl import threadpool_limits

from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design
from src.core.schemas import CubeSatFeaDatasetSchema

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "real_fea_chassis_doe.csv"
LOWER, UPPER = np.array([45.0, 0.4, 4.0, 8.0]), np.array([80.0, 1.2, 10.0, 20.0])


def _init_worker() -> None:
    threadpool_limits(limits=1)  # one BLAS thread per process; parallelism comes from the pool


def _evaluate(args: tuple) -> dict:
    x, mesh = args
    return evaluate_chassis_design(*map(float, x), n_div_xy=mesh[0], n_div_z=mesh[1], homogenization_mesh=mesh[2])


def main(n_samples: int = 160, seed: int = 42, workers: int = 6, n_div_xy: int = 16, n_div_z: int = 32, hom_mesh: int = 48) -> None:
    """Samples, filters undefined cells, runs the FEA in parallel and writes the CSV."""
    x = qmc.scale(qmc.LatinHypercube(d=4, seed=seed).random(3 * n_samples), LOWER, UPPER)
    ok = x[:, 3] > x[:, 2] * np.sin(np.radians(x[:, 0])) + x[:, 1]
    x = x[ok][:n_samples]
    if len(x) < n_samples:
        raise RuntimeError(f"Only {len(x)} admissible samples; increase oversampling.")
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        rows = []
        for i, row in enumerate(pool.map(_evaluate, [(xi, (n_div_xy, n_div_z, hom_mesh)) for xi in x]), 1):
            rows.append(row)
            if i % 10 == 0:
                logger.info("DoE %d/%d done", i, len(x))
    df = CubeSatFeaDatasetSchema.validate(pd.DataFrame(rows))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    logger.info("Wrote %d real-FEA samples to %s", len(df), OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(*(int(a) for a in sys.argv[1:]))
