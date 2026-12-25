"""F10: the STEP of x* is parametric, matches the FE model mass and respects the 45 deg L-PBF overhang limit."""

import json
import math
from pathlib import Path

import pytest
from build123d import import_step

from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.cad.x_star_chassis import (
    MIN_STRUT_ANGLE_DEG,
    STEP_PATH,
    build_x_star_chassis,
    min_strut_angle_deg,
    wall_segments,
)

T = json.loads(Path("truth.json").read_text())
XS, MAT = T["x_star"], T["material"]


def test_wall_angles_follow_theta_and_vertical_walls() -> None:
    segs = wall_segments(XS["theta_deg"], XS["length_l"], XS["height_h"], 83.0, 110.5)
    assert min_strut_angle_deg(segs) == pytest.approx(XS["theta_deg"], abs=1e-9)
    assert min_strut_angle_deg(segs) >= MIN_STRUT_ANGLE_DEG
    assert max(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs) == pytest.approx(
        XS["height_h"]
    )


def test_small_chassis_is_a_single_valid_solid_with_the_fe_envelope() -> None:
    cfg = ChassisModelConfig(
        width_mm=40.0,
        height_mm=40.0,
        theta_deg=XS["theta_deg"],
        thickness_t_mm=XS["thickness_t"],
        length_l_mm=XS["length_l"],
        height_h_mm=XS["height_h"],
    )
    solid, _ = build_x_star_chassis(cfg)
    r, w, h, fh, tp = (
        cfg.rail_side_mm,
        cfg.width_mm,
        cfg.height_mm,
        cfg.frame_height_mm,
        cfg.panel_thickness_mm,
    )
    assert solid.is_valid() and len(solid.solids()) == 1
    assert solid.bounding_box().size.Z == pytest.approx(h)
    solid_part = 4 * r * r * h + 8 * r * (w - 2 * r) * fh  # rails + frames are fully solid
    panels = 4 * tp * (w - 2 * r) * (h - 2 * fh)
    assert (
        solid_part < solid.volume < solid_part + panels
    )  # panel walls fill only part of the window


@pytest.mark.skipif(not STEP_PATH.exists(), reason="run python -m src.cad.x_star_chassis first")
def test_exported_step_mass_matches_fe_structural_mass() -> None:
    solid = import_step(str(STEP_PATH))
    mass = solid.volume * MAT["density_kg_m3"] * 1e-9
    assert abs(mass / XS["m_structural_kg"] - 1.0) < 0.02
    assert len(solid.solids()) == 1
    bb = solid.bounding_box()
    assert (bb.size.X, bb.size.Y, bb.size.Z) == pytest.approx((100.0, 100.0, 113.5), abs=1e-3)
