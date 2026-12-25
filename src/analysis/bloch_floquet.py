"""Bloch-Floquet Phononic Dispersion and Periodic RVE Homogenization Engine (scikit-fem).

Voxelizes the re-entrant (bow-tie) panel cell on a hexahedral ``MeshHex`` with element-wise
solid fractions, then (i) solves the six periodic macro-strain cell problems to obtain the
homogenized tensor C^H, and (ii) solves the Bloch-reduced Hermitian eigenproblem
[K(k) - omega^2 M(k)] phi = 0 along Gamma -> X -> M -> Gamma. For mm-scale cells the Bragg
regime lies at tens of kHz, far above the 20-2000 Hz GEVS random-vibration band.
"""

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy import linalg

from src.core.geometry import calculate_analytical_poisson_ratio, calculate_relative_density
from src.core.physics import calculate_gibson_ashby_modulus

logger = logging.getLogger(__name__)

E_VOID_RATIO: float = (
    1e-5  # ersatz void phase: E_void = 1e-5 E_s (and rho_void = 1e-5 rho_s); converged (F1 C02)
)
ALSI10MG_NU: float = 0.33


def _segment_distance(px: np.ndarray, pz: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Euclidean distance from points (px, pz) to the segment [a, b] in a plane."""
    d = b - a
    s = np.clip(((px - a[0]) * d[0] + (pz - a[1]) * d[1]) / float(d @ d), 0.0, 1.0)
    return np.hypot(px - (a[0] + s * d[0]), pz - (a[1] + s * d[1]))


def reentrant_wall_indicator(
    s: np.ndarray,
    z: np.ndarray,
    theta_deg: float,
    thickness_t: float,
    length_l: float,
    height_h: float,
) -> np.ndarray:
    """Solid indicator of the periodic re-entrant (bow-tie) wall pattern in a vertical plane.

    The motif is one vertical wall of height ``h`` plus two inclined walls of length ``l``
    at ``theta`` from the horizontal, tiled by the lattice vectors
    ``a1 = (l cos(theta), h - l sin(theta))`` and ``a2 = (l cos(theta), l sin(theta) - h)``,
    i.e. a rectangular cell ``2 l cos(theta) x 2 (h - l sin(theta))`` (same convention as
    :func:`src.core.geometry.calculate_relative_density`). A point is solid if it lies
    within ``t / 2`` of any wall centerline.

    Args:
        s: In-plane horizontal coordinates (mm).
        z: Vertical coordinates (mm).
        theta_deg: Inclined wall angle from the horizontal (deg).
        thickness_t: Wall thickness (mm).
        length_l: Inclined wall length (mm).
        height_h: Vertical wall height (mm).

    Returns:
        Boolean array with the shape of ``s``.
    """
    return (
        _wall_family_distance(s, z, theta_deg, length_l, height_h).min(axis=0) <= 0.5 * thickness_t
    )


def _wall_family_distance(
    s: np.ndarray, z: np.ndarray, theta_deg: float, length_l: float, height_h: float
) -> np.ndarray:
    """Distance (3, ...) to the centerlines of the vertical, upper-inclined and lower-inclined wall families."""
    th = math.radians(theta_deg)
    lc, ls = length_l * math.cos(th), length_l * math.sin(th)
    motif = [
        ((0.0, 0.0), (0.0, height_h)),
        ((0.0, height_h), (lc, height_h - ls)),
        ((0.0, 0.0), (lc, ls)),
    ]
    a1 = np.array([lc, height_h - ls])
    a2 = np.array([lc, ls - height_h])
    dist = np.full((3, *np.shape(s)), np.inf)
    for n1 in range(-3, 4):
        for n2 in range(-3, 4):
            shift = n1 * a1 + n2 * a2
            for k, (p0, p1) in enumerate(motif):
                dist[k] = np.minimum(
                    dist[k], _segment_distance(s, z, np.add(p0, shift), np.add(p1, shift))
                )
    return dist


def reentrant_wall_family(
    s: np.ndarray, z: np.ndarray, theta_deg: float, length_l: float, height_h: float
) -> np.ndarray:
    """Nearest wall family of each point: 0 vertical (axis z), 1 upper inclined (cos, -sin), 2 lower inclined (cos, sin)."""
    return np.argmin(_wall_family_distance(s, z, theta_deg, length_l, height_h), axis=0)


def x_brace_indicator(
    s: np.ndarray, z: np.ndarray, cell_mm: float, thickness_t: float
) -> np.ndarray:
    """Solid indicator of a square X-brace: walls of thickness t along both diagonals of a cell_mm square cell (45 deg)."""

    def to_line(
        u: np.ndarray,
    ) -> np.ndarray:  # distance to the nearest line u = n cell_mm, measured normal to the wall
        return np.abs(u - cell_mm * np.round(u / cell_mm)) / math.sqrt(2.0)

    return np.minimum(to_line(z - s), to_line(z + s)) <= 0.5 * thickness_t


def gyroid_sheet_indicator(
    x: np.ndarray, y: np.ndarray, z: np.ndarray, cell_mm: float, level: float
) -> np.ndarray:
    """Solid indicator of a sheet TPMS gyroid ``|sin X cos Y + sin Y cos Z + sin Z cos X| <= level``."""
    k = 2.0 * math.pi / cell_mm
    X, Y, Z = k * x, k * y, k * z
    return np.abs(np.sin(X) * np.cos(Y) + np.sin(Y) * np.cos(Z) + np.sin(Z) * np.cos(X)) <= level


@dataclass(slots=True)
class VoxelRVE:
    """Hexahedral periodic RVE with element-wise solid volume fraction ``phi``."""

    mesh: Any
    dims_mm: tuple[float, float, float]
    n_el: tuple[int, int, int]
    phi: np.ndarray

    @property
    def relative_density(self) -> float:
        """Exact solid volume fraction of the voxel model (uniform elements)."""
        return float(self.phi.mean())


def build_voxel_rve(
    indicator: Any,
    dims_mm: tuple[float, float, float],
    n_el: tuple[int, int, int],
    subsamples: int = 3,
    jitter_seed: int | None = 0,
) -> VoxelRVE:
    """Maps a solid indicator onto a structured ``MeshHex`` by sub-sampling each element.

    Args:
        indicator: Callable ``(x, y, z) -> bool array`` (mm).
        dims_mm: RVE edge lengths (Lx, Ly, Lz) in mm.
        n_el: Elements per axis (nx, ny, nz).
        subsamples: Sub-sample points per element axis used to compute ``phi``.
        jitter_seed: An integer (default 0) draws one random point per sub-cell (stratified jitter).
            None keeps the regular sub-grid of the FUV v2 artifacts, which aliases walls aligned with
            the mesh coherently along their whole length, so its solid fraction does not converge (F1, C03).

    Returns:
        VoxelRVE with element solid fractions ``phi`` in [0, 1].
    """
    from skfem import MeshHex

    mesh = MeshHex.init_tensor(
        *(np.linspace(0.0, d, n + 1) for d, n in zip(dims_mm, n_el, strict=True))
    )
    h = np.array(dims_mm) / np.array(n_el)
    centers = mesh.p[:, mesh.t].mean(axis=1)
    offs = (np.arange(subsamples) + 0.5) / subsamples - 0.5
    o = np.stack(np.meshgrid(offs, offs, offs, indexing="ij")).reshape(3, 1, -1)
    if jitter_seed is not None:
        o = (
            o
            + (np.random.default_rng(jitter_seed).random((3, centers.shape[1], o.shape[-1])) - 0.5)
            / subsamples
        )
    pts = centers[:, :, None] + h[:, None, None] * o
    phi = indicator(pts[0], pts[1], pts[2]).mean(axis=1)
    return VoxelRVE(mesh=mesh, dims_mm=tuple(dims_mm), n_el=tuple(n_el), phi=phi)


def _assemble_rve(
    rve: VoxelRVE, e_solid: float, rho_solid: float = 0.0, void_ratio: float = E_VOID_RATIO
) -> tuple[Any, Any, Any]:
    """Assembles element-wise heterogeneous stiffness (and optionally consistent mass) matrices."""
    from skfem import Basis, BilinearForm, ElementHex0, ElementHex1, ElementVector, asm
    from skfem.helpers import ddot, dot, eye, sym_grad, trace

    basis = Basis(rve.mesh, ElementVector(ElementHex1()), intorder=2)
    frac = basis.with_element(ElementHex0()).interpolate(void_ratio + (1.0 - void_ratio) * rve.phi)
    nu = ALSI10MG_NU

    @BilinearForm
    def stiffness(u: Any, v: Any, w: Any) -> Any:
        e = e_solid * w.frac
        lam, mu = e * nu / ((1.0 + nu) * (1.0 - 2.0 * nu)), e / (2.0 * (1.0 + nu))
        eps = sym_grad(u)
        return ddot(2.0 * mu * eps + lam * eye(trace(eps), 3), sym_grad(v))

    @BilinearForm
    def mass(u: Any, v: Any, w: Any) -> Any:
        return rho_solid * w.frac * dot(u, v)

    k_mat = asm(stiffness, basis, frac=frac)
    m_mat = asm(mass, basis, frac=frac) if rho_solid > 0.0 else None
    return basis, k_mat, m_mat


def _periodic_map(rve: VoxelRVE, basis: Any, wave_vector: np.ndarray | None = None) -> Any:
    """Sparse map from independent (master) DOFs to all DOFs of the periodic RVE.

    With ``wave_vector`` (rad/m) the map carries the Bloch-Floquet phase
    ``exp(i k . (x_slave - x_master))``; otherwise it imposes plain periodicity.
    """
    from scipy import sparse

    n = np.array(rve.n_el)[:, None]
    idx = np.rint(rve.mesh.p / (np.array(rve.dims_mm)[:, None] / n)).astype(int)
    wrapped = idx % n
    key = wrapped[0] + n[0, 0] * (wrapped[1] + n[1, 0] * wrapped[2])
    _, master = np.unique(key, return_inverse=True)
    n_master = int(master.max()) + 1
    if wave_vector is None:
        vals = np.ones(rve.mesh.p.shape[1])
    else:
        shift_m = ((idx - wrapped) * (np.array(rve.dims_mm)[:, None] / n)) * 1e-3
        vals = np.exp(1j * (np.asarray(wave_vector)[:, None] * shift_m).sum(axis=0))
    rows = np.concatenate([basis.nodal_dofs[c] for c in range(3)])
    cols = np.concatenate([3 * master + c for c in range(3)])
    data = np.tile(vals, 3)
    return sparse.csr_matrix((data, (rows, cols)), shape=(basis.N, 3 * n_master))


def _solve_cell_problems(
    rve: VoxelRVE, e_solid_gpa: float, void_ratio: float
) -> tuple[Any, Any, np.ndarray, np.ndarray]:
    """Solves the 6 periodic cell problems; returns (basis, K, total and macro displacement fields (N, 6))."""
    from scipy.sparse.linalg import splu

    basis, k_mat, _ = _assemble_rve(rve, e_solid_gpa, void_ratio=void_ratio)
    p_map = _periodic_map(rve, basis)[:, 3:]  # pin master node 0 (rigid translation)
    k_red = (p_map.T @ k_mat @ p_map).tocsr()
    x, y, z = rve.mesh.p
    zero = np.zeros_like(x)
    fields = [
        (x, zero, zero),
        (zero, y, zero),
        (zero, zero, z),
        (zero, z / 2.0, y / 2.0),
        (z / 2.0, zero, x / 2.0),
        (y / 2.0, x / 2.0, zero),
    ]
    u_macro = np.zeros((basis.N, 6))
    for j, comps in enumerate(fields):
        for c in range(3):
            u_macro[basis.nodal_dofs[c], j] = comps[c]
    rhs = -(p_map.T @ (k_mat @ u_macro))
    # One direct factorization serves the 6 load cases; Jacobi-CG degrades with the 1/epsilon contrast
    chi = splu(k_red.tocsc()).solve(rhs)
    return basis, k_mat, u_macro + p_map @ chi, u_macro


def homogenize_voxel_rve(
    rve: VoxelRVE, e_solid_gpa: float, void_ratio: float = E_VOID_RATIO
) -> tuple[np.ndarray, int]:
    """Periodic first-order homogenization: solves the 6 macro-strain cell problems.

    For each unit engineering macro-strain ``E^(kl)`` (Voigt: xx, yy, zz, yz, xz, xy) the
    periodic fluctuation ``chi`` solves ``P^T K P chi = -P^T K u_E`` (one master node pinned),
    and ``C^H_ij = (u_E^(i) + P chi^(i))^T K u_E^(j) / |Y|`` is the volume-averaged stress
    ``<sigma_j>`` of load case ``i``.

    Args:
        rve: Voxel RVE.
        e_solid_gpa: Young's modulus of the solid phase (GPa).
        void_ratio: Ersatz void stiffness ratio epsilon (E_void = epsilon E_s).

    Returns:
        Tuple of (symmetrized 6x6 ``C^H`` in GPa, number of FEM DOFs).
    """
    basis, k_mat, u_total, u_macro = _solve_cell_problems(rve, e_solid_gpa, void_ratio)
    volume = float(np.prod(rve.dims_mm))
    c_mat = (u_total.T @ (k_mat @ u_macro)) / volume
    return 0.5 * (c_mat + c_mat.T), int(basis.N)


def strain_localization(
    rve: VoxelRVE, e_solid_gpa: float, void_ratio: float = E_VOID_RATIO
) -> np.ndarray:
    """Element-averaged strain localization ``A_e`` (nel, 6, 6): local Voigt strain = ``A_e E`` for macro strain ``E``.

    Columns are the six unit engineering macro-strain cell problems of :func:`homogenize_voxel_rve`;
    the local stress in a solid voxel is ``C_s A_e E`` (used for strut-level stresses, F1 C11).
    """
    basis, _, u_total, _ = _solve_cell_problems(rve, e_solid_gpa, void_ratio)
    cols = []
    for j in range(6):
        g = basis.interpolate(u_total[:, j]).grad
        e = 0.5 * (g + np.swapaxes(g, 0, 1))
        v = np.stack([e[0, 0], e[1, 1], e[2, 2], 2 * e[1, 2], 2 * e[0, 2], 2 * e[0, 1]])
        cols.append((v * basis.dx[None]).sum(-1) / basis.dx.sum(-1)[None])
    return np.stack(cols, axis=-1).transpose(1, 0, 2)


def engineering_constants(c_mat: np.ndarray) -> dict[str, float]:
    """Orthotropic engineering constants from ``S^H = (C^H)^-1`` (Voigt xx, yy, zz, yz, xz, xy)."""
    s_mat = np.linalg.inv(c_mat)
    return {
        "e_x_gpa": float(1.0 / s_mat[0, 0]),
        "e_y_gpa": float(1.0 / s_mat[1, 1]),
        "e_z_gpa": float(1.0 / s_mat[2, 2]),
        "g_yz_gpa": float(1.0 / s_mat[3, 3]),
        "g_xz_gpa": float(1.0 / s_mat[4, 4]),
        "g_xy_gpa": float(1.0 / s_mat[5, 5]),
        "nu_zx_eff": float(-s_mat[0, 2] / s_mat[2, 2]),
        "nu_xz_eff": float(-s_mat[0, 2] / s_mat[0, 0]),
        "nu_xy_eff": float(-s_mat[0, 1] / s_mat[0, 0]),
    }


@dataclass(slots=True)
class PhononicBandgap:
    """Represents a validated elastodynamic frequency bandgap."""

    bandgap_index: int
    f_lower_hz: float
    f_upper_hz: float
    bandwidth_hz: float
    relative_width_percent: float
    is_in_target_launch_spectrum: bool  # True if overlaps 200 - 1200 Hz

    def to_dict(self) -> dict[str, Any]:
        """Converts bandgap to dictionary."""
        return {
            "bandgap_index": self.bandgap_index,
            "f_lower_hz": self.f_lower_hz,
            "f_upper_hz": self.f_upper_hz,
            "bandwidth_hz": self.bandwidth_hz,
            "relative_width_percent": self.relative_width_percent,
            "is_in_target_launch_spectrum": self.is_in_target_launch_spectrum,
        }


@dataclass(slots=True)
class DispersionAnalysisResult:
    """Consolidated phononic dispersion and homogenization results."""

    wave_vectors_k: list[float]
    k_path_labels: list[str]
    dispersion_bands_hz: list[list[float]]
    bandgaps: list[PhononicBandgap]
    effective_modulus_gpa: float
    effective_poisson_ratio: float
    relative_density: float
    has_target_bandgap: bool

    def to_dict(self) -> dict[str, Any]:
        """Converts result object to dictionary."""
        return {
            "num_k_points": len(self.wave_vectors_k),
            "k_path_labels": self.k_path_labels,
            "bandgaps": [bg.to_dict() for bg in self.bandgaps],
            "effective_modulus_gpa": self.effective_modulus_gpa,
            "effective_poisson_ratio": self.effective_poisson_ratio,
            "relative_density": self.relative_density,
            "has_target_bandgap": self.has_target_bandgap,
        }


class BlochFloquetAnalyzer:
    """Phononic band structure and elastodynamic dispersion solver."""

    ALSI10MG_E_GPA: float = 68.0
    ALSI10MG_RHO_KG_M3: float = 2680.0
    TARGET_BANDGAP_MIN_HZ: float = 200.0
    TARGET_BANDGAP_MAX_HZ: float = 1200.0

    def compute_dispersion_relation(
        self,
        theta_deg: float = 65.75,
        thickness_t: float = 0.613,
        length_l: float = 6.0,
        height_h: float = 9.0,
        num_k_samples: int = 40,
        num_modes: int = 6,
        mesh_subdivisions: int = 8,
    ) -> DispersionAnalysisResult:
        """Computes the Bloch-Floquet band structure of the voxelized 3D re-entrant RVE.

        Stiffness ``K`` and consistent mass ``M`` of the heterogeneous ``MeshHex`` RVE
        (:meth:`build_reentrant_rve`) are reduced with the Bloch map ``P(k)``
        (``u_slave = exp(i k . L) u_master``) and, for each wave vector on the path
        Gamma -> X -> M -> Gamma of the x-z plane, the Hermitian generalized eigenproblem
        ``det(P^H K P - omega^2 P^H M P) = 0`` is solved for the lowest ``num_modes`` bands.

        Args:
            theta_deg: Re-entrant angle in degrees.
            thickness_t: Strut thickness in mm.
            length_l: Strut length in mm.
            height_h: Vertical height in mm.
            num_k_samples: Number of wave vector points along boundary path.
            num_modes: Number of dispersion bands to compute.
            mesh_subdivisions: Hexahedral elements along the RVE x axis.

        Returns:
            DispersionAnalysisResult with dispersion curves and identified bandgaps.
        """
        from scipy.sparse.linalg import LinearOperator, eigsh, splu
        from threadpoolctl import threadpool_limits

        rve = self.build_reentrant_rve(
            theta_deg, thickness_t, length_l, height_h, mesh_subdivisions
        )
        ax_m, _, az_m = (d * 1e-3 for d in rve.dims_mm)
        basis, k_mat, m_mat = _assemble_rve(rve, self.ALSI10MG_E_GPA * 1e9, self.ALSI10MG_RHO_KG_M3)
        # Assembled in mm: K scales with length (x1e-3 -> SI), M with length^3 (x1e-9 -> SI)
        k_mat = k_mat * 1e-3
        m_mat = m_mat * 1e-9

        rho_rel = min(
            0.95, max(0.01, calculate_relative_density(theta_deg, thickness_t, length_l, height_h))
        )
        e_eff = calculate_gibson_ashby_modulus(rho_rel, solid_modulus_gpa=self.ALSI10MG_E_GPA)
        nu_eff = calculate_analytical_poisson_ratio(theta_deg, height_h, length_l)

        # Wave-vector path Gamma (0,0) -> X (pi/ax, 0) -> M (pi/ax, pi/az) -> Gamma in the x-z plane
        n_seg = max(num_k_samples // 3, 10)
        s_vals = np.arange(n_seg) / n_seg
        kx_x, kz_x = math.pi / ax_m, math.pi / az_m
        path = (
            [(s * kx_x, 0.0, s) for s in s_vals]
            + [(kx_x, s * kz_x, 1.0 + s) for s in s_vals]
            + [((1.0 - s) * kx_x, (1.0 - s) * kz_x, 2.0 + s) for s in np.arange(n_seg + 1) / n_seg]
        )
        k_values = [float(v) for _, _, v in path]

        bands_hz: list[list[float]] = [[] for _ in range(num_modes)]
        shift = -((2.0 * math.pi * 10.0) ** 2)  # below the rigid-body modes at Gamma
        # Small complex factorizations: BLAS thread contention made ARPACK ~10x slower
        with threadpool_limits(limits=1):
            for kx, kz, _ in path:
                p_map = _periodic_map(rve, basis, np.array([kx, 0.0, kz]))
                k_red = (p_map.conj().T @ k_mat @ p_map).tocsc()
                m_red = (p_map.conj().T @ m_mat @ p_map).tocsc()
                lu = splu((k_red - shift * m_red).tocsc())
                op_inv = LinearOperator(k_red.shape, matvec=lu.solve, dtype=complex)
                lam = eigsh(
                    k_red,
                    k=num_modes,
                    M=m_red,
                    sigma=shift,
                    OPinv=op_inv,
                    which="LM",
                    return_eigenvectors=False,
                )
                freqs = np.sort(np.sqrt(np.clip(lam.real, 0.0, None)) / (2.0 * math.pi))
                for m in range(num_modes):
                    bands_hz[m].append(float(freqs[m]))

        # 3. Detect complete phononic bandgaps (gap across entire Brillouin zone)
        bandgaps: list[PhononicBandgap] = []
        has_target = False

        for m in range(num_modes - 1):
            max_lower_band = max(bands_hz[m])
            min_upper_band = min(bands_hz[m + 1])

            if min_upper_band > max_lower_band:
                bw = min_upper_band - max_lower_band
                center_f = (min_upper_band + max_lower_band) / 2.0
                rel_w = (bw / center_f) * 100.0 if center_f > 0 else 0.0

                # Check if overlaps 200 - 1200 Hz
                overlaps = not (
                    min_upper_band < self.TARGET_BANDGAP_MIN_HZ
                    or max_lower_band > self.TARGET_BANDGAP_MAX_HZ
                )
                if overlaps:
                    has_target = True

                bandgaps.append(
                    PhononicBandgap(
                        bandgap_index=len(bandgaps) + 1,
                        f_lower_hz=float(round(max_lower_band, 2)),
                        f_upper_hz=float(round(min_upper_band, 2)),
                        bandwidth_hz=float(round(bw, 2)),
                        relative_width_percent=float(round(rel_w, 2)),
                        is_in_target_launch_spectrum=overlaps,
                    )
                )

        logger.info(
            "Bloch-Floquet analysis complete: %d bandgaps detected. Target bandgap present: %s",
            len(bandgaps),
            has_target,
        )

        return DispersionAnalysisResult(
            wave_vectors_k=k_values,
            k_path_labels=["Gamma", "X", "M", "Gamma"],
            dispersion_bands_hz=bands_hz,
            bandgaps=bandgaps,
            effective_modulus_gpa=float(e_eff),
            effective_poisson_ratio=float(nu_eff),
            relative_density=float(rho_rel),
            has_target_bandgap=has_target,
        )

    @staticmethod
    def build_reentrant_rve(
        theta_deg: float,
        thickness_t: float,
        length_l: float,
        height_h: float,
        mesh_subdivisions: int = 96,
        jitter_seed: int | None = 0,
    ) -> VoxelRVE:
        """Voxel RVE of the re-entrant panel: x-z bow-tie walls extruded along the panel depth y.

        Matches the CAD panel (walls of thickness ``t`` extruded through the panel depth). The
        RVE is ``2 l cos(theta)`` wide in x and ``2 (h - l sin(theta))`` tall in z; since the
        walls are invariant along y, one periodic element layer in y represents the extrusion
        exactly, so the solved fields are the full 3D (generalized plane-strain) response.

        Args:
            theta_deg: Inclined wall angle from the horizontal (deg).
            thickness_t: Wall thickness (mm).
            length_l: Inclined wall length (mm).
            height_h: Vertical wall height (mm).
            mesh_subdivisions: Hexahedral elements along x; z is scaled to keep square voxels.
            jitter_seed: Voxel sub-sampling mode (see :func:`build_voxel_rve`).

        Returns:
            VoxelRVE of the re-entrant cell.
        """
        th = math.radians(theta_deg)
        ax = 2.0 * length_l * math.cos(th)
        az = 2.0 * (height_h - length_l * math.sin(th))
        if ax <= 0.0 or az <= 0.0:
            raise ValueError(f"Degenerate re-entrant cell: width={ax:.3f} mm, height={az:.3f} mm.")
        n_z = max(int(round(mesh_subdivisions * az / ax)), 2)

        def indicator(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            return reentrant_wall_indicator(x, z, theta_deg, thickness_t, length_l, height_h)

        return build_voxel_rve(
            indicator,
            (ax, ax / mesh_subdivisions, az),
            (mesh_subdivisions, 1, n_z),
            jitter_seed=jitter_seed,
        )

    def compute_orthotropic_homogenized_tensor(
        self,
        theta_deg: float = 65.75,
        thickness_t: float = 0.613,
        length_l: float = 10.42,
        height_h: float = 14.85,
        mesh_subdivisions: int = 96,
        void_ratio: float = E_VOID_RATIO,
        jitter_seed: int | None = 0,
    ) -> dict[str, Any]:
        """Extracts the 6x6 homogenized constitutive tensor $\\mathbb{C}^H$ via `scikit-fem`.

        The re-entrant panel RVE (:meth:`build_reentrant_rve`) is voxelized on a ``MeshHex`` with
        element-wise moduli $E_e = E_s[\\epsilon + (1-\\epsilon)\\phi_e]$, $\\epsilon = 10^{-5}$, and the
        six periodic macro-strain cell problems are solved (:func:`homogenize_voxel_rve`).
        $\\mathbb{C}^H$ is the volume average of the resulting FEM stress fields and
        $\\mathbb{S}^H = (\\mathbb{C}^H)^{-1}$.

        Args:
            theta_deg: Re-entrant rib angle in degrees (default 65.75 deg).
            thickness_t: Strut thickness in mm (default 0.613 mm).
            length_l: Inclined rib length in mm (default 10.42 mm).
            height_h: Vertical rib height in mm (default 14.85 mm).
            mesh_subdivisions: Hexahedral elements along the RVE x axis (default 96).
            void_ratio: Ersatz void stiffness ratio epsilon (default 1e-5).
            jitter_seed: Voxel sub-sampling mode (see :func:`build_voxel_rve`).

        Returns:
            Dictionary containing ``c_matrix_gpa`` (6x6), ``s_matrix_inv_gpa`` (6x6),
            directional moduli, effective Poisson ratios, voxel/analytical relative density
            and positive-definiteness status.
        """
        rve = self.build_reentrant_rve(
            theta_deg, thickness_t, length_l, height_h, mesh_subdivisions, jitter_seed
        )
        c_mat, n_dofs = homogenize_voxel_rve(rve, self.ALSI10MG_E_GPA, void_ratio=void_ratio)
        eigvals = linalg.eigvalsh(c_mat)
        consts = engineering_constants(c_mat)
        is_spd = bool(np.all(eigvals > 0.0))

        logger.info(
            "scikit-fem RVE homogenization: rho=%.4f, E_x=%.3f GPa, E_z=%.3f GPa, nu_zx=%.3f, SPD=%s",
            rve.relative_density,
            consts["e_x_gpa"],
            consts["e_z_gpa"],
            consts["nu_zx_eff"],
            is_spd,
        )
        return {
            "c_matrix_gpa": c_mat.tolist(),
            "s_matrix_inv_gpa": np.linalg.inv(c_mat).tolist(),
            **consts,
            "nu_2d_unconstrained": float(
                calculate_analytical_poisson_ratio(theta_deg, height_h, length_l)
            ),
            "relative_density_voxel": rve.relative_density,
            "relative_density_analytical": float(
                calculate_relative_density(theta_deg, thickness_t, length_l, height_h)
            ),
            "min_eigenvalue_gpa": float(np.min(eigvals)),
            "is_symmetric_positive_definite": is_spd,
            "fem_dofs": n_dofs,
            "mesh_elements": [int(n) for n in rve.n_el],
            "void_ratio": void_ratio,
            "jitter_seed": jitter_seed,
        }

    def compare_reentrant_vs_tpms_gyroid(
        self,
        rho_rel: float = 0.3036,
        theta_deg: float = 65.75,
        length_l: float = 10.42,
        height_h: float = 14.85,
        mesh_subdivisions: int = 48,
        gyroid_subdivisions: int = 24,
        output_json: str | Path | None = None,
    ) -> dict[str, Any]:
        """Homogenizes the re-entrant lattice and a sheet TPMS gyroid at matched relative density.

        The re-entrant wall thickness ``t`` and the gyroid level-set ``c`` are both solved
        (``scipy.optimize.brentq``) so that the voxel solid fraction equals ``rho_rel``; the
        gyroid is a cubic cell of edge equal to the re-entrant cell width ``2 l cos(theta)``.

        Args:
            rho_rel: Target relative density for both lattices.
            theta_deg: Re-entrant angle (deg).
            length_l: Re-entrant inclined wall length (mm).
            height_h: Re-entrant vertical wall height (mm).
            mesh_subdivisions: Elements along x of the (y-extruded) re-entrant RVE.
            gyroid_subdivisions: Elements per axis of the cubic gyroid RVE.
            output_json: Optional path where the comparison is written as JSON.

        Returns:
            Dictionary with ``reentrant`` and ``gyroid`` engineering constants and parameters.
        """
        from scipy.optimize import brentq

        if not 0.0 < rho_rel < 1.0:
            raise ValueError(f"rho_rel must lie in (0, 1), got {rho_rel}.")

        def reentrant_rve(t: float) -> VoxelRVE:
            return self.build_reentrant_rve(theta_deg, t, length_l, height_h, mesh_subdivisions)

        cell = 2.0 * length_l * math.cos(math.radians(theta_deg))
        n = gyroid_subdivisions

        def gyroid_rve(level: float) -> VoxelRVE:
            return build_voxel_rve(
                lambda x, y, z: gyroid_sheet_indicator(x, y, z, cell, level),
                (cell, cell, cell),
                (n, n, n),
            )

        t_match = brentq(
            lambda t: reentrant_rve(t).relative_density - rho_rel, 1e-3, cell, xtol=1e-4
        )
        c_match = brentq(lambda c: gyroid_rve(c).relative_density - rho_rel, 1e-4, 1.5, xtol=1e-5)

        out: dict[str, Any] = {
            "target_relative_density": rho_rel,
            "mesh_subdivisions": {"reentrant": mesh_subdivisions, "gyroid": gyroid_subdivisions},
        }
        for name, rve, param in (
            (
                "reentrant",
                reentrant_rve(t_match),
                {
                    "thickness_t_mm": t_match,
                    "theta_deg": theta_deg,
                    "length_l_mm": length_l,
                    "height_h_mm": height_h,
                },
            ),
            ("gyroid", gyroid_rve(c_match), {"level_set_c": c_match, "cell_size_mm": cell}),
        ):
            c_mat, n_dofs = homogenize_voxel_rve(rve, self.ALSI10MG_E_GPA)
            consts = engineering_constants(c_mat)
            out[name] = {
                **param,
                "relative_density_voxel": rve.relative_density,
                **consts,
                "specific_e_z_gpa": consts["e_z_gpa"] / rve.relative_density,
                "c_matrix_gpa": c_mat.tolist(),
                "min_eigenvalue_gpa": float(linalg.eigvalsh(c_mat).min()),
                "fem_dofs": n_dofs,
            }
        if output_json is not None:
            path = Path(output_json)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(out, indent=2), encoding="utf-8")
            logger.info("Saved re-entrant vs. gyroid homogenization to %s", path)
        return out
