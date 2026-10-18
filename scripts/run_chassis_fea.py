"""Runs the 3D chassis FEA (scikit-fem) with the Code_Aster modal cross-check (TCC-T05).

Output: data/processed/chassis_fea_results.json
"""

from dataclasses import asdict
import json
import logging
from pathlib import Path

import numpy as np

from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.analysis.code_aster_runner import run_chassis_modal_aster
from src.analysis.scikit_fem_chassis_solver import solve_chassis

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "chassis_fea_results.json"


def main() -> None:
    """Flight chassis: mesh convergence of f1, full random-vibration run and Code_Aster modal check."""
    convergence = {
        f"{nxy}x{nz}": solve_chassis(ChassisModelConfig(n_div_xy=nxy, n_div_z=nz), n_modes=6, random_vibration=False).frequencies_hz[0]
        for nxy, nz in ((8, 16), (12, 24), (16, 32), (24, 48))
    }
    cfg = ChassisModelConfig(n_div_xy=16, n_div_z=32)
    res = solve_chassis(cfg, n_modes=40)
    f_aster = run_chassis_modal_aster(cfg, n_modes=12)  # 12 closes the 4-fold mode cluster (Sturm check)
    f_sk = np.asarray(res.frequencies_hz[:12])
    data = {
        "config": cfg.model_dump(exclude={"panel_c_matrix_mpa"}),
        "f1_mesh_convergence_hz": convergence,
        "scikit_fem": {**asdict(res), "cumulative_effective_mass_z": float(np.sum(res.effective_mass_fraction_z))},
        "code_aster_frequencies_hz": f_aster,
        "max_relative_difference_first12": float(np.max(np.abs(np.asarray(f_aster) - f_sk) / f_sk)),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
