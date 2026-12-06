"""C19: non-dominance of x* among the 230 FEA samples, TOPSIS on the FEA data, weight sensitivity (F7-T03, G1).

Formulation A (original, guided rails; top-level keys): structural mass (min), T = G_rms/14.1 (min), f1 (max),
feasibility g0-g4. Diagnostics: spread of T over the DoE and effective mass of the guided first mode.
Formulation B (cell-controlled objectives): structural mass (min), f1 with clamped feet (max; lateral/racking
stiffness that the panels provide when the guides do not hold, F7-T02), wall stress bound
Sigma_panel K_t / rho_voxel (min; guided rails, x excitation, 3 sigma), feasibility g0-g3 (DfAM) and
MS_wall = S_y / (2.0 sigma_bound) - 1 > 0 (analysis-only factor of GSFC-STD-7000B).
Both on the same converged base (F7-T01 DoE, x* FUV v3.0). The "fea" phase computes the Formulation B
responses of every DoE row and of x* (resumable): data/processed/f1_c19_formulation_b_fea.csv.

Usage: python -m scripts.run_f1_c19_nondominance_topsis [fea] [report]   (default: both)
Output: data/processed/f1_c19_nondominance_topsis.json
"""

import itertools
import json
import logging
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

from src.optimization.nsga2_optimizer import topsis_closeness

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
OBJ = ["m_structural_kg", "transmissibility_ratio", "first_natural_freq_hz"]
WEIGHTS = (0.35, 0.45, 0.20)  # V19
BENEFIT = (False, False, True)
OBJ_B = ["m_structural_kg", "f1_clamped_feet_hz", "wall_bound_sigma_3sigma_mpa"]
WEIGHTS_B = (1 / 3, 1 / 3, 1 / 3)
BENEFIT_B = (False, True, False)
FS_WALL = 2.0  # GSFC-STD-7000B analysis-only yield factor (C15)
FORM_B_CSV = P / "f1_c19_formulation_b_fea.csv"
GEOM = ["theta_deg", "thickness_t", "length_l", "height_h"]


def feasible(df: pd.DataFrame) -> np.ndarray:
    """NSGA-II constraints g0 (free cell core), g1 (theta >= 45), g2 (t >= 0.5), g3 (gap >= 1.5), g4 (f1 >= 100)."""
    th = np.radians(df.theta_deg)
    return ((df.height_h - (df.length_l * np.sin(th) + df.thickness_t) > 0) & (df.theta_deg >= 45.0)
            & (df.thickness_t >= 0.5) & (2 * df.length_l * np.cos(th) - 2 * df.thickness_t >= 1.5)
            & (df.first_natural_freq_hz >= 100.0)).to_numpy()


def to_min(f: np.ndarray, benefit: tuple = BENEFIT) -> np.ndarray:
    """Objective matrix in minimization form (benefit objectives negated)."""
    return f * np.where(benefit, -1.0, 1.0)


def _form_b_job(args: tuple[int, list[float]]) -> dict:
    """Formulation B responses of one design: converged C^H, guided x random response, clamped-feet f1."""
    from threadpoolctl import threadpool_limits

    from scripts.run_f1_c11_local_stress import KT
    from src.analysis.bloch_floquet import BlochFloquetAnalyzer
    from src.analysis.chassis_fea_interface import ChassisModelConfig
    from src.analysis.scikit_fem_chassis_solver import _VM_Q, solve_chassis

    row, x = args
    with threadpool_limits(limits=1):
        hom = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(*x)
        common = {**dict(zip(("theta_deg", "thickness_t_mm", "length_l_mm", "height_h_mm"), x, strict=True)),
                  "n_div_xy": 16, "n_div_z": 32, "panel_c_matrix_mpa": (np.asarray(hom["c_matrix_gpa"]) * 1e3).tolist(),
                  "panel_relative_density": hom["relative_density_voxel"]}
        g = solve_chassis(ChassisModelConfig(**common, excitation_axis="x"), keep_fields=True)
        c = solve_chassis(ChassisModelConfig(**common, support="clamped_feet"), n_modes=3, random_vibration=False)
    c_h = g.fields["c_panel_rve_axes"]
    m_h = c_h.T @ _VM_Q @ c_h
    sigma_panel = 3.0 * math.sqrt(max(float(np.einsum("ab,eba->e", m_h, cov).max()) for cov in g.fields["panel_strain_cov"].values()))
    rho = hom["relative_density_voxel"]
    return {"row": row, **dict(zip(GEOM, x, strict=True)), "relative_density_voxel": rho,
            "m_structural_kg": g.structural_mass_kg, "f1_guided_hz": g.frequencies_hz[0],
            "effective_mass_fraction_mode1_x": g.effective_mass_fraction_z[0],
            "f1_clamped_feet_hz": c.frequencies_hz[0], "panel_macro_sigma_3sigma_x_mpa": sigma_panel,
            "wall_bound_sigma_3sigma_mpa": sigma_panel * KT / rho,
            "e_z_over_rho_gpa": hom["e_z_gpa"] / rho, "g_xz_over_rho_gpa": hom["g_xz_gpa"] / rho, "nu_zx": hom["nu_zx_eff"]}


def x_star_geometry() -> list[float]:
    """x* geometry (frozen since T06; t06_optimization_validation.json)."""
    xs = json.loads((P / "t06_optimization_validation.json").read_text())["x_star"]
    return [xs[k] for k in GEOM]


def run_form_b_fea(workers: int = 5) -> None:
    """Formulation B FEA of every DoE row (row = index) and of x* (row = -1); appends to FORM_B_CSV."""
    from scripts.regenerate_real_fea_dataset import _init_worker

    doe = pd.read_csv(P / "real_fea_chassis_doe.csv")
    jobs = [(-1, x_star_geometry())] + [(i, r) for i, r in enumerate(doe[GEOM].to_numpy().tolist())]
    done = set(pd.read_csv(FORM_B_CSV)["row"]) if FORM_B_CSV.exists() else set()
    todo = [j for j in jobs if j[0] not in done]
    logger.info("C19 formulation B: %d of %d designs to run", len(todo), len(jobs))
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as pool:
        for k, rec in enumerate(pool.map(_form_b_job, todo), 1):
            pd.DataFrame([rec]).to_csv(FORM_B_CSV, mode="a", header=not FORM_B_CSV.exists(), index=False)
            if k % 10 == 0:
                logger.info("C19 formulation B %d/%d", k, len(todo))


def analyze(f: np.ndarray, f_xs: np.ndarray, feas: np.ndarray, info: pd.DataFrame, obj: list[str],
            weights: tuple, benefit: tuple) -> dict:
    """Dominance of x*, Pareto front, TOPSIS rank and weight sensitivity of x* among the feasible FEA rows."""
    def dominators(mask: np.ndarray) -> list[int]:
        a, b = to_min(f[mask], benefit), to_min(f_xs, benefit)
        return np.flatnonzero(mask)[np.all(a <= b, axis=1) & np.any(a < b, axis=1)].tolist()

    out: dict = {"objectives": obj, "benefit": benefit, "n_samples": int(len(f)), "n_feasible": int(feas.sum()),
                 "x_star_objectives": dict(zip(obj, f_xs.tolist(), strict=True))}
    for label, mask in (("all", np.ones(len(f), bool)), ("feasible", feas)):
        dom = dominators(mask)
        pts = np.vstack([to_min(f[mask], benefit), to_min(f_xs, benefit)])
        front = NonDominatedSorting().do(pts, only_non_dominated_front=True)
        out[f"dominance_{label}"] = {
            "x_star_non_dominated": not dom, "n_dominating_samples": len(dom),
            "dominating_samples": info.iloc[dom][[*GEOM, *obj]].to_dict("records"),
            "pareto_front_size_with_x_star": int(len(front)),
        }
    cand = np.vstack([f[feas], f_xs])
    cl = topsis_closeness(cand, weights, benefit)
    rank = int((cl > cl[-1]).sum()) + 1
    best = int(np.argmax(cl))
    out["topsis_fea_data"] = {"weights": weights, "x_star_closeness": float(cl[-1]), "x_star_rank": rank,
                              "n_alternatives": int(len(cand)),
                              "winner": "x_star" if best == len(cand) - 1 else info[feas].iloc[best][[*GEOM, *obj]].to_dict()}
    front = NonDominatedSorting().do(to_min(cand, benefit), only_non_dominated_front=True)
    cl_f = topsis_closeness(cand[front], weights, benefit)
    out["pareto_front"] = {"n_points": int(len(front)), "x_star_on_front": bool((front == len(cand) - 1).any()),
                           "objectives": cand[front].tolist()}
    if (front == len(cand) - 1).any():
        i_xs = int(np.flatnonzero(front == len(cand) - 1)[0])
        out["topsis_fea_pareto_front"] = {"n_alternatives": int(len(front)), "x_star_closeness": float(cl_f[i_xs]),
                                          "x_star_rank": int((cl_f > cl_f[i_xs]).sum()) + 1,
                                          "winner_objectives": dict(zip(obj, cand[front][int(np.argmax(cl_f))].tolist(), strict=True))}
        # knee proxy: most balanced front point, lowest sum of min-max normalized objectives
        z = to_min(cand[front], benefit)
        z = (z - z.min(0)) / np.maximum(np.ptp(z, axis=0), 1e-300)
        knee_score = 1.0 - z.sum(axis=1)  # sum of normalized objectives: low = close to the ideal corner
        out["knee"] = {"x_star_knee_rank": int((knee_score > knee_score[i_xs]).sum()) + 1,
                       "knee_objectives": dict(zip(obj, cand[front][int(np.argmax(knee_score))].tolist(), strict=True)),
                       "definition": "rank of 1 - sum of min-max normalized objectives on the front (1 = most balanced)"}
    grid = [w for w in itertools.product(np.arange(0.05, 0.951, 0.05), repeat=2) if 1.0 - sum(w) > 1e-9]
    ranks = []
    for w1, w2 in grid:
        c = topsis_closeness(cand, (w1, w2, 1.0 - w1 - w2), benefit)
        ranks.append(int((c > c[-1]).sum()) + 1)
    ranks_a = np.asarray(ranks)
    local = [r for (w1, w2), r in zip(grid, ranks, strict=True)
             if math.isclose(abs(w1 - weights[0]) + abs(w2 - weights[1]), 0.0, abs_tol=0.101)]
    out["topsis_weight_sensitivity"] = {
        "grid_step": 0.05, "n_weight_vectors": len(grid),
        "fraction_x_star_rank1": float(np.mean(ranks_a == 1)), "fraction_x_star_top5": float(np.mean(ranks_a <= 5)),
        "rank_median": float(np.median(ranks_a)), "rank_max": int(ranks_a.max()),
        "rank_range_within_0.1_of_nominal": [int(min(local)), int(max(local))],
    }
    return out


def main() -> None:
    """Writes the C19 artifact (Formulation A at the top level, Formulation B under 'formulation_b')."""
    from src.core.settings import get_settings

    doe = pd.read_csv(P / "real_fea_chassis_doe.csv")
    xs = json.loads((P / "x_star_fuv_v30.json").read_text())["fea"]
    f_xs = np.array([xs[k] for k in OBJ])
    out = {"basis": "DoE rows and x* on the same F7-T01 converged C^H (RVE 96, jitter 0, eps 1e-5), 16x32 chassis",
           **analyze(doe[OBJ].to_numpy(), f_xs, feasible(doe), doe, OBJ, WEIGHTS, BENEFIT)}
    fb = pd.read_csv(FORM_B_CSV).sort_values("row")
    xb, rows = fb[fb.row == -1].iloc[0], fb[fb.row >= 0].reset_index(drop=True)
    if not np.allclose(rows[GEOM].to_numpy(), doe[GEOM].to_numpy(), rtol=0, atol=1e-12):
        raise RuntimeError("formulation B FEA rows do not match the DoE geometry")
    t = doe["transmissibility_ratio"]
    base = json.loads((P / "f1_baselines.json").read_text())["summary"]
    out["formulation_a_diagnostics"] = {
        "transmissibility_min": float(t.min()), "transmissibility_max": float(t.max()),
        "transmissibility_relative_range": float((t.max() - t.min()) / t.mean()),
        "f1_guided_effective_mass_fraction_mode1_x": {"median": float(rows.effective_mass_fraction_mode1_x.median()),
                                                      "max": float(rows.effective_mass_fraction_mode1_x.max()),
                                                      "x_star": float(xb.effective_mass_fraction_mode1_x)},
        "x_star_vs_open_skeleton_f1_hz": {s: {"x_star": base["x_star"][s]["f1_hz"], "skeleton": base["open_skeleton_no_panels"][s]["f1_hz"]}
                                          for s in ("guided_rails", "clamped_feet")},
        "f1_guided_formB_vs_doe_max_rel_diff": float((rows.f1_guided_hz / doe.first_natural_freq_hz - 1).abs().max()),
    }
    sy = get_settings().alsi10mg.strength_limits.yield_strength_mpa
    ms = sy / (FS_WALL * rows.wall_bound_sigma_3sigma_mpa) - 1.0
    feas_b = feasible(doe) & (ms > 0.0).to_numpy()  # g0-g3 + MS_wall (g4, f1 >= 100 Hz, is inactive: f1 > 250 Hz)
    out["formulation_b"] = {
        "constraints": "g0-g3 (DfAM), g4 and MS_wall = S_y / (2.0 sigma_bound) - 1 > 0", "fs_wall": FS_WALL,
        "x_star_ms_wall": float(sy / (FS_WALL * xb.wall_bound_sigma_3sigma_mpa) - 1.0),
        "n_ms_wall_negative": int((ms <= 0).sum()),
        "x_star_responses": xb.to_dict(),
        **analyze(rows[OBJ_B].to_numpy(), xb[OBJ_B].to_numpy(dtype=float), feas_b, rows, OBJ_B, WEIGHTS_B, BENEFIT_B),
        "spearman_objectives": {f"{a}|{b}": float(rows[a].corr(rows[b], method="spearman"))
                                for a, b in itertools.combinations([*OBJ_B, "f1_guided_hz", "e_z_over_rho_gpa", "g_xz_over_rho_gpa"], 2)},
    }
    path = P / "f1_c19_nondominance_topsis.json"
    path.write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    logger.info("C19 A: dominators(all)=%d, TOPSIS rank=%d; B: x* on front %s, rank %d", out["dominance_all"]["n_dominating_samples"],
                out["topsis_fea_data"]["x_star_rank"], out["formulation_b"]["pareto_front"]["x_star_on_front"],
                out["formulation_b"]["topsis_fea_data"]["x_star_rank"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    phases = sys.argv[1:] or ["fea", "report"]
    if "fea" in phases:
        run_form_b_fea()
    if "report" in phases:
        main()
