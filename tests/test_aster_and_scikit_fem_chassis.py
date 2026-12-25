"""Tests for the 3D chassis FE model: scikit-fem solver and Code_Aster cross-check."""

import shutil

import numpy as np
import pytest

from src.analysis.chassis_fea_interface import ChassisModelConfig, build_chassis_mesh
from src.analysis.scikit_fem_chassis_solver import solve_chassis

COARSE = {"n_div_xy": 3, "n_div_z": 6}


def _isotropic_panel(e_mpa: float) -> list[list[float]]:
    nu = 0.33
    lam, mu = e_mpa * nu / ((1 + nu) * (1 - 2 * nu)), e_mpa / (2 * (1 + nu))
    c = np.diag([lam + 2 * mu] * 3 + [mu] * 3)
    c[:3, :3] += lam * (1 - np.eye(3))
    return c.tolist()


def test_chassis_mesh_regions_have_exact_volumes() -> None:
    """Invariant: the grid is aligned with the geometry, so region volumes are exact."""
    cfg = ChassisModelConfig(**COARSE)
    mesh = build_chassis_mesh(cfg)
    vol = mesh.element_volumes
    rail_vol = 4 * cfg.rail_side_mm**2 * cfg.height_mm
    assert np.isclose(vol[mesh.regions["rail"]].sum(), rail_vol, rtol=1e-9)
    span = cfg.width_mm - 2 * cfg.rail_side_mm
    panel_vol = 4 * cfg.panel_thickness_mm * span * (cfg.height_mm - 2 * cfg.frame_height_mm)
    assert np.isclose(
        vol[mesh.regions["panel_x"]].sum() + vol[mesh.regions["panel_y"]].sum(),
        panel_vol,
        rtol=1e-9,
    )


def test_modal_mass_matches_model_mass_and_f1_above_gevs_floor() -> None:
    """Invariant: r^T M r for a rigid z translation equals the structural + payload mass."""
    cfg = ChassisModelConfig(**COARSE)
    res = solve_chassis(cfg, n_modes=6, random_vibration=False)
    assert np.isclose(
        res.rigid_body_mass_kg, res.structural_mass_kg + cfg.payload_mass_kg, rtol=1e-9
    )
    f = np.asarray(res.frequencies_hz)
    assert np.all(np.diff(f) >= 0.0) and f[0] > 90.0


def test_random_vibration_of_near_rigid_chassis_transmits_base_input() -> None:
    """Invariant: when all modes are far above 2000 Hz the payload follows the base (T -> 1)."""
    cfg = ChassisModelConfig(
        **COARSE,
        solid_young_modulus_mpa=6.8e8,
        panel_c_matrix_mpa=_isotropic_panel(6.8e8),
        panel_relative_density=1.0,
    )
    res = solve_chassis(cfg, n_modes=6)
    assert res.frequencies_hz[0] > 10_000.0
    assert abs(res.transmissibility - 1.0) < 0.02
    assert res.peak_3sigma_von_mises_mpa > 0.0


def test_random_vibration_outputs_are_positive() -> None:
    """Acceptance: T > 0, G_rms > 0 and sigma_3sigma > 0 for the flight-like chassis."""
    res = solve_chassis(ChassisModelConfig(**COARSE), n_modes=12)
    assert res.payload_grms > 0.0 and res.transmissibility > 0.0
    assert res.peak_3sigma_von_mises_mpa > 0.0


@pytest.mark.skipif(
    shutil.which("docker") is None, reason="Code_Aster runs in Docker via run_aster"
)
def test_code_aster_modal_matches_scikit_fem_on_same_mesh(tmp_path) -> None:
    """Verification: Code_Aster TETRA10 and scikit-fem P2 on the same mesh give the same modes."""
    from src.analysis.code_aster_runner import run_chassis_modal_aster

    cfg = ChassisModelConfig(**COARSE)
    f_skfem = np.asarray(solve_chassis(cfg, n_modes=4, random_vibration=False).frequencies_hz)
    f_aster = np.asarray(run_chassis_modal_aster(cfg, n_modes=4, workdir=tmp_path))
    assert np.allclose(f_aster, f_skfem, rtol=2e-3)


def test_doe_sample_row_is_schema_valid() -> None:
    """A real-FEA DoE row passes the Pandera contract and carries positive physical outputs."""
    import pandas as pd

    from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design
    from src.core.schemas import CubeSatFeaDatasetSchema

    row = evaluate_chassis_design(
        62.0, 0.8, 7.0, 16.0, n_div_xy=3, n_div_z=6, homogenization_mesh=16
    )
    df = CubeSatFeaDatasetSchema.validate(pd.DataFrame([row]))
    assert df["first_natural_freq_hz"].iloc[0] > 0.0 and df["payload_grms"].iloc[0] > 0.0
    assert np.isclose(
        df["transmissibility_ratio"].iloc[0], df["payload_grms"].iloc[0] / 14.1, rtol=1e-6
    )


def test_doe_sample_rejects_undefined_cell() -> None:
    """Cells with h <= l sin(theta) have no re-entrant RVE and must be rejected, not clamped."""
    from src.analysis.scikit_fem_chassis_solver import evaluate_chassis_design

    with pytest.raises(ValueError):
        evaluate_chassis_design(80.0, 0.8, 10.0, 8.0, n_div_xy=3, n_div_z=6, homogenization_mesh=16)


def test_residual_static_correction_makes_response_insensitive_to_truncation() -> None:
    """Invariant: the modal basis is enlarged to 4 kHz and closed by the static residual, so the
    requested number of modes (6 vs 40) does not change the payload response."""
    # compliant non-crossing panel: the first modes are all panel modes, the axial modes lie far above
    cfg = ChassisModelConfig(
        **COARSE, thickness_t_mm=0.8, length_l_mm=7.0, height_h_mm=16.0, homogenization_mesh=16
    )
    few, many = solve_chassis(cfg, n_modes=6), solve_chassis(cfg, n_modes=40)
    assert abs(few.transmissibility - many.transmissibility) / many.transmissibility < 0.01
    assert (
        abs(few.peak_3sigma_von_mises_mpa - many.peak_3sigma_von_mises_mpa)
        / many.peak_3sigma_von_mises_mpa
        < 0.05
    )


def test_payload_psd_integrates_to_payload_grms() -> None:
    """Invariant: the exported payload acceleration PSD integrates to the reported G_rms."""
    res = solve_chassis(ChassisModelConfig(**COARSE), n_modes=6)
    grms = np.sqrt(np.trapezoid(res.payload_psd_g2_hz, res.stress_psd_freq_hz))
    assert np.isclose(grms, res.payload_grms, rtol=1e-9)
