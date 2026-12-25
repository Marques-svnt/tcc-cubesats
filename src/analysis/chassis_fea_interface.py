"""Shared geometry, materials and mesh of the 3D 1U chassis FE model (scikit-fem and Code_Aster).

Units follow the Code_Aster convention: mm, N, tonne, MPa, s.

Model: four solid corner rails (isotropic AlSi10Mg), four side panels with the homogenized
re-entrant tensor C^H (from ``bloch_floquet``), and solid top/bottom frames. The 1.0 kg avionics
payload is smeared over the rails as non-structural mass (the PC/104 stack hangs on the rails).
P-POD supports: DZ = 0 on the rail feet, DX/DY = 0 on the rail faces that slide on the deployer
guides. Both solvers read the same linear tetrahedral mesh; P2 / TETRA10 is built on top of it.
"""

import logging
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field

from src.core.settings import get_settings

logger = logging.getLogger(__name__)
_MAT = get_settings().alsi10mg.material


class ChassisModelConfig(BaseModel):
    """Geometry, materials, payload and discretization of the chassis model."""

    width_mm: float = Field(default=100.0, gt=0.0)
    height_mm: float = Field(default=113.5, gt=0.0)
    rail_side_mm: float = Field(default=8.5, gt=0.0)
    panel_thickness_mm: float = Field(default=1.6, gt=0.0)
    frame_height_mm: float = Field(default=3.0, gt=0.0)
    payload_mass_kg: float = Field(default=1.0, ge=0.0)
    solid_young_modulus_mpa: float = Field(default=_MAT.young_modulus_gpa * 1e3, gt=0.0)
    solid_poisson_ratio: float = Field(default=_MAT.poisson_ratio, gt=-1.0, lt=0.5)
    solid_density_kg_m3: float = Field(default=_MAT.density_kg_m3, gt=0.0)
    damping_ratio: float = Field(default=0.02, gt=0.0, lt=1.0)
    theta_deg: float = Field(default=65.75, gt=0.0, lt=90.0)
    thickness_t_mm: float = Field(default=0.613, gt=0.0)
    length_l_mm: float = Field(default=10.42, gt=0.0)
    height_h_mm: float = Field(default=14.85, gt=0.0)
    # C^H in RVE axes (x = panel width, y = panel thickness, z = launch axis), MPa; None = computed
    panel_c_matrix_mpa: list[list[float]] | None = None
    panel_relative_density: float | None = Field(default=None, gt=0.0, le=1.0)
    homogenization_mesh: int = Field(default=96, ge=8)
    homogenization_void_ratio: float = Field(default=1e-5, gt=0.0, lt=1.0)
    homogenization_jitter_seed: int | None = 0  # None = regular sub-grid (FUV v2, aliased)
    n_div_xy: int = Field(default=8, ge=1)
    n_div_z: int = Field(default=16, ge=1)
    n_through_thickness: int = Field(
        default=1, ge=1
    )  # P2 layers across the panel wall (and rail band)
    excitation_axis: Literal["x", "y", "z"] = "z"
    # guided_rails: DZ on the rail feet + DX/DY on the rail faces in the deployer guides;
    # elastic_guides: DZ on the rail feet + springs (guide_stiffness_n_per_mm in total per lateral axis) on those faces;
    # clamped_feet: DX = DY = DZ = 0 on the rail feet only (cantilever, no guides)
    support: Literal["guided_rails", "elastic_guides", "clamped_feet"] = "guided_rails"
    guide_stiffness_n_per_mm: float = Field(default=1e4, ge=0.0)


@dataclass
class ChassisMesh:
    """Linear tetrahedral mesh with element regions and boundary node sets."""

    mesh: Any
    regions: dict[str, np.ndarray]
    element_volumes: np.ndarray
    base_nodes: np.ndarray
    guide_x_nodes: np.ndarray
    guide_y_nodes: np.ndarray
    payload_nodes: np.ndarray


@dataclass
class ChassisMaterials:
    """Material data in model units (MPa, tonne/mm^3)."""

    c_rail: np.ndarray
    c_panel_x: np.ndarray
    c_panel_y: np.ndarray
    rho_solid: float
    rho_rail: float
    rho_panel: float
    panel_relative_density: float


@dataclass
class ChassisFEAResult:
    """Modal and random-vibration results of one chassis analysis."""

    frequencies_hz: list[float]
    effective_mass_fraction_z: list[float]
    structural_mass_kg: float
    rigid_body_mass_kg: float
    payload_grms: float = 0.0
    transmissibility: float = 0.0
    peak_3sigma_von_mises_mpa: float = 0.0
    peak_stress_region: str = ""
    peak_3sigma_by_region: dict[str, float] | None = None
    stress_psd_freq_hz: list[float] | None = None
    stress_psd_mpa2_hz: list[float] | None = None
    payload_psd_g2_hz: list[float] | None = None
    max_top_disp_3sigma_mm: float = (
        0.0  # rail tops, along the excitation axis, relative to the base
    )
    panel_relative_density: float = 0.0
    fields: dict[str, Any] | None = (
        None  # numpy internals, only with solve_chassis(keep_fields=True)
    )


def isotropic_c(e_mpa: float, nu: float) -> np.ndarray:
    """Isotropic 6x6 stiffness (Voigt xx, yy, zz, yz, xz, xy; engineering shear)."""
    lam, mu = e_mpa * nu / ((1 + nu) * (1 - 2 * nu)), e_mpa / (2 * (1 + nu))
    c = np.diag([lam + 2 * mu] * 3 + [mu] * 3)
    c[:3, :3] += lam * (1 - np.eye(3))
    return c


def swap_xy(c: np.ndarray) -> np.ndarray:
    """Re-expresses a Voigt tensor after exchanging the x and y axes (yz <-> xz)."""
    perm = [1, 0, 2, 4, 3, 5]
    return c[np.ix_(perm, perm)]


def _grid(a: float, b: float, n: int, extra: list[float]) -> np.ndarray:
    return np.unique(np.round(np.concatenate([np.linspace(a, b, n + 1), extra]), 9))


def build_chassis_mesh(cfg: ChassisModelConfig) -> ChassisMesh:
    """Builds the structured tetrahedral mesh of rails, panels and frames.

    Args:
        cfg: Chassis configuration.

    Returns:
        ChassisMesh with element regions (``rail``, ``panel_x``, ``panel_y``, ``frame``) and
        node sets for the P-POD supports and the payload attachment.
    """
    from skfem import MeshTet

    w, h, r, tp, fh = (
        cfg.width_mm,
        cfg.height_mm,
        cfg.rail_side_mm,
        cfg.panel_thickness_mm,
        cfg.frame_height_mm,
    )
    layers = np.linspace(0.0, tp, cfg.n_through_thickness + 1)
    xs = _grid(r, w - r, cfg.n_div_xy, [*layers, *(w - layers)])
    zs = _grid(fh, h - fh, cfg.n_div_z, [0.0, h])
    full = MeshTet.init_tensor(xs, xs, zs)
    cx, cy, cz = full.p[:, full.t].mean(axis=1)

    in_rail_x = (cx < r) | (cx > w - r)
    in_rail_y = (cy < r) | (cy > w - r)
    rail = in_rail_x & in_rail_y
    ring = in_rail_x | in_rail_y
    frame = ring & ~rail & ((cz < fh) | (cz > h - fh))
    panel_x = ~rail & ~frame & ((cx < tp) | (cx > w - tp))
    panel_y = ~rail & ~frame & ((cy < tp) | (cy > w - tp))
    keep = rail | frame | panel_x | panel_y
    mesh = MeshTet(full.p, full.t[:, keep]).remove_unused_nodes()

    labels = {
        "rail": rail[keep],
        "frame": frame[keep],
        "panel_x": panel_x[keep],
        "panel_y": panel_y[keep],
    }
    regions = {k: np.flatnonzero(v) for k, v in labels.items()}
    x, y, z = mesh.p
    tol = 1e-9
    rail_nodes = np.unique(mesh.t[:, regions["rail"]])
    on_rail = np.zeros(mesh.p.shape[1], dtype=bool)
    on_rail[rail_nodes] = True
    foot_x = (x < r + tol) | (x > w - r - tol)
    foot_y = (y < r + tol) | (y > w - r - tol)
    mid_z = zs[np.argmin(np.abs(zs - h / 2.0))]

    vols = (
        np.abs(
            np.einsum(
                "ij,ij->j",
                np.cross(
                    mesh.p[:, mesh.t[1]] - mesh.p[:, mesh.t[0]],
                    mesh.p[:, mesh.t[2]] - mesh.p[:, mesh.t[0]],
                    axis=0,
                ),
                mesh.p[:, mesh.t[3]] - mesh.p[:, mesh.t[0]],
            )
        )
        / 6.0
    )
    out = ChassisMesh(
        mesh=mesh,
        regions=regions,
        element_volumes=vols,
        base_nodes=np.flatnonzero(on_rail & (z < tol)),
        guide_x_nodes=np.flatnonzero(on_rail & foot_y & ((x < tol) | (x > w - tol))),
        guide_y_nodes=np.flatnonzero(on_rail & foot_x & ((y < tol) | (y > w - tol))),
        payload_nodes=np.flatnonzero(on_rail & (np.abs(z - mid_z) < tol)),
    )
    logger.info(
        "Chassis mesh: %d nodes, %d tets (%s)",
        mesh.p.shape[1],
        mesh.t.shape[1],
        {k: len(v) for k, v in regions.items()},
    )
    return out


def chassis_materials(cfg: ChassisModelConfig, mesh: ChassisMesh) -> ChassisMaterials:
    """Assembles material data; computes C^H of the panel cell when it is not given.

    Args:
        cfg: Chassis configuration.
        mesh: Chassis mesh (rail volume is needed to smear the payload mass).

    Returns:
        ChassisMaterials in model units.
    """
    c_panel, rho_rel = cfg.panel_c_matrix_mpa, cfg.panel_relative_density
    if c_panel is None or rho_rel is None:
        from src.analysis.bloch_floquet import BlochFloquetAnalyzer

        hom = BlochFloquetAnalyzer().compute_orthotropic_homogenized_tensor(
            cfg.theta_deg,
            cfg.thickness_t_mm,
            cfg.length_l_mm,
            cfg.height_h_mm,
            cfg.homogenization_mesh,
            void_ratio=cfg.homogenization_void_ratio,
            jitter_seed=cfg.homogenization_jitter_seed,
        )
        scale = cfg.solid_young_modulus_mpa / (BlochFloquetAnalyzer.ALSI10MG_E_GPA * 1e3)
        c_panel = (
            c_panel
            if c_panel is not None
            else (np.asarray(hom["c_matrix_gpa"]) * 1e3 * scale).tolist()
        )
        rho_rel = rho_rel if rho_rel is not None else hom["relative_density_voxel"]
    c_y = np.asarray(
        c_panel, dtype=float
    )  # RVE axes coincide with global axes for the y-normal panels
    rho_s = cfg.solid_density_kg_m3 * 1e-12  # kg/m^3 -> t/mm^3
    rail_vol = mesh.element_volumes[mesh.regions["rail"]].sum()
    # shortcut: payload smeared over the rails (no rotary inertia of the stack); upgrade to a lumped mass + RBE3 when the stack geometry is fixed
    rho_rail = rho_s + cfg.payload_mass_kg * 1e-3 / rail_vol
    return ChassisMaterials(
        c_rail=isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio),
        c_panel_x=swap_xy(c_y),
        c_panel_y=c_y,
        rho_solid=rho_s,
        rho_rail=rho_rail,
        rho_panel=rho_s * float(rho_rel),
        panel_relative_density=float(rho_rel),
    )
