"""3D modal and GEVS random-vibration solver of the 1U chassis in scikit-fem (P2 tetrahedra).

Base-excitation along the launch axis z: with the influence vector r (unit z translation),
the relative motion obeys M u'' + C u' + K u = -M r a_b. Modal superposition with
M-normalized modes phi_i, participation Gamma_i = phi_i^T M r and modal damping zeta gives
q_i(w) = -Gamma_i / (w_i^2 - w^2 + 2 i zeta w_i w) per unit base acceleration. The payload
response is the absolute z acceleration averaged over the payload nodes; the mean-square von
Mises stress uses the Segalman quadratic form on the modal stress covariance. A static residual
vector (mode-acceleration correction) accounts for the quasi-static response of truncated modes.
"""

import logging
import math

import numpy as np
from scipy import sparse
from threadpoolctl import threadpool_limits

from src.analysis.chassis_fea_interface import (
    ChassisFEAResult,
    ChassisModelConfig,
    build_chassis_mesh,
    chassis_materials,
)
from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

logger = logging.getLogger(__name__)
G0_MM_S2 = 9806.65
_VM_Q = np.array(
    [[1.0, -0.5, -0.5, 0, 0, 0], [-0.5, 1.0, -0.5, 0, 0, 0], [-0.5, -0.5, 1.0, 0, 0, 0],
     [0, 0, 0, 3.0, 0, 0], [0, 0, 0, 0, 3.0, 0], [0, 0, 0, 0, 0, 3.0]]
)


def _voigt_strain(grad: np.ndarray) -> np.ndarray:
    """Engineering Voigt strain (6, ...) from a displacement gradient (3, 3, ...)."""
    e = 0.5 * (grad + np.swapaxes(grad, 0, 1))
    return np.stack([e[0, 0], e[1, 1], e[2, 2], 2 * e[1, 2], 2 * e[0, 2], 2 * e[0, 1]])


def _assemble(cfg: ChassisModelConfig):
    """Assembles K and M (P2) region by region and returns the solver context."""
    from skfem import BilinearForm, Basis, ElementTetP2, ElementVector, asm
    from skfem.helpers import dot, grad

    cm = build_chassis_mesh(cfg)
    mat = chassis_materials(cfg, cm)
    elem = ElementVector(ElementTetP2())
    full = Basis(cm.mesh, elem)
    region_c = {"rail": mat.c_rail, "frame": mat.c_rail, "panel_x": mat.c_panel_x, "panel_y": mat.c_panel_y}
    region_rho = {"rail": mat.rho_rail, "frame": mat.rho_solid, "panel_x": mat.rho_panel, "panel_y": mat.rho_panel}

    k_mat = sparse.csr_matrix((full.N, full.N))
    m_mat = sparse.csr_matrix((full.N, full.N))
    bases = {}
    for name, idx in cm.regions.items():
        if len(idx) == 0:
            continue
        b = Basis(cm.mesh, elem, elements=idx)
        c, rho = region_c[name], region_rho[name]

        @BilinearForm
        def stiff(u, v, w, c=c):
            return np.einsum("i...,ij,j...->...", _voigt_strain(grad(v)), c, _voigt_strain(grad(u)))

        @BilinearForm
        def mass(u, v, w, rho=rho):
            return rho * dot(u, v)

        k_mat = k_mat + asm(stiff, b)
        m_mat = m_mat + asm(mass, b)
        bases[name] = (b, c)

    def comp_dofs(c: int, node_ids: np.ndarray) -> np.ndarray:
        """Vertex and mid-edge DOFs of component c lying on the node set (edges with both ends in it)."""
        mark = np.zeros(cm.mesh.p.shape[1], dtype=bool)
        mark[node_ids] = True
        edges = np.flatnonzero(mark[cm.mesh.edges[0]] & mark[cm.mesh.edges[1]])
        return np.concatenate([full.nodal_dofs[c, node_ids], full.edge_dofs[c, edges]])

    fixed = np.unique(np.concatenate([
        comp_dofs(2, cm.base_nodes), comp_dofs(0, cm.guide_x_nodes), comp_dofs(1, cm.guide_y_nodes)
    ]))
    r = np.zeros(full.N)
    r[np.concatenate([full.nodal_dofs[2], full.edge_dofs[2]])] = 1.0
    structural_mass_t = sum(
        cm.element_volumes[idx].sum() * (mat.rho_solid if n in ("rail", "frame") else mat.rho_panel)
        for n, idx in cm.regions.items()
    )
    return cm, full, k_mat.tocsr(), m_mat.tocsr(), fixed, r, bases, structural_mass_t, mat


def solve_chassis(
    cfg: ChassisModelConfig,
    n_modes: int = 30,
    random_vibration: bool = True,
    f_cut_hz: float = 4000.0,
    max_modes: int = 480,
) -> ChassisFEAResult:
    """Modal analysis and (optionally) GEVS random-vibration response of the chassis.

    Args:
        cfg: Chassis configuration.
        n_modes: Minimum number of modes extracted and superposed.
        f_cut_hz: The modal basis is enlarged until it reaches this frequency (static residual beyond).
        max_modes: Upper bound on the number of extracted modes.
        random_vibration: Whether to compute the payload G_rms and the 3-sigma von Mises stress.

    Returns:
        ChassisFEAResult (frequencies, effective mass fractions along z, masses, response).
    """
    from scipy.sparse.linalg import eigsh

    cm, full, k_mat, m_mat, fixed, r, bases, structural_mass_t, mat = _assemble(cfg)
    free = np.setdiff1d(np.arange(full.N), fixed)
    k_ff, m_ff = k_mat[free][:, free].tocsc(), m_mat[free][:, free].tocsc()
    # Extract at least n_modes and keep doubling until the basis reaches f_cut (2x the GEVS band)
    k = n_modes
    with threadpool_limits(limits=1):
        while True:
            lam, phi_f = eigsh(k_ff, k=k, M=m_ff, sigma=0.0, which="LM")
            if not random_vibration or math.sqrt(lam.max()) / (2 * math.pi) >= f_cut_hz or k >= max_modes:
                break
            k = min(2 * k, max_modes)
    order = np.argsort(lam)
    lam, phi_f = lam[order], phi_f[:, order]
    phi_f /= np.sqrt(np.einsum("ij,ij->j", phi_f, m_ff @ phi_f))
    omega = np.sqrt(lam)
    load = (m_mat @ r)[free]
    gamma = phi_f.T @ load
    total_mass = float(r @ (m_mat @ r))
    res = ChassisFEAResult(
        frequencies_hz=(omega / (2 * math.pi)).tolist(),
        effective_mass_fraction_z=(gamma**2 / total_mass).tolist(),
        structural_mass_kg=structural_mass_t * 1e3,
        rigid_body_mass_kg=total_mass * 1e3,
        panel_relative_density=mat.panel_relative_density,
    )
    if not random_vibration:
        return res

    f = np.geomspace(20.0, 2000.0, 4000)
    w = 2 * math.pi * f
    psd = np.asarray(evaluate_nasa_gevs_psd(f), dtype=float)  # g^2/Hz
    # modal coordinates per unit base acceleration (mm/s^2 -> per g below)
    h = -gamma[:, None] / (lam[:, None] - w[None, :] ** 2 + 2j * cfg.damping_ratio * omega[:, None] * w[None, :])
    # Static residual vector (mode-acceleration correction): quasi-static part of the truncated modes
    from scipy.sparse.linalg import splu

    with threadpool_limits(limits=1):
        u_static = splu(k_ff).solve(-load)
    residual = u_static + phi_f @ (gamma / lam)
    phi_f = np.column_stack([phi_f, residual])
    h = np.vstack([h, np.ones_like(w)])
    payload = np.isin(free, full.nodal_dofs[2, cm.payload_nodes])
    rel_acc = -(w**2) * (phi_f[payload].mean(axis=0) @ h)  # per unit base acceleration
    t_abs = 1.0 + rel_acc
    res.payload_psd_g2_hz = (np.abs(t_abs) ** 2 * psd).tolist()
    base_grms = math.sqrt(np.trapezoid(psd, f))
    res.payload_grms = float(math.sqrt(np.trapezoid(np.abs(t_abs) ** 2 * psd, f)))
    res.transmissibility = res.payload_grms / base_grms

    # modal covariance per g^2 of base acceleration: W_ij = int H_i conj(H_j) PSD df * g0^2
    w_cov = np.real(np.trapezoid(h[:, None, :] * h.conj()[None, :, :] * psd, f, axis=-1)) * G0_MM_S2**2
    phi_full = np.zeros((full.N, phi_f.shape[1]))
    phi_full[free] = phi_f
    peak, region = 0.0, ""
    for name, (b, c) in bases.items():
        sig = np.stack([
            np.einsum("ij,j...->i...", c, _voigt_strain(b.interpolate(phi_full[:, i]).grad))
            for i in range(phi_f.shape[1])
        ])  # (modes, 6, nel, nqp)
        sig = (sig * b.dx[None, None]).sum(-1) / b.dx.sum(-1)[None, None]  # element averages
        msq = np.einsum("iae,ab,jbe,ij->e", sig, _VM_Q, sig, w_cov)
        vm3 = 3.0 * float(np.sqrt(np.max(msq)))
        if vm3 > peak:
            peak, region, sig_crit = vm3, name, sig[:, :, int(np.argmax(msq))]
    res.peak_3sigma_von_mises_mpa = peak
    res.peak_stress_region = region
    # Equivalent von Mises stress PSD at the critical element: Re(s(f)^H Q s(f)) G_base(f)
    s_f = sig_crit.T @ h * G0_MM_S2  # (6, nf) stress per unit-g base acceleration
    res.stress_psd_freq_hz = f.tolist()
    res.stress_psd_mpa2_hz = (np.real(np.einsum("af,ab,bf->f", s_f.conj(), _VM_Q, s_f)) * psd).tolist()
    logger.info("Chassis FEA: f1=%.1f Hz, Grms=%.3f g (T=%.3f), 3sigma_vm=%.2f MPa in %s",
                res.frequencies_hz[0], res.payload_grms, res.transmissibility, peak, region)
    return res


def evaluate_chassis_design(
    theta_deg: float,
    thickness_t: float,
    length_l: float,
    height_h: float,
    n_div_xy: int = 12,
    n_div_z: int = 24,
    homogenization_mesh: int = 32,
    n_modes: int = 30,
) -> dict:
    """Evaluates one design point with the real chassis FEA (one DoE row).

    Raises:
        ValueError: If the cell is undefined (``h <= l sin(theta)``: no re-entrant RVE).

    Returns:
        Row dictionary conforming to ``CubeSatFeaDatasetSchema``.
    """
    from src.core.geometry import calculate_relative_density, validate_dfam_constraints

    if height_h <= length_l * math.sin(math.radians(theta_deg)):
        raise ValueError(f"Undefined cell: h={height_h:.3f} <= l sin(theta)={length_l * math.sin(math.radians(theta_deg)):.3f}")
    cfg = ChassisModelConfig(
        theta_deg=theta_deg, thickness_t_mm=thickness_t, length_l_mm=length_l, height_h_mm=height_h,
        n_div_xy=n_div_xy, n_div_z=n_div_z, homogenization_mesh=homogenization_mesh,
    )
    res = solve_chassis(cfg, n_modes=n_modes)
    is_dfam, _ = validate_dfam_constraints(theta_deg, thickness_t, length_l, height_h)
    return {
        "theta_deg": theta_deg,
        "thickness_t": thickness_t,
        "length_l": length_l,
        "height_h": height_h,
        "relative_density": float(calculate_relative_density(theta_deg, thickness_t, length_l, height_h)),
        "relative_density_voxel": res.panel_relative_density,
        "is_dfam_valid": bool(is_dfam),
        "m_structural_kg": res.structural_mass_kg,
        "first_natural_freq_hz": res.frequencies_hz[0],
        "peak_3sigma_stress_mpa": res.peak_3sigma_von_mises_mpa,
        "payload_grms": res.payload_grms,
        "transmissibility_ratio": res.payload_grms / 14.1,
        "effective_mass_z_captured": float(np.sum(res.effective_mass_fraction_z)),
        "execution_mode": "scikit_fem_p2",
    }
