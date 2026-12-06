"""C01: Code_Aster modal check of x* with the converged panel tensor C^H (RVE 192, jitter) in the ELAS_ORTH deck.

Output: adds "code_aster_rve192" to data/processed/f1_chassis_studies.json (c01 study).
"""

import json
import logging
from pathlib import Path

from scripts.run_f1_chassis_studies import OUT, rve_tensor, x_star
from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.analysis.code_aster_runner import run_chassis_modal_aster

logger = logging.getLogger(__name__)


def main() -> None:
    """Runs 12 modes (closes the 4-fold panel cluster for the Sturm check) and compares with scikit-fem."""
    cfg = ChassisModelConfig(**x_star(), n_div_xy=16, n_div_z=32, **rve_tensor("x_star|192|0.001"))
    f_aster = run_chassis_modal_aster(cfg, n_modes=12, workdir=Path("data/code_aster/f1_c01_rve192"))
    data = json.loads(OUT.read_text())
    f_sk = data["c01"]["cases"]["rve192_jitter_eps0.001"]["frequencies_hz"]
    data["c01"]["code_aster_rve192"] = {
        "frequencies_hz": f_aster,
        "max_relative_difference_first12": max(abs(a - s) / s for a, s in zip(f_aster, f_sk, strict=True)),
    }
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    logger.info("Code_Aster vs scikit-fem (RVE 192): %.2e", data["c01"]["code_aster_rve192"]["max_relative_difference_first12"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
