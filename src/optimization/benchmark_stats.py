"""F3 / C17: indicators and statistics for the multi-seed MOO benchmark.

Objectives are minimized. HV is computed after the affine map f -> (f - ideal) / (ref - ideal), so the
reference point is (1, 1, 1) and HV lies in [0, 1] for every algorithm and budget.
"""

from collections.abc import Sequence

import numpy as np
from pymoo.indicators.hv import HV
from scipy.stats import mannwhitneyu


def normalized_hv(f: np.ndarray, ideal: np.ndarray, ref: np.ndarray) -> float:
    """Hypervolume of the points f (N, M) in the [ideal, ref] box normalized to the unit cube."""
    f = np.atleast_2d(np.asarray(f, dtype=np.float64))
    if f.size == 0:
        return 0.0
    z = (f - ideal) / (np.asarray(ref, dtype=np.float64) - ideal)
    z = z[np.all(z < 1.0, axis=1)]
    return float(HV(ref_point=np.ones(z.shape[1]))(z)) if len(z) else 0.0


def anytime_hv(
    f: np.ndarray, cv: np.ndarray, budgets: Sequence[int], ideal: np.ndarray, ref: np.ndarray
) -> np.ndarray:
    """Normalized HV of the feasible archive of the first b evaluations (in evaluation order), per budget b."""
    feas = np.asarray(cv) <= 0.0
    return np.array([normalized_hv(np.asarray(f)[:b][feas[:b]], ideal, ref) for b in budgets])


def holm_adjust(p: Sequence[float]) -> np.ndarray:
    """Holm-Bonferroni step-down adjusted p-values (family-wise error control)."""
    p = np.asarray(p, dtype=np.float64)
    order = np.argsort(p)
    adj_sorted = np.minimum(np.maximum.accumulate(p[order] * (len(p) - np.arange(len(p)))), 1.0)
    out = np.empty_like(p)
    out[order] = adj_sorted
    return out


def vargha_delaney_a12(a: Sequence[float], b: Sequence[float]) -> float:
    """A12 = P(A > B) + 0.5 P(A = B), from the Mann-Whitney U statistic."""
    return float(mannwhitneyu(a, b).statistic / (len(a) * len(b)))


def geometric_violation(x: np.ndarray) -> np.ndarray:
    """Summed violation of the geometric constraints g0-g3 of NSGA2Optimizer for rows [theta, t, l, h] (0 = feasible)."""
    x = np.atleast_2d(np.asarray(x, dtype=np.float64))
    theta, t, ln, h = x.T
    r = np.radians(theta)
    gap = h - (ln * np.sin(r) + t)
    powder = 2.0 * ln * np.cos(r) - 2.0 * t
    return (
        np.where(gap <= 0.0, 1.0 - gap / h, 0.0)
        + np.maximum(45.0 - theta, 0.0) / 45.0
        + np.maximum(0.50 - t, 0.0) / 0.50
        + np.maximum(1.50 - powder, 0.0) / 1.50
    )
