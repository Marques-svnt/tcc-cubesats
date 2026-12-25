"""3D modal and GEVS random-vibration solver of the 1U chassis in scikit-fem (P2 tetrahedra).

Base-excitation along ``cfg.excitation_axis`` (z = launch axis): with the influence vector r (unit translation),
the relative motion obeys M u'' + C u' + K u = -M r a_b. Modal superposition with
M-normalized modes phi_i, participation Gamma_i = phi_i^T M r and modal damping zeta gives
q_i(w) = -Gamma_i / (w_i^2 - w^2 + 2 i zeta w_i w) per unit base acceleration. The payload
response is the absolute z acceleration averaged over the payload nodes; the mean-square von
Mises stress uses the Segalman quadratic form on the modal stress covariance. A static residual
vector (mode-acceleration correction) accounts for the quasi-static response of truncated modes.
"""

import logging
import math
from functools import lru_cache

import numpy as np
from scipy import sparse
from threadpoolctl import threadpool_limits

from src.analysis.chassis_fea_interface import (
    ChassisFEAResult,
    ChassisModelConfig,
    build_chassis_mesh,
    chassis_materials,
    isotropic_c,
)
from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

logger = logging.getLogger(__name__)
G0_MM_S2 = 9806.65
_VM_Q = np.array(
    [
        [1.0, -0.5, -0.5, 0, 0, 0],
        [-0.5, 1.0, -0.5, 0, 0, 0],
        [-0.5, -0.5, 1.0, 0, 0, 0],
        [0, 0, 0, 3.0, 0, 0],
        [0, 0, 0, 0, 3.0, 0],
        [0, 0, 0, 0, 0, 3.0],
    ]
)


def _voigt_strain(grad: np.ndarray) -> np.ndarray:
    """Engineering Voigt strain (6, ...) from a displacement gradient (3, 3, ...)."""
    e = 0.5 * (grad + np.swapaxes(grad, 0, 1))
    return np.stack([e[0, 0], e[1, 1], e[2, 2], 2 * e[1, 2], 2 * e[0, 2], 2 * e[0, 1]])


def _element_strain(b, u: np.ndarray) -> np.ndarray:
    """Element-averaged engineering Voigt strain (6, nel) of the displacement field u on basis b."""
    e = _voigt_strain(b.interpolate(u).grad)
    return (e * b.dx[None]).sum(-1) / b.dx.sum(-1)[None]


# Config fields that fix the mesh, the P2 bases and the rail/frame matrices (masses cached at unit density)
_INVARIANT_FIELDS = (
    "width_mm",
    "height_mm",
    "rail_side_mm",
    "panel_thickness_mm",
    "frame_height_mm",
    "n_div_xy",
    "n_div_z",
    "n_through_thickness",
    "solid_young_modulus_mpa",
    "solid_poisson_ratio",
)


def _stiffness_form(c: np.ndarray):
    from skfem import BilinearForm
    from skfem.helpers import grad

    @BilinearForm
    def stiff(u, v, w):
        return np.einsum("i...,ij,j...->...", _voigt_strain(grad(v)), c, _voigt_strain(grad(u)))

    return stiff


def _mass_form(rho: float):
    from skfem import BilinearForm
    from skfem.helpers import dot

    @BilinearForm
    def mass(u, v, w):
        return rho * dot(u, v)

    return mass


@lru_cache(
    maxsize=1
)  # shortcut: one chassis geometry at a time (the DoE); raise maxsize if scripts alternate meshes
def _invariant_part(key: tuple):
    """Mesh, P2 bases, rail+frame stiffness and their unit-density mass matrices (independent of the panel cell)."""
    from skfem import Basis, ElementTetP2, ElementVector, asm

    cfg = ChassisModelConfig(**dict(zip(_INVARIANT_FIELDS, key, strict=True)))
    cm = build_chassis_mesh(cfg)
    elem = ElementVector(ElementTetP2())
    full = Basis(cm.mesh, elem)
    bases = {n: Basis(cm.mesh, elem, elements=idx) for n, idx in cm.regions.items() if len(idx)}
    stiff = _stiffness_form(isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio))
    k_inv = sparse.csr_matrix((full.N, full.N))
    m_unit = {}
    for n in ("rail", "frame"):
        if n in bases:
            k_inv = k_inv + asm(stiff, bases[n])
            m_unit[n] = asm(_mass_form(1.0), bases[n])
    return cm, full, bases, k_inv, m_unit


def _assemble(cfg: ChassisModelConfig):
    """Assembles K and M (P2): cached rail/frame part plus the panel regions, and returns the solver context."""
    from skfem import asm

    cm, full, region_bases, k_mat, m_unit = _invariant_part(
        tuple(getattr(cfg, f) for f in _INVARIANT_FIELDS)
    )
    mat = chassis_materials(cfg, cm)
    region_c = {
        "rail": mat.c_rail,
        "frame": mat.c_rail,
        "panel_x": mat.c_panel_x,
        "panel_y": mat.c_panel_y,
    }
    region_rho = {
        "rail": mat.rho_rail,
        "frame": mat.rho_solid,
        "panel_x": mat.rho_panel,
        "panel_y": mat.rho_panel,
    }

    m_mat = sparse.csr_matrix((full.N, full.N))
    for name, m1 in m_unit.items():
        m_mat = m_mat + region_rho[name] * m1
    for name in ("panel_x", "panel_y"):
        if name in region_bases:
            k_mat = k_mat + asm(_stiffness_form(region_c[name]), region_bases[name])
            m_mat = m_mat + asm(_mass_form(region_rho[name]), region_bases[name])
    bases = {name: (b, region_c[name]) for name, b in region_bases.items()}

    def comp_dofs(c: int, node_ids: np.ndarray) -> np.ndarray:
        """Vertex and mid-edge DOFs of component c lying on the node set (edges with both ends in it)."""
        mark = np.zeros(cm.mesh.p.shape[1], dtype=bool)
        mark[node_ids] = True
        edges = np.flatnonzero(mark[cm.mesh.edges[0]] & mark[cm.mesh.edges[1]])
        return np.concatenate([full.nodal_dofs[c, node_ids], full.edge_dofs[c, edges]])

    k_spring = sparse.csr_matrix((full.N, full.N))
    if cfg.support == "guided_rails":
        fixed_sets = [
            comp_dofs(2, cm.base_nodes),
            comp_dofs(0, cm.guide_x_nodes),
            comp_dofs(1, cm.guide_y_nodes),
        ]
    elif cfg.support == "elastic_guides":
        fixed_sets = [comp_dofs(2, cm.base_nodes)]
        guide = [comp_dofs(0, cm.guide_x_nodes), comp_dofs(1, cm.guide_y_nodes)]
        # shortcut: total stiffness split equally over the vertex and mid-edge DOFs (not a P2-consistent face spring);
        # upgrade to a boundary-integrated spring if the guide contact pressure distribution matters
        k_diag = np.zeros(full.N)
        for g in guide:
            np.add.at(k_diag, g, cfg.guide_stiffness_n_per_mm / len(g))
        k_spring = sparse.diags(k_diag).tocsr()
        k_mat = k_mat + k_spring
    else:  # clamped_feet
        fixed_sets = [comp_dofs(c, cm.base_nodes) for c in range(3)]
    fixed = np.unique(np.concatenate(fixed_sets))
    axis = "xyz".index(cfg.excitation_axis)
    r = np.zeros(full.N)
    r[np.concatenate([full.nodal_dofs[axis], full.edge_dofs[axis]])] = 1.0
    structural_mass_t = sum(
        cm.element_volumes[idx].sum() * (mat.rho_solid if n in ("rail", "frame") else mat.rho_panel)
        for n, idx in cm.regions.items()
    )
    return cm, full, k_mat.tocsr(), m_mat.tocsr(), fixed, r, bases, structural_mass_t, k_spring, mat


def solve_chassis(
    cfg: ChassisModelConfig,
    n_modes: int = 30,
    random_vibration: bool = True,
    f_cut_hz: float = 4000.0,
    max_modes: int = 480,
    keep_fields: bool = False,
) -> ChassisFEAResult:
    """Modal analysis and (optionally) GEVS random-vibration response of the chassis.

    Args:
        cfg: Chassis configuration.
        n_modes: Minimum number of modes extracted and superposed.
        f_cut_hz: The modal basis is enlarged until it reaches this frequency (static residual beyond).
        max_modes: Upper bound on the number of extracted modes.
        random_vibration: Whether to compute the payload G_rms and the 3-sigma von Mises stress.
        keep_fields: Attach numpy internals to ``res.fields``: panel macro-strain modal matrix and
            covariance in RVE axes (C11 localization), transfer functions, 1 g quasi-static strains
            and stresses, and the static reaction per unit base acceleration (equilibrium check).

    Returns:
        ChassisFEAResult (frequencies, effective mass fractions along the excitation axis, masses, response).
    """
    from scipy.sparse.linalg import LinearOperator, eigsh, splu

    cm, full, k_mat, m_mat, fixed, r, bases, structural_mass_t, k_spring, mat = _assemble(cfg)
    free = np.setdiff1d(np.arange(full.N), fixed)
    k_ff, m_ff = k_mat[free][:, free].tocsc(), m_mat[free][:, free].tocsc()
    # Extract at least n_modes and keep doubling until the basis reaches f_cut (2x the GEVS band)
    k = n_modes
    with threadpool_limits(limits=1):
        lu = splu(k_ff)
        op_inv = LinearOperator(k_ff.shape, matvec=lu.solve, dtype=k_ff.dtype)
        while True:
            lam, phi_f = eigsh(k_ff, k=k, M=m_ff, sigma=0.0, which="LM", OPinv=op_inv)
            if (
                not random_vibration
                or math.sqrt(lam.max()) / (2 * math.pi) >= f_cut_hz
                or k >= max_modes
            ):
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
    h = -gamma[:, None] / (
        lam[:, None] - w[None, :] ** 2 + 2j * cfg.damping_ratio * omega[:, None] * w[None, :]
    )
    # Static residual vector (mode-acceleration correction): quasi-static part of the truncated modes
    with threadpool_limits(limits=1):
        u_static = lu.solve(-load)
    del lu, op_inv
    residual = u_static + phi_f @ (gamma / lam)
    phi_f = np.column_stack([phi_f, residual])
    h = np.vstack([h, np.ones_like(w)])
    axis = "xyz".index(cfg.excitation_axis)
    payload = np.isin(free, full.nodal_dofs[axis, cm.payload_nodes])
    rel_acc = -(w**2) * (phi_f[payload].mean(axis=0) @ h)  # per unit base acceleration
    t_abs = 1.0 + rel_acc
    res.payload_psd_g2_hz = (np.abs(t_abs) ** 2 * psd).tolist()
    base_grms = math.sqrt(np.trapezoid(psd, f))  # Integrated GEVS PSD RMS (~14.1356 G_rms)
    res.payload_grms = float(math.sqrt(np.trapezoid(np.abs(t_abs) ** 2 * psd, f)))
    # NOTE (TCC-01): solve_chassis normalizes T by the integrated base PSD RMS (~14.1356 G_rms;
    # gives T ≈ 1.0896 for x_star, used by F1_baselines). By contrast, evaluate_chassis_design
    # normalizes transmissibility_ratio by the nominal GSFC-STD-7000B level 14.1 G_rms
    # (T = 1.09235 for x_star in truth.json). Kept distinct here to preserve frozen truth.json.
    res.transmissibility = res.payload_grms / base_grms

    # modal covariance per g^2 of base acceleration: W_ij = int Re(H_i conj(H_j)) PSD df * g0^2 (avoid (m,m,nf) 15 GB alloc)
    df = np.empty_like(f)
    df[0], df[1:-1], df[-1] = 0.5 * (f[1] - f[0]), 0.5 * (f[2:] - f[:-2]), 0.5 * (f[-1] - f[-2])
    wf = psd * df
    hr, hi = h.real, h.imag
    w_cov = ((hr * wf) @ hr.T + (hi * wf) @ hi.T) * G0_MM_S2**2
    phi_full = np.zeros((full.N, phi_f.shape[1]))
    phi_full[free] = phi_f
    rail_nodes = np.unique(cm.mesh.t[:, cm.regions["rail"]])
    top = full.nodal_dofs[axis, rail_nodes[cm.mesh.p[2, rail_nodes] > cfg.height_mm - 1e-9]]
    res.max_top_disp_3sigma_mm = 3.0 * float(
        np.sqrt(np.einsum("ni,ij,nj->n", phi_full[top], w_cov, phi_full[top], optimize=True).max())
    )
    peak, region, by_region = 0.0, "", {}
    fields: dict = {
        "panel_strain_modal": {},
        "panel_strain_cov": {},
        "static_stress_per_g": {},
        "static_panel_strain_per_g": {},
    }
    u_static_full = np.zeros(full.N)
    u_static_full[free] = u_static
    perm = [1, 0, 2, 4, 3, 5]  # panel_x material axes = RVE axes with x <-> y
    for name, (b, c) in bases.items():
        eps = np.stack(
            [_element_strain(b, phi_full[:, i]) for i in range(phi_f.shape[1])]
        )  # (modes, 6, nel)
        sig = np.einsum("ab,ibe->iae", c, eps)
        msq = np.einsum("iae,ab,jbe,ij->e", sig, _VM_Q, sig, w_cov, optimize=True)
        vm3 = 3.0 * float(np.sqrt(np.max(msq)))
        by_region[name] = vm3
        if vm3 > peak:
            peak, region, sig_crit = vm3, name, sig[:, :, int(np.argmax(msq))]
        if keep_fields:
            eps_s = _element_strain(b, u_static_full) * G0_MM_S2
            fields["static_stress_per_g"][name] = c @ eps_s
            if name.startswith("panel"):
                e_rve = eps[:, perm] if name == "panel_x" else eps
                fields["panel_strain_modal"][name] = e_rve
                fields["panel_strain_cov"][name] = np.einsum(
                    "iae,ibe->eab", e_rve, np.einsum("ij,jbe->ibe", w_cov, e_rve), optimize=True
                )
                fields["static_panel_strain_per_g"][name] = (
                    eps_s[perm] if name == "panel_x" else eps_s
                )
    res.peak_3sigma_von_mises_mpa = peak
    res.peak_stress_region = region
    res.peak_3sigma_by_region = by_region
    # Equivalent von Mises stress PSD at the critical element: Re(s(f)^H Q s(f)) G_base(f)
    s_f = sig_crit.T @ h * G0_MM_S2  # (6, nf) stress per unit-g base acceleration
    res.stress_psd_freq_hz = f.tolist()
    res.stress_psd_mpa2_hz = (
        np.real(np.einsum("af,ab,bf->f", s_f.conj(), _VM_Q, s_f)) * psd
    ).tolist()
    if keep_fields:
        reaction = (
            k_mat - k_spring
        ) @ u_static_full + m_mat @ r  # support forces: fixed DOFs and guide springs
        support = np.union1d(fixed, k_spring.nonzero()[0])
        fields.update(
            c_panel_rve_axes=mat.c_panel_y,
            h=h,
            freq_hz=f,
            base_psd_g2_hz=psd,
            w_cov=w_cov,
            static_reaction_per_unit_accel=float(r[support] @ reaction[support]),
        )
        res.fields = fields
    logger.info(
        "Chassis FEA: f1=%.1f Hz, Grms=%.3f g (T=%.3f), 3sigma_vm=%.2f MPa in %s",
        res.frequencies_hz[0],
        res.payload_grms,
        res.transmissibility,
        peak,
        region,
    )
    return res


def evaluate_chassis_design(
    theta_deg: float,
    thickness_t: float,
    length_l: float,
    height_h: float,
    n_div_xy: int = 12,
    n_div_z: int = 24,
    homogenization_mesh: int = 96,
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
        raise ValueError(
            f"Undefined cell: h={height_h:.3f} <= l sin(theta)={length_l * math.sin(math.radians(theta_deg)):.3f}"
        )
    cfg = ChassisModelConfig(
        theta_deg=theta_deg,
        thickness_t_mm=thickness_t,
        length_l_mm=length_l,
        height_h_mm=height_h,
        n_div_xy=n_div_xy,
        n_div_z=n_div_z,
        homogenization_mesh=homogenization_mesh,
    )
    res = solve_chassis(cfg, n_modes=n_modes)
    is_dfam, _ = validate_dfam_constraints(theta_deg, thickness_t, length_l, height_h)
    return {
        "theta_deg": theta_deg,
        "thickness_t": thickness_t,
        "length_l": length_l,
        "height_h": height_h,
        "relative_density": float(
            calculate_relative_density(theta_deg, thickness_t, length_l, height_h)
        ),
        "relative_density_voxel": res.panel_relative_density,
        "is_dfam_valid": bool(is_dfam),
        "m_structural_kg": res.structural_mass_kg,
        "first_natural_freq_hz": res.frequencies_hz[0],
        "peak_3sigma_stress_mpa": res.peak_3sigma_von_mises_mpa,
        "payload_grms": res.payload_grms,
        # NOTE (TCC-01): Normalized by the nominal GSFC-STD-7000B 14.1 G_rms level
        # (T = 1.09235 for x_star, matching truth.json and the DoE table). See solve_chassis()
        # for res.transmissibility, which divides by the integrated PSD RMS (~14.1356 G_rms).
        "transmissibility_ratio": res.payload_grms / 14.1,
        "effective_mass_z_captured": float(np.sum(res.effective_mass_fraction_z)),
        "execution_mode": "scikit_fem_p2",
    }
