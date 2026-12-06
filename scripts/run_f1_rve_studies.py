"""F1 RVE studies (plan section 7): C03 mesh convergence with Richardson, C02 void-phase sensitivity,
C01 full C^H(x*) with the 9 ELAS_ORTH constants and positivity checks.

Voxel solid fractions use stratified jitter (seed 0): the regular sub-grid of FUV v2 aliases the
grid-aligned walls and does not converge (record: data/processed/f1_rve_studies_regular_subgrid.json).
The exact solid fraction of each cell is estimated by Monte Carlo for reference.

Output: data/processed/f1_rve_studies.json (checkpointed after every RVE solve; rerun resumes).
"""

import json
import logging
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from src.analysis.code_aster_runner import orth_constants, orth_stiffness
from src.analysis.mesh_convergence import richardson_extrapolation

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_rve_studies.json"
MESHES = (48, 96, 192)
VOID_RATIOS = (1e-3, 1e-4, 1e-5)
JITTER_SEED = 0
EPS_MESH = 96  # C02 at the mesh where t spans ~5 voxels (x*)
QUANTITIES = ("e_x_gpa", "e_y_gpa", "e_z_gpa", "g_yz_gpa", "g_xz_gpa", "g_xy_gpa", "nu_zx_eff", "nu_xz_eff",
              "nu_xy_eff", "relative_density_voxel")


def designs() -> dict[str, tuple[float, float, float, float]]:
    """x0 (reference cell), its non-crossing variant (h = 25 mm) and the selected design x*."""
    x0 = (65.75, 0.613, 10.42, 14.85)
    xs = json.loads((ROOT / "data" / "processed" / "t06_optimization_validation.json").read_text())["x_star"]
    return {"x0": x0, "noncrossing_h25": (*x0[:3], 25.0),
            "x_star": (xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"])}


def _solve(job: tuple[str, tuple[float, ...], int, float]) -> tuple[str, dict]:
    from threadpoolctl import threadpool_limits

    from src.analysis.bloch_floquet import BlochFloquetAnalyzer

    name, x, n, eps = job
    with threadpool_limits(limits=1):
        r = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(
            *x, mesh_subdivisions=n, void_ratio=eps, jitter_seed=JITTER_SEED
        )
    return f"{name}|{n}|{eps:g}", r


def exact_solid_fraction(x: tuple[float, ...], n: int = 8_000_000, seed: int = 0) -> dict:
    """Monte Carlo solid fraction of the wall indicator on the RVE (independent of the FE mesh)."""
    import math

    from src.analysis.bloch_floquet import reentrant_wall_indicator

    th = math.radians(x[0])
    ax, az = 2 * x[2] * math.cos(th), 2 * (x[3] - x[2] * math.sin(th))
    rng = np.random.default_rng(seed)
    hit = reentrant_wall_indicator(rng.random(n) * ax, rng.random(n) * az, *x)
    return {"mean": float(hit.mean()), "std_error": float(hit.std() / math.sqrt(n))}


def deck_checks(c_gpa: list[list[float]]) -> dict:
    """C01: ELAS_ORTH constants, Lempriere positivity and the part of C^H the orthotropic deck drops."""
    c = np.asarray(c_gpa) * 1e3  # MPa, as in the deck
    o = orth_constants(c)
    c_orth = orth_stiffness(o)
    return {"elas_orth_mpa": o, "c_eigenvalues_gpa": (np.linalg.eigvalsh(c) / 1e3).tolist(),
            "positive_definite": bool(np.linalg.eigvalsh(c).min() > 0 and o["lempriere_delta"] > 0),
            "non_orthotropic_residual": float(np.linalg.norm(c - c_orth) / np.linalg.norm(c))}


def main(workers: int = 6) -> None:
    """Runs (or resumes) all RVE solves, then the Richardson and epsilon summaries."""
    done: dict = json.loads(OUT.read_text())["solves"] if OUT.exists() else {}
    jobs = [(k, x, n, 1e-3) for k, x in designs().items() for n in MESHES]
    jobs += [(k, x, EPS_MESH, e) for k, x in designs().items() for e in VOID_RATIOS[1:]]
    todo = [j for j in jobs if f"{j[0]}|{j[2]}|{j[3]:g}" not in done]
    logger.info("%d RVE solves to run (%d already done)", len(todo), len(jobs) - len(todo))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for key, r in pool.map(_solve, todo):
            done[key] = r
            OUT.write_text(json.dumps({"solves": done}, indent=2), encoding="utf-8")
            logger.info("%s: E_z=%.3f nu_zx=%.3f rho=%.4f", key, r["e_z_gpa"], r["nu_zx_eff"], r["relative_density_voxel"])

    out: dict = {"solves": done, "meshes": list(MESHES), "void_ratios": list(VOID_RATIOS), "epsilon_mesh": EPS_MESH,
                 "jitter_seed": JITTER_SEED,
                 "exact_relative_density_monte_carlo": {k: exact_solid_fraction(x) for k, x in designs().items()}}
    out["C03_convergence"] = {
        k: {q: {"values": [done[f"{k}|{n}|0.001"][q] for n in MESHES],
                **richardson_extrapolation(MESHES, [done[f"{k}|{n}|0.001"][q] for n in MESHES])} for q in QUANTITIES}
        for k in designs()
    }
    out["C02_void_sensitivity"] = {
        k: {q: {f"{e:g}": done[f"{k}|{EPS_MESH}|{e:g}"][q] for e in VOID_RATIOS} for q in QUANTITIES} for k in designs()
    }
    out["C01_x_star"] = {str(n): {"c_matrix_gpa": done[f"x_star|{n}|0.001"]["c_matrix_gpa"],
                                  **deck_checks(done[f"x_star|{n}|0.001"]["c_matrix_gpa"])} for n in MESHES}
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s", OUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
