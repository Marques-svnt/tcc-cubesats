"""Strut-level (local) von Mises stress from panel macro strains and the RVE strain localization (F1, C11).

For a solid voxel v with strain localization ``A_v`` the local stress is ``C_s A_v E`` for the macro strain
``E`` of a panel element. With the macro-strain covariance ``R_e = E[E E^T]`` of a random response,
``E[sigma_vm^2](e, v) = tr(M_v R_e)``, ``M_v = A_v^T C_s Q C_s A_v`` (``Q``: von Mises quadratic form).
"""

import numpy as np

from src.analysis.scikit_fem_chassis_solver import _VM_Q


def local_vm_forms(a_loc: np.ndarray, c_solid: np.ndarray) -> np.ndarray:
    """Quadratic forms ``M_v`` (nv, 6, 6) of the local von Mises stress per unit macro strain."""
    s = np.einsum("ab,vbc->vac", c_solid, a_loc)
    return np.einsum("vai,ab,vbj->vij", s, _VM_Q, s)


def max_local_msq(cov: np.ndarray, forms: np.ndarray, chunk: int = 512) -> tuple[float, int, int]:
    """Max over panel elements e and voxels v of ``tr(M_v R_e)``; returns (value, e, v)."""
    flat_m = forms.reshape(len(forms), 36)
    best = (-np.inf, -1, -1)
    for i0 in range(0, len(cov), chunk):
        msq = (
            cov[i0 : i0 + chunk].transpose(0, 2, 1).reshape(-1, 36) @ flat_m.T
        )  # tr(M R) = sum M_ab R_ba
        e, v = np.unravel_index(int(np.argmax(msq)), msq.shape)
        if msq[e, v] > best[0]:
            best = (float(msq[e, v]), int(i0 + e), int(v))
    return best


def family_axial_forms(
    a_loc: np.ndarray, c_solid: np.ndarray, family: np.ndarray, theta_deg: float
) -> np.ndarray:
    """Mean axial wall stress per unit macro strain, ``w_k`` (3, 6), of each wall family (F7-T02, M5).

    ``w_k . E`` is the average over the solid voxels of family k (0 vertical, 1 upper and 2 lower inclined wall,
    see :func:`src.analysis.bloch_floquet.reentrant_wall_family`) of the stress along the wall axis ``n_k``,
    ``n_k^T (C_s A_v E) n_k``: the axial force over area that drives Euler buckling (bending averages out).
    """
    import math

    c, s = math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))
    dirs = np.array([[0.0, 0.0, 1.0], [c, 0.0, -s], [c, 0.0, s]])
    proj = np.stack([d**2 for d in dirs.T], axis=1)  # (3, 3): n_x^2, n_y^2, n_z^2 per family
    proj = np.column_stack(
        [
            proj,
            2 * dirs[:, 1] * dirs[:, 2],
            2 * dirs[:, 0] * dirs[:, 2],
            2 * dirs[:, 0] * dirs[:, 1],
        ]
    )
    s_loc = np.einsum(
        "ab,vbc->vac", c_solid, a_loc
    )  # (nv, 6, 6) local stress per unit macro strain
    return np.stack([proj[k] @ s_loc[family == k].mean(axis=0) for k in range(3)])
