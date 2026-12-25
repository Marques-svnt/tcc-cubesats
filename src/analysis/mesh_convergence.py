"""Richardson extrapolation and Grid Convergence Index (Celik et al. 2008, J. Fluids Eng. 130:078001)."""

import math
from collections.abc import Sequence

import numpy as np
from scipy.optimize import brentq


def richardson_extrapolation(
    n_elements: Sequence[float], values: Sequence[float], safety_factor: float = 1.25
) -> dict:
    """Observed order, extrapolated value and GCI from the three finest of a mesh sequence.

    The characteristic size is ``h = 1 / n``; refinement ratios may differ between levels (the
    order is then the root of Celik's eq. 3 with the ``q(p)`` term).

    Args:
        n_elements: Elements per characteristic direction, one per mesh (any order).
        values: Solution functional on each mesh.
        safety_factor: GCI factor (1.25 for three or more meshes, Roache).

    Returns:
        Dictionary with ``observed_order``, ``extrapolated``, ``gci_fine`` (relative),
        ``relative_error_fine`` and ``monotonic``; order and limit are NaN if the
        convergence is oscillatory or stalled.
    """
    pairs = sorted(zip(n_elements, values, strict=True))[-3:]
    if len(pairs) < 3:
        raise ValueError("Richardson extrapolation needs at least three meshes.")
    (n3, f3), (n2, f2), (n1, f1) = pairs  # 1 = finest
    r21, r32 = n1 / n2, n2 / n3
    e21, e32 = f2 - f1, f3 - f2
    out = {
        "n_used": [n3, n2, n1],
        "values_used": [f3, f2, f1],
        "r21": r21,
        "r32": r32,
        "relative_error_fine": abs(e21 / f1) if f1 else math.nan,
    }
    if e21 == 0.0 or e32 == 0.0 or e32 / e21 <= 0.0:
        return {
            **out,
            "monotonic": False,
            "observed_order": math.nan,
            "extrapolated": math.nan,
            "gci_fine": math.nan,
        }

    def residual(
        p: float,
    ) -> float:  # e32/e21 = r21^p (r32^p - 1) / (r21^p - 1) for f = f_exact + c h^p
        return math.log(e32 / e21) - p * math.log(r21) - math.log((r32**p - 1.0) / (r21**p - 1.0))

    grid = [10.0**k for k in np.linspace(-3.0, 1.3, 87)]
    res = [residual(p) for p in grid]
    brackets = [
        (a, b) for a, b, ra, rb in zip(grid, grid[1:], res, res[1:], strict=False) if ra * rb <= 0.0
    ]
    p = brentq(residual, *brackets[0], xtol=1e-14) if brackets else math.nan
    if math.isnan(p):
        return {
            **out,
            "monotonic": True,
            "observed_order": math.nan,
            "extrapolated": math.nan,
            "gci_fine": math.nan,
        }
    f_ext = (r21**p * f1 - f2) / (r21**p - 1.0)
    return {
        **out,
        "monotonic": True,
        "observed_order": p,
        "extrapolated": f_ext,
        "gci_fine": safety_factor * abs(e21 / f1) / (r21**p - 1.0),
    }
