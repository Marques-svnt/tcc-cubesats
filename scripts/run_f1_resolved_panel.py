"""F7-T02 (M2): homogenized vs. explicitly resolved side panel of x* (scikit-fem).

Panel: 83.0 x 1.6 x 107.5 mm (chassis width - 2 rails, panel wall, height - 2 frames), x = width, y = normal,
z = launch axis, walls of x* extruded through y with the pattern origin at the panel corner.
(a) Resolved: square voxels of size v = 2 l cos(theta) / N across the panel (n_layers through the 1.6 mm wall),
    phi from the same jittered sub-sampling as the RVE, E_e = E_s [eps + (1 - eps) phi_e]; void voxels (phi = 0)
    are removed and only the largest face-connected component is kept. Linear hexahedra.
(b) Homogeneous plate with C^H(x*) from the RVE on the same voxel size (N, jitter 0, eps 1e-5), rho_s rho_voxel,
    triquadratic hexahedra (two meshes for convergence).
Same boundary conditions for both:
- f1: all four edges clamped (rails and frames); first three modes.
- in-plane shear: bottom edge clamped, top edge u = (delta, 0, 0); compression: top edge u = (0, 0, -delta); sides free.
  Stiffness = top reaction / delta.
- Wall stress at the same delta: (a) von Mises of C_s eps in solid voxels (phi >= 0.5); (b) C_s A_v E with the RVE
  strain localization A_v and the plate element strain E (as in C11); max over the panel and over the interior
  (one cell away from every edge), plus the 99th percentile.

Output: data/processed/f1_resolved_panel.json
Usage: python -m scripts.run_f1_resolved_panel [N ...]   (default N = 32 48)
"""

import json
import logging
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh, splu

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "f1_resolved_panel.json"
N_LAYERS = 2
DELTA_MM = 0.01
PLATE_MESHES = ((20, 26), (40, 52))  # (nx, nz) triquadratic elements of the homogeneous plate, 2 through y


def panel_dims() -> tuple[float, float, float]:
    """Side panel (x width, y wall, z height) in mm from the chassis model defaults."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    c = ChassisModelConfig()
    return c.width_mm - 2 * c.rail_side_mm, c.panel_thickness_mm, c.height_mm - 2 * c.frame_height_mm


def _vm(sig: np.ndarray) -> np.ndarray:
    """von Mises of Voigt stresses (6, ...)."""
    from src.analysis.scikit_fem_chassis_solver import _VM_Q

    return np.sqrt(np.einsum("a...,ab,b...->...", sig, _VM_Q, sig))


def _largest_component(mesh, keep: np.ndarray) -> np.ndarray:
    """Element mask of the largest face-connected component among the kept elements."""
    from scipy.sparse.csgraph import connected_components

    f2t = mesh.f2t
    inner = (f2t[1] >= 0) & keep[f2t[0]] & keep[np.maximum(f2t[1], 0)]
    a, b = f2t[0, inner], f2t[1, inner]
    n = mesh.t.shape[1]
    graph = sparse.coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    _, lab = connected_components(graph, directed=False)
    lab = np.where(keep, lab, -1)
    big = np.bincount(lab[keep]).argmax()
    return lab == big


def _solve_cases(basis, k_mat, m_mat, dims) -> tuple[dict, dict]:
    """f1 (edges clamped) and the shear / compression displacement fields (bottom clamped, top prescribed)."""
    x, y, z = basis.doflocs
    w, _, h = dims
    tol = 1e-9
    edge = (x < tol) | (x > w - tol) | (z < tol) | (z > h - tol)
    free = np.flatnonzero(~edge)
    lam = eigsh(k_mat[free][:, free].tocsc(), k=3, M=m_mat[free][:, free].tocsc(), sigma=0.0, which="LM", return_eigenvectors=False)
    freqs = np.sort(np.sqrt(lam)) / (2 * math.pi)
    bottom, top = np.flatnonzero(z < tol), np.flatnonzero(z > h - tol)
    comp = np.empty(basis.N, dtype=int)
    for c, idx in enumerate(basis.split_indices()):
        comp[idx] = c
    fixed = np.union1d(bottom, top)
    free = np.setdiff1d(np.arange(basis.N), fixed)
    lu = splu(k_mat[free][:, free].tocsc())
    fields, stiff = {}, {}
    for case, c in (("shear_x", 0), ("compression_z", 2)):
        u = np.zeros(basis.N)
        u[top[comp[top] == c]] = DELTA_MM if c == 0 else -DELTA_MM
        u[free] = lu.solve(-(k_mat[free][:, fixed] @ u[fixed]))
        reaction = (k_mat @ u)[top]
        stiff[case] = float(abs(reaction[comp[top] == c].sum()) / DELTA_MM)
        fields[case] = u
    return {"frequencies_hz": freqs.tolist(), "f1_hz": float(freqs[0]), "stiffness_n_per_mm": stiff}, fields


def resolved(n_cell: int, geom: dict) -> dict:
    """(a): explicit voxel panel."""
    from skfem import MeshHex

    from src.analysis.bloch_floquet import (
        VoxelRVE,
        _assemble_rve,
        build_voxel_rve,
        reentrant_wall_indicator,
    )
    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c
    from src.analysis.scikit_fem_chassis_solver import _element_strain

    t0 = time.time()
    dims = panel_dims()
    th = math.radians(geom["theta_deg"])
    ax = 2 * geom["length_l_mm"] * math.cos(th)
    az = 2 * (geom["height_h_mm"] - geom["length_l_mm"] * math.sin(th))
    v = ax / n_cell
    n_el = (round(dims[0] / v), N_LAYERS, round(dims[2] / v))
    # the indicator tiles only +-3 lattice vectors: wrap into the rectangular ax x az cell first
    ind = lambda x, y, z: reentrant_wall_indicator(x % ax, z % az, geom["theta_deg"], geom["thickness_t_mm"], geom["length_l_mm"], geom["height_h_mm"])  # noqa: E731
    full = build_voxel_rve(ind, dims, n_el)
    keep = _largest_component(full.mesh, full.phi > 0.0)
    mesh = MeshHex(full.mesh.p, full.mesh.t[:, keep]).remove_unused_nodes()
    rve = VoxelRVE(mesh=mesh, dims_mm=dims, n_el=n_el, phi=full.phi[keep])
    cfg = ChassisModelConfig()
    basis, k_mat, m_mat = _assemble_rve(rve, cfg.solid_young_modulus_mpa, cfg.solid_density_kg_m3 * 1e-12)
    out, fields = _solve_cases(basis, k_mat, m_mat, dims)
    c_s = isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio)
    cx, _, cz = mesh.p[:, mesh.t].mean(axis=1)
    solid = rve.phi >= 0.5
    interior = solid & _interior(cx, cz, dims, geom)
    stress = {}
    for case, u in fields.items():
        vm = _vm(c_s @ _element_strain(basis, u))
        stress[case] = {"max_mpa": float(vm[solid].max()), "interior_max_mpa": float(vm[interior].max()),
                        "interior_p99_mpa": float(np.percentile(vm[interior], 99))}
    out.update(n_cell=n_cell, voxel_mm=v, n_el=list(n_el), elements_kept=int(keep.sum()), dofs=int(basis.N),
               relative_density_kept=float(rve.phi.sum() / np.prod(n_el)), relative_density_all=full.relative_density,
               mass_kg=float(m_mat.sum() / 3 * 1e3), wall_stress=stress, wall_time_s=time.time() - t0)
    logger.info("resolved N=%d: %d DOFs, f1=%.1f Hz, K=%s (%.0f s)", n_cell, basis.N, out["f1_hz"], out["stiffness_n_per_mm"], out["wall_time_s"])
    return out


def _interior(cx: np.ndarray, cz: np.ndarray, dims: tuple, geom: dict) -> np.ndarray:
    """Points at least one cell (2 l cos(theta) in x, 2 (h - l sin(theta)) in z) away from every edge."""
    th = math.radians(geom["theta_deg"])
    ax, az = 2 * geom["length_l_mm"] * math.cos(th), 2 * (geom["height_h_mm"] - geom["length_l_mm"] * math.sin(th))
    return (cx > ax) & (cx < dims[0] - ax) & (cz > az) & (cz < dims[2] - az)


def homogenized(n_cell: int, geom: dict) -> dict:
    """(b): homogeneous plate with C^H on the same voxel size, two meshes."""
    from skfem import Basis, ElementHex2, ElementVector, MeshHex, asm

    from src.analysis.bloch_floquet import BlochFloquetAnalyzer, strain_localization
    from src.analysis.chassis_fea_interface import ChassisModelConfig, isotropic_c
    from src.analysis.scikit_fem_chassis_solver import _element_strain, _mass_form, _stiffness_form
    from src.analysis.strut_localization import local_vm_forms

    an = BlochFloquetAnalyzer()
    args = (geom["theta_deg"], geom["thickness_t_mm"], geom["length_l_mm"], geom["height_h_mm"])
    hom = an.compute_orthotropic_homogenized_tensor(*args, mesh_subdivisions=n_cell)
    rve = an.build_reentrant_rve(*args, n_cell)
    a_loc = strain_localization(rve, an.ALSI10MG_E_GPA)[rve.phi >= 0.5]
    cfg = ChassisModelConfig()
    c_h = np.asarray(hom["c_matrix_gpa"]) * 1e3
    forms = local_vm_forms(a_loc, isotropic_c(cfg.solid_young_modulus_mpa, cfg.solid_poisson_ratio)).reshape(len(a_loc), 36)
    dims = panel_dims()
    out = {"n_cell": n_cell, "relative_density_voxel": hom["relative_density_voxel"], "meshes": {}}
    for nx, nz in PLATE_MESHES:
        mesh = MeshHex.init_tensor(np.linspace(0, dims[0], nx + 1), np.linspace(0, dims[1], 3), np.linspace(0, dims[2], nz + 1))
        basis = Basis(mesh, ElementVector(ElementHex2()), intorder=4)  # 3-point Gauss: exact for Q2 stiffness and mass
        k_mat = asm(_stiffness_form(c_h), basis)
        m_mat = asm(_mass_form(cfg.solid_density_kg_m3 * 1e-12 * hom["relative_density_voxel"]), basis)
        res, fields = _solve_cases(basis, k_mat, m_mat, dims)
        cx, _, cz = mesh.p[:, mesh.t].mean(axis=1)
        interior = _interior(cx, cz, dims, geom)
        stress = {}
        for case, u in fields.items():
            e = _element_strain(basis, u)  # (6, nel) plate macro strain
            msq = np.einsum("ae,be->eab", e, e).reshape(-1, 36) @ forms.T  # (nel, nv): local vm^2 = tr(M_v E E^T)
            vm = np.sqrt(np.maximum(msq, 0.0))
            stress[case] = {"max_mpa": float(vm.max()), "interior_max_mpa": float(vm[interior].max()),
                            "interior_p99_mpa": float(np.percentile(vm[interior], 99)),
                            "macro_vm_max_mpa": float(_vm(c_h @ e).max())}
        res.update(dofs=int(basis.N), mass_kg=float(m_mat.sum() / 3 * 1e3), wall_stress=stress)
        out["meshes"][f"{nx}x{nz}"] = res
        logger.info("homogenized N=%d mesh %dx%d: f1=%.1f Hz, K=%s", n_cell, nx, nz, res["f1_hz"], res["stiffness_n_per_mm"])
    return out


def main(n_cells: list[int]) -> None:
    """Runs (a) and (b) for every N and writes the relative differences (b / a - 1) on the finest plate mesh."""
    from scripts.run_f1_chassis_studies import x_star

    geom = x_star()
    data: dict = json.loads(OUT.read_text()) if OUT.exists() else {}
    data.update(panel_mm=panel_dims(), n_layers_resolved=N_LAYERS, delta_mm=DELTA_MM, x_star=geom)
    runs = data.setdefault("runs", {})
    for n in n_cells:
        if str(n) in runs:
            continue
        a, b = resolved(n, geom), homogenized(n, geom)
        fine = b["meshes"][f"{PLATE_MESHES[-1][0]}x{PLATE_MESHES[-1][1]}"]
        rel = {"f1": fine["f1_hz"] / a["f1_hz"] - 1,
               **{f"stiffness_{c}": fine["stiffness_n_per_mm"][c] / a["stiffness_n_per_mm"][c] - 1 for c in a["stiffness_n_per_mm"]},
               **{f"wall_stress_{c}_{q}": fine["wall_stress"][c][q] / a["wall_stress"][c][q] - 1
                  for c in a["wall_stress"] for q in ("max_mpa", "interior_max_mpa", "interior_p99_mpa")},
               "mass": fine["mass_kg"] / a["mass_kg"] - 1}
        runs[str(n)] = {"resolved": a, "homogenized": b, "relative_difference_homogenized_vs_resolved": rel}
        OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
        logger.info("N=%d: %s", n, {k: round(v, 4) for k, v in rel.items()})


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    main([int(a) for a in sys.argv[1:]] or [32, 48])
