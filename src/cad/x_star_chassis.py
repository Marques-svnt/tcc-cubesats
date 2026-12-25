"""Parametric B-Rep (build123d) of the FE chassis model with the re-entrant panel pattern of a design x*.

The solid mirrors ``src.analysis.chassis_fea_interface.build_chassis_mesh``: four solid rails
(rail_side^2 x height), eight frame blocks (rail_side x (width - 2 rail_side) x frame_height, bottom and top
of each side) and four panels of ``panel_thickness_mm`` whose in-plane material is the periodic re-entrant
wall pattern of ``src.analysis.bloch_floquet.reentrant_wall_indicator`` (walls of thickness t, rounded ends,
tiled by a1, a2). Pattern phase: s = 0 at the panel window start (x or y = rail_side) and z = 0 at the
chassis base, as in ``scripts/generate_tcc_schematics_pt.py``. Build direction is +z (L-PBF, vertical).

Run ``python -m src.cad.x_star_chassis`` to write ``data/cad_models/x_star_chassis.step`` and the
mass/angle check ``data/cad_models/x_star_chassis_check.json`` from ``truth.json``.
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

from build123d import (
    Align,
    Box,
    Part,
    Pos,
    Rot,
    SlotCenterToCenter,
    extrude,
)

from src.analysis.chassis_fea_interface import ChassisModelConfig
from src.cad.build123d_engine import Build123dEngine

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent.parent
STEP_PATH = ROOT / "data" / "cad_models" / "x_star_chassis.step"
CHECK_PATH = ROOT / "data" / "cad_models" / "x_star_chassis_check.json"
MIN_STRUT_ANGLE_DEG = 45.0  # L-PBF overhang limit of the walls w.r.t. the build plate


def wall_segments(
    theta_deg: float, length_l: float, height_h: float, s_max: float, z_max: float
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Centerlines (s, z) of the tiled re-entrant motif that touch [0, s_max] x [0, z_max].

    Same motif and lattice vectors as ``reentrant_wall_indicator``: one vertical wall of height h and two walls
    of length l at theta from the horizontal, a1 = (lc, h - ls), a2 = (lc, ls - h).
    """
    th = math.radians(theta_deg)
    lc, ls = length_l * math.cos(th), length_l * math.sin(th)
    motif = [
        ((0.0, 0.0), (0.0, height_h)),
        ((0.0, height_h), (lc, height_h - ls)),
        ((0.0, 0.0), (lc, ls)),
    ]
    a1, a2 = (lc, height_h - ls), (lc, ls - height_h)
    n_max = int(max(s_max / lc, z_max / abs(height_h - ls))) + 3
    segs = []
    for n1 in range(-n_max, n_max + 1):
        for n2 in range(-n_max, n_max + 1):
            sh = (n1 * a1[0] + n2 * a2[0], n1 * a1[1] + n2 * a2[1])
            for p0, p1 in motif:
                a, b = (p0[0] + sh[0], p0[1] + sh[1]), (p1[0] + sh[0], p1[1] + sh[1])
                if (
                    max(a[0], b[0]) >= 0
                    and min(a[0], b[0]) <= s_max
                    and max(a[1], b[1]) >= 0
                    and min(a[1], b[1]) <= z_max
                ):
                    segs.append((a, b))
    return segs


def min_strut_angle_deg(segments: list[tuple[tuple[float, float], tuple[float, float]]]) -> float:
    """Smallest angle (deg) between a wall centerline and the horizontal build plate."""
    return min(math.degrees(math.atan2(abs(b[1] - a[1]), abs(b[0] - a[0]))) for a, b in segments)


def _panel(cfg: ChassisModelConfig, theta: float, t: float, length: float, h: float) -> Part:
    """One panel in its local frame: pattern in (X = s, Y = z), thickness along Z, window origin at (0, 0, 0)."""
    s_max, z_max = cfg.width_mm - 2 * cfg.rail_side_mm, cfg.height_mm - 2 * cfg.frame_height_mm
    z0 = cfg.frame_height_mm
    walls = []
    for a, b in wall_segments(theta, length, h, s_max, z_max + z0):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        # pattern z is absolute (chassis base = 0): shift down by the frame height to the window frame
        slot = (
            Pos((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - z0) * Rot(Z=ang) * SlotCenterToCenter(d, t)
        )
        walls.append(extrude(slot, amount=cfg.panel_thickness_mm))
    wall = walls[0].fuse(
        *walls[1:]
    )  # one general fuse (~1 min); sequential sketch adds are far slower
    window = Box(s_max, z_max, cfg.panel_thickness_mm, align=(Align.MIN, Align.MIN, Align.MIN))
    return Part(wall & window)


def build_x_star_chassis(
    cfg: ChassisModelConfig,
) -> tuple[Part, list[tuple[tuple[float, float], tuple[float, float]]]]:
    """Builds the chassis solid for the cell (theta, t, l, h) stored in ``cfg``.

    Args:
        cfg: FE model configuration (envelope, rails, frames, panel thickness and the cell of the design).

    Returns:
        The fused solid and the wall centerlines used (for the overhang check).
    """
    w, hh, r, tp, fh = (
        cfg.width_mm,
        cfg.height_mm,
        cfg.rail_side_mm,
        cfg.panel_thickness_mm,
        cfg.frame_height_mm,
    )
    mn = (Align.MIN, Align.MIN, Align.MIN)
    solid = Part()
    for x in (0.0, w - r):
        for y in (0.0, w - r):
            solid += Pos(x, y, 0) * Box(r, r, hh, align=mn)
    for z in (0.0, hh - fh):
        for x in (0.0, w - r):
            solid += Pos(x, r, z) * Box(r, w - 2 * r, fh, align=mn)
        for y in (0.0, w - r):
            solid += Pos(r, y, z) * Box(w - 2 * r, r, fh, align=mn)
    panel = _panel(cfg, cfg.theta_deg, cfg.thickness_t_mm, cfg.length_l_mm, cfg.height_h_mm)
    # local (s, z, thickness) -> global: panels normal to y at y = 0 / w - tp, normal to x at x = 0 / w - tp
    for y in (0.0, w - tp):
        solid += Pos(r, y + tp, fh) * Rot(X=90) * panel
    for x in (0.0, w - tp):
        solid += Pos(x, r, fh) * Rot(Z=90) * Rot(X=90) * panel
    segs = wall_segments(cfg.theta_deg, cfg.length_l_mm, cfg.height_h_mm, w - 2 * r, hh - fh)
    return solid, segs


def verify(solid: Part, segs: list, cfg: ChassisModelConfig, m_fea_kg: float) -> dict[str, Any]:
    """Mass of the CAD (volume x density) against the FE structural mass, and the minimum wall angle."""
    mass = solid.volume * cfg.solid_density_kg_m3 * 1e-9
    bb = solid.bounding_box()
    return {
        "volume_mm3": solid.volume,
        "mass_cad_kg": mass,
        "mass_fea_kg": m_fea_kg,
        "mass_diff_pct": 100.0 * (mass - m_fea_kg) / m_fea_kg,
        "min_strut_angle_deg": min_strut_angle_deg(segs),
        "bbox_mm": [bb.size.X, bb.size.Y, bb.size.Z],
        "n_solids": len(solid.solids()),
        "is_valid": bool(solid.is_valid()),
    }


def main() -> dict[str, Any]:
    """Generates the STEP of x* from truth.json and writes the verification record."""
    truth = json.loads((ROOT / "truth.json").read_text(encoding="utf-8"))
    xs, mat = truth["x_star"], truth["material"]
    cfg = ChassisModelConfig(
        theta_deg=xs["theta_deg"],
        thickness_t_mm=xs["thickness_t"],
        length_l_mm=xs["length_l"],
        height_h_mm=xs["height_h"],
        solid_density_kg_m3=mat["density_kg_m3"],
    )
    solid, segs = build_x_star_chassis(cfg)
    rep = verify(solid, segs, cfg, xs["m_structural_kg"])
    Build123dEngine().export_step(solid, STEP_PATH)
    CHECK_PATH.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    logger.info("x* CAD: %s", rep)
    return rep


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(main(), indent=2))  # noqa: T201
