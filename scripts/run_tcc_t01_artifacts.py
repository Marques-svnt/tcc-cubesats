"""Generates the TCC-T01 numerical artifacts from the real solvers.

Outputs:
    data/processed/homogenization_reentrant_vs_gyroid.json
    data/processed/moo_benchmark_30runs.csv
"""

import json
import logging
from pathlib import Path

from src.analysis.bloch_floquet import BlochFloquetAnalyzer
from src.optimization.nsga2_optimizer import NSGA2Optimizer

logger = logging.getLogger(__name__)
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def main() -> None:
    """Runs the RVE homogenization study and the 30-seed multi-objective benchmark."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    analyzer = BlochFloquetAnalyzer()
    study = {
        "canonical_design": analyzer.compute_orthotropic_homogenized_tensor(),
        "mesh_convergence_canonical": {
            str(n): analyzer.compute_orthotropic_homogenized_tensor(mesh_subdivisions=n) for n in (24, 48, 96)
        },
        "matched_density_comparison": analyzer.compare_reentrant_vs_tpms_gyroid(),
    }
    json_path = OUT_DIR / "homogenization_reentrant_vs_gyroid.json"
    json_path.write_text(json.dumps(study, indent=2), encoding="utf-8")
    logger.info("Wrote %s", json_path)

    NSGA2Optimizer().run_pymoo_and_botorch_benchmark(
        pop_size=40, n_gen=25, n_runs=30, output_csv=OUT_DIR / "moo_benchmark_30runs.csv"
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    main()
