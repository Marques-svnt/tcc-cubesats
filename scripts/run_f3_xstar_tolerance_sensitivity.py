"""F3-Revision / F7-T01 (M3): FEA sensitivity of x* to L-PBF geometric tolerances (35 designs; the summary covers the 21 tolerance ones).

Grid around x* (truth.json x_star geometry): nominal; one-at-a-time steps d_theta in {+-1, +-2} deg,
d_t in {+-0.04, +-0.08} mm, d_l and d_h in {+-0.1} mm; the four (d_theta, d_t) corners at +-2 deg / +-0.08 mm;
the two crossing-margin extremes (d_l, d_h) = (+0.1, -0.1) and (-0.1, +0.1); and the two all-variable
corners (-2, -0.08, +0.1, -0.1) and (+2, +0.08, -0.1, +0.1).
F7-T01 additions: d_t in {+-0.02, +-0.06} mm (9-point t sweep at x*); d_h setting the finite-wall clearance
c = h - 2 l sin(theta) - t (zero on h/l - 2 sin(theta) = t/l) to -0.40 ... +0.30 mm, crossing the boundary;
and a t sweep (+-0.04, +-0.08 mm) at the c = +0.30 mm point, so f1(t) is checked on both sides of it.
FEA base (declared): 16x32 chassis, converged panel C^H (RVE 96, jitter seed 0, epsilon 1e-5) = the DoE base
of F7-T01 (the regular sub-grid aliased the wall and made f1(t) noisy). Yield margin MS = S_y / (FS sigma_3sigma) - 1
with the FS 1.25 / S_y of the optimizer constraint g5. Resumable per design (CSV checkpoint).
Output: data/processed/f3_xstar_tolerance_sensitivity.json (+ f3_xstar_tolerance_runs.csv).
Usage: python -m scripts.run_f3_xstar_tolerance_sensitivity [workers]
"""

import json
import logging
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.regenerate_real_fea_dataset import _evaluate, _init_worker
from src.core.settings import get_settings
from src.neural.baselines import regime_feature
from src.optimization.benchmark_stats import geometric_violation

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS, OUT = P / "f3_xstar_tolerance_runs.csv", P / "f3_xstar_tolerance_sensitivity.json"
GEOM = ["theta_deg", "thickness_t", "length_l", "height_h"]
STEPS = {0: (1.0, 2.0), 1: (0.04, 0.08), 2: (0.1,), 3: (0.1,)}  # deg, mm, mm, mm
FS_YIELD = 1.25
CLEARANCES_MM = (-0.40, -0.20, -0.05, 0.05, 0.20, 0.30)  # finite-wall clearance targets of the boundary sweep
SWEEP_KINDS = ("dense_t", "finite_wall_boundary", "noncrossing_t")  # F7-T01 sweeps: not print-tolerance perturbations of x*


def crossing_clearance_mm(x: np.ndarray) -> np.ndarray:
    """Finite-wall clearance h - 2 l sin(theta) - t (mm) of rows [theta_deg, t, l, h]; < 0: the walls cross."""
    x = np.atleast_2d(np.asarray(x, dtype=np.float64))
    return x[:, 3] - 2.0 * x[:, 2] * np.sin(np.radians(x[:, 0])) - x[:, 1]


def tolerance_grid(xs: np.ndarray) -> list[dict]:
    """Designs (kind, delta, x) around x*; delta = [d_theta, d_t, d_l, d_h]."""
    deltas: list[tuple[str, list[float]]] = [("nominal", [0.0, 0.0, 0.0, 0.0])]
    for i, steps in STEPS.items():
        for s in steps:
            for sign in (-1.0, 1.0):
                d = [0.0] * 4
                d[i] = sign * s
                deltas.append((f"one_at_a_time_{GEOM[i]}", d))
    deltas += [("theta_t_corner", [a, b, 0.0, 0.0]) for a in (-2.0, 2.0) for b in (-0.08, 0.08)]
    deltas += [("crossing_margin_extreme", [0.0, 0.0, 0.1, -0.1]), ("crossing_margin_extreme", [0.0, 0.0, -0.1, 0.1])]
    deltas += [("all_variable_corner", [-2.0, -0.08, 0.1, -0.1]), ("all_variable_corner", [2.0, 0.08, -0.1, 0.1])]
    deltas += [("dense_t", [0.0, s, 0.0, 0.0]) for s in (-0.06, -0.02, 0.02, 0.06)]
    c0 = float(crossing_clearance_mm(xs)[0])
    deltas += [("finite_wall_boundary", [0.0, 0.0, 0.0, c - c0]) for c in CLEARANCES_MM]
    deltas += [("noncrossing_t", [0.0, s, 0.0, CLEARANCES_MM[-1] - c0]) for s in (-0.08, -0.04, 0.04, 0.08)]
    return [{"kind": k, "delta": d, "x": (np.asarray(xs, dtype=np.float64) + d).tolist()} for k, d in deltas]


def main(workers: int = 6) -> dict:
    """Runs the missing FEA rows in parallel and writes the summary JSON."""
    t = json.loads((ROOT / "truth.json").read_text(encoding="utf-8"))
    xs = np.array([t["x_star"][k] for k in GEOM])
    grid = tolerance_grid(xs)
    if np.any(geometric_violation(np.array([g["x"] for g in grid])) > 0.0):
        raise ValueError("a perturbed design violates the geometric constraints g0-g3")
    done = set(pd.read_csv(RUNS)["design_id"]) if RUNS.exists() else set()
    todo = [i for i in range(len(grid)) if i not in done]
    logger.info("tolerance grid: %d designs, %d to run", len(grid), len(todo))
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for i, row in zip(todo, pool.map(_evaluate, [(grid[i]["x"], (16, 32, 96)) for i in todo]), strict=True):
            pd.DataFrame([{**row, "design_id": i}]).to_csv(RUNS, mode="a", header=not RUNS.exists(), index=False)
    df = pd.read_csv(RUNS).sort_values("design_id").reset_index(drop=True)
    sy = get_settings().alsi10mg.strength_limits.yield_strength_mpa
    rows = []
    for g, r in zip(grid, df.to_dict("records"), strict=True):
        rows.append({**g, "f1_hz": r["first_natural_freq_hz"], "transmissibility": r["transmissibility_ratio"],
                     "payload_grms": r["payload_grms"], "mass_kg": r["m_structural_kg"],
                     "sigma_3sigma_mpa": r["peak_3sigma_stress_mpa"],
                     "ms_yield": sy / (FS_YIELD * r["peak_3sigma_stress_mpa"]) - 1.0,
                     "crossing_margin": float(regime_feature(np.array([g["x"]]))[0]),
                     "crossing_clearance_mm": float(crossing_clearance_mm(g["x"])[0])})
    nom = rows[0]
    assert [rows[i]["delta"] for i in (3, 4, 7, 8, 9, 10, 11, 12)] == [  # indices used by the slopes below
        [-2.0, 0, 0, 0], [2.0, 0, 0, 0], [0, -0.08, 0, 0], [0, 0.08, 0, 0], [0, 0, -0.1, 0], [0, 0, 0.1, 0], [0, 0, 0, -0.1], [0, 0, 0, 0.1]]
    tol_rows = [r for r in rows if r["kind"] not in SWEEP_KINDS]  # the 21 print-tolerance analyses of x*
    f1 = np.array([r["f1_hz"] for r in tol_rows])

    def t_sweep(kinds: tuple[str, ...], dh: float) -> dict:
        pts = sorted((r["x"][1], r["f1_hz"]) for r in rows
                     if (r["kind"] in kinds or r["kind"].endswith("thickness_t")) and r["delta"][3] == dh)
        return {"t_mm": [p[0] for p in pts], "f1_hz": [p[1] for p in pts],
                "strictly_increasing": bool(np.all(np.diff([p[1] for p in pts]) > 0.0))}

    dh_nc = next(r["delta"][3] for r in rows if r["kind"] == "noncrossing_t")
    f1_t = {"x_star_crossing": t_sweep(("nominal", "dense_t"), 0.0),
            "noncrossing_c_0p30": t_sweep(("finite_wall_boundary", "noncrossing_t"), dh_nc)}
    boundary = sorted((r["crossing_clearance_mm"], r["f1_hz"], r["mass_kg"]) for r in rows
                      if r["kind"] in ("nominal", "finite_wall_boundary"))
    out = {
        "fea_base": "16x32 chassis, converged panel C^H (RVE 96, jitter seed 0, epsilon 1e-5)",
        "x_star": dict(zip(GEOM, xs.tolist(), strict=True)), "fs_yield": FS_YIELD, "yield_strength_mpa": sy,
        "designs": rows,
        "f1_vs_thickness": f1_t,
        "finite_wall_boundary_sweep": {"clearance_mm": [b[0] for b in boundary], "f1_hz": [b[1] for b in boundary],
                                       "mass_kg": [b[2] for b in boundary]},
        "summary": {
            "n_designs": len(tol_rows), "n_designs_total": len(rows), "f1_nominal_hz": nom["f1_hz"],
            "f1_min_hz": float(f1.min()), "f1_max_hz": float(f1.max()),
            "f1_rel_change_min": float(f1.min() / nom["f1_hz"] - 1), "f1_rel_change_max": float(f1.max() / nom["f1_hz"] - 1),
            "t_min": min(r["transmissibility"] for r in tol_rows), "t_max": max(r["transmissibility"] for r in tol_rows),
            "mass_min_kg": min(r["mass_kg"] for r in tol_rows), "mass_max_kg": max(r["mass_kg"] for r in tol_rows),
            "ms_yield_min": min(r["ms_yield"] for r in tol_rows),
            "crossing_margin_min": min(r["crossing_margin"] for r in tol_rows),
            "crossing_margin_max": max(r["crossing_margin"] for r in tol_rows),
            "n_non_crossing": int(sum(r["crossing_margin"] > 0 for r in tol_rows)),
            "crossing_clearance_min_mm": min(r["crossing_clearance_mm"] for r in rows),
            "crossing_clearance_max_mm": max(r["crossing_clearance_mm"] for r in rows),
            "n_finite_wall_clear": int(sum(r["crossing_clearance_mm"] > 0 for r in rows)),
            "f1_strictly_increasing_in_t": all(v["strictly_increasing"] for v in f1_t.values()),
            # one-at-a-time local slopes from the +-largest steps (central differences)
            "df1_dtheta_hz_per_deg": (rows[4]["f1_hz"] - rows[3]["f1_hz"]) / 4.0,
            "df1_dt_hz_per_mm": (rows[8]["f1_hz"] - rows[7]["f1_hz"]) / 0.16,
            "df1_dl_hz_per_mm": (rows[10]["f1_hz"] - rows[9]["f1_hz"]) / 0.2,
            "df1_dh_hz_per_mm": (rows[12]["f1_hz"] - rows[11]["f1_hz"]) / 0.2,
        },
    }
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    logger.info("Wrote %s: f1 %.1f-%.1f Hz", OUT, f1.min(), f1.max())
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main(*(int(a) for a in sys.argv[1:]))
