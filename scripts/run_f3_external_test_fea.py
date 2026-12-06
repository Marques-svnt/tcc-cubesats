"""F3 / C16: external test set for the surrogate (FEA samples never used by any DoE round).

Same envelope, admissibility filter and fidelity as the DoE (16x32 chassis, converged C^H: RVE 96,
jitter seed 0, epsilon 1e-5), but an independent Latin Hypercube (seed 2026). Resumable: rows already in the
CSV are skipped (matched by sample index).
Output: data/processed/f3_external_test_fea.csv (CubeSatFeaDatasetSchema + sample_id).
"""

import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import qmc

from scripts.regenerate_real_fea_dataset import LOWER, UPPER, _evaluate, _init_worker
from src.core.schemas import CubeSatFeaDatasetSchema

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "f3_external_test_fea.csv"


def external_points(n_samples: int = 40, seed: int = 2026) -> np.ndarray:
    """Admissible LHS points (h > l sin(theta) + t), same rule as the DoE."""
    x = qmc.scale(qmc.LatinHypercube(d=4, seed=seed).random(3 * n_samples), LOWER, UPPER)
    x = x[x[:, 3] > x[:, 2] * np.sin(np.radians(x[:, 0])) + x[:, 1]][:n_samples]
    if len(x) < n_samples:
        raise RuntimeError(f"Only {len(x)} admissible samples; increase oversampling.")
    return x


def main(n_samples: int = 40, workers: int = 6) -> None:
    """Runs the missing FEA rows in parallel and appends each one to the CSV as it finishes."""
    x = external_points(n_samples)
    done = set(pd.read_csv(OUT)["sample_id"]) if OUT.exists() else set()
    todo = [i for i in range(len(x)) if i not in done]
    logger.info("External set: %d done, %d to run", len(done), len(todo))
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for i, row in zip(todo, pool.map(_evaluate, [(x[i], (16, 32, 96)) for i in todo]), strict=True):
            df = CubeSatFeaDatasetSchema.validate(pd.DataFrame([row])).assign(sample_id=i)
            df.to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
            logger.info("External FEA sample %d written", i)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(*(int(a) for a in sys.argv[1:]))
