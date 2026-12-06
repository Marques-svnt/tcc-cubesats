"""C20: wall time of one real-FEA design evaluation (production mesh), mean +- sd over 10 designs.

Output: data/processed/fea_walltime.json (with hardware description).
"""

import json
import logging
import os
import platform
from pathlib import Path
import time

import numpy as np
import pandas as pd

from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent


def main(n: int = 10, seed: int = 0) -> None:
    """Times evaluate_chassis_design (16x32 chassis, C^H on 48 elements) serially on n DoE designs."""
    doe = pd.read_csv(ROOT / "data" / "processed" / "real_fea_chassis_doe.csv")
    rows = doe.sample(n=n, random_state=seed)[["theta_deg", "thickness_t", "length_l", "height_h"]].to_numpy()
    times = []
    for x in rows:
        t0 = time.perf_counter()
        evaluate_chassis_design(*map(float, x), n_div_xy=16, n_div_z=32, homogenization_mesh=48)
        times.append(time.perf_counter() - t0)
        logger.info("design %s: %.1f s", np.round(x, 3).tolist(), times[-1])
    cpu = next((l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")), platform.processor())
    mem_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    out = {"n_designs": n, "wall_time_s": times, "mean_s": float(np.mean(times)), "std_s": float(np.std(times, ddof=1)),
           "mesh": "chassis P2 16x32, C^H RVE 48 elements, modes to 4 kHz + static residual",
           "hardware": {"cpu": cpu, "logical_cores": os.cpu_count(), "ram_gb": round(mem_gb, 1), "os": platform.platform()},
           "execution": "serial, one process, default BLAS threads"}
    (ROOT / "data" / "processed" / "fea_walltime.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("C20: %.1f +- %.1f s per design", out["mean_s"], out["std_s"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main()
