"""Geometry module for 3D re-entrant auxetic cellular metamaterials.

This module provides analytical calculations of geometric properties,
relative density, effective Poisson's ratio, and Design for Additive
Manufacturing (DfAM) constraints for CubeSat hybrid panels.
"""

import logging
import math

logger = logging.getLogger(__name__)


def calculate_relative_density(
    theta_deg: float,
    thickness_t: float,
    length_l: float,
    height_h: float,
) -> float:
    """Calculates the analytical relative density (rho* / rho_s) of a re-entrant honeycomb.

    Based on the Gibson-Ashby analytical model extended by Cui et al. (2025)
    for 2D/3D re-entrant auxetic cellular cores.

    Args:
        theta_deg: Re-entrant angle in degrees (45 <= theta <= 89).
        thickness_t: Strut wall thickness in mm (t > 0).
        length_l: Length of the inclined re-entrant strut in mm (l > 0).
        height_h: Height of the vertical strut in mm (h > 0).

    Returns:
        Analytical relative density (rho* / rho_s) dimensionless scalar.

    Raises:
        ValueError: If geometric parameters are non-positive or theta is invalid.
    """
    if thickness_t <= 0 or length_l <= 0 or height_h <= 0:
        logger.error(
            "Non-positive geometric dimensions: t=%.3f, l=%.3f, h=%.3f",
            thickness_t,
            length_l,
            height_h,
        )
        raise ValueError("Geometric dimensions t, l, and h must be strictly positive.")

    if not (45.0 <= theta_deg <= 89.0):
        logger.error("Invalid re-entrant angle theta=%.2f deg", theta_deg)
        raise ValueError("Re-entrant angle theta must be between 45 and 89 degrees.")

    theta_rad = math.radians(theta_deg)
    cos_theta = math.cos(theta_rad)
    sin_theta = math.sin(theta_rad)
    ratio_h_l = height_h / length_l

    # Relative density analytical formulation for re-entrant auxetic cells
    # (Gibson & Ashby 1997 / Masters & Evans 1996)
    # Effective vertical unit cell height is 2*(h - l*sin(theta))
    reentrant_factor = ratio_h_l - sin_theta
    if ratio_h_l <= 2.0 * sin_theta:
        logger.warning(
            "Re-entrant cell crossing detected: h/l=%.3f <= 2*sin(theta)=%.3f. "
            "Analytical relative density double-counts overlapping inclined struts; "
            "use voxel RVE relative density for accurate mass/homogenization.",
            ratio_h_l,
            2.0 * sin_theta,
        )
    if reentrant_factor <= 1e-4:
        logger.warning(
            "Re-entrant cell geometry self-intersection: h/l=%.3f <= sin(theta)=%.3f. "
            "Applying boundary regularization for DfAM screening.",
            ratio_h_l,
            sin_theta,
        )
    effective_factor = max(reentrant_factor, 0.05)

    numerator = (thickness_t / length_l) * (ratio_h_l + 2.0)
    denominator = 2.0 * cos_theta * effective_factor

    rel_density = numerator / denominator
    logger.debug(
        "Calculated relative density=%.4f for theta=%.2f deg, t=%.3f mm",
        rel_density,
        theta_deg,
        thickness_t,
    )
    return rel_density


def calculate_analytical_poisson_ratio(
    theta_deg: float,
    height_h: float,
    length_l: float,
) -> float:
    """Calculates the in-plane negative Poisson's ratio (nu_yx*) for a re-entrant cell.

    Under small elastic deformations where bending of the inclined struts dominates.

    Args:
        theta_deg: Re-entrant angle in degrees.
        height_h: Height of the vertical strut in mm.
        length_l: Length of the inclined strut in mm.

    Returns:
        Effective Poisson's ratio (negative scalar indicating auxeticity).
    """
    theta_rad = math.radians(theta_deg)
    cos_theta = math.cos(theta_rad)
    sin_theta = math.sin(theta_rad)
    ratio_h_l = height_h / length_l

    # Gibson-Ashby hexagon nu21 with phi = -theta (theta > 0 from the horizontal); valid for h/l > sin(theta)
    numerator = sin_theta * (ratio_h_l - sin_theta)
    denominator = cos_theta**2

    poisson_eff = -(numerator / denominator)
    logger.debug(
        "Calculated effective Poisson ratio=%.4f for theta=%.2f deg",
        poisson_eff,
        theta_deg,
    )
    return poisson_eff


def validate_dfam_constraints(
    theta_deg: float,
    thickness_t: float,
    length_l: float,
    height_h: float,
    min_thickness_mm: float = 0.50,
    min_overhang_angle_deg: float = 45.0,
    min_powder_clearance_mm: float = 1.50,
) -> tuple[bool, dict[str, str]]:
    """Validates Design for Additive Manufacturing (DfAM) constraints for L-PBF printing.

    Checks self-supporting overhangs, minimum wall thickness, powder evacuation
    clearance, and geometric validity.

    Args:
        theta_deg: Re-entrant angle in degrees.
        thickness_t: Strut thickness in mm.
        length_l: Strut length in mm.
        height_h: Strut height in mm.
        min_thickness_mm: Minimum printable feature size for AlSi10Mg L-PBF.
        min_overhang_angle_deg: Minimum self-supporting angle relative to build plate.
        min_powder_clearance_mm: Minimum gap between struts to allow powder evacuation.

    Returns:
        Tuple (is_valid, validation_messages_dict).
    """
    is_valid = True
    messages: dict[str, str] = {}

    if thickness_t < min_thickness_mm:
        is_valid = False
        messages["thickness"] = (
            f"Strut thickness {thickness_t:.2f} mm is below L-PBF limit ({min_thickness_mm:.2f} mm)."
        )

    # The re-entrant strut inclination relative to the horizontal build plate is theta_deg
    overhang_angle = theta_deg
    if overhang_angle < min_overhang_angle_deg:
        is_valid = False
        messages["overhang"] = (
            f"Overhang angle {overhang_angle:.1f} deg is below self-supporting threshold "
            f"({min_overhang_angle_deg:.1f} deg). Internal supports would be required."
        )

    if height_h <= thickness_t or length_l <= thickness_t:
        is_valid = False
        messages["aspect_ratio"] = "Strut length or height is smaller than strut thickness."

    # Depowdering clearance between re-entrant struts: gap = 2 * l * cos(theta) - 2 * t
    theta_rad = math.radians(theta_deg)
    powder_clearance_gap = 2.0 * length_l * math.cos(theta_rad) - 2.0 * thickness_t
    if powder_clearance_gap < min_powder_clearance_mm:
        is_valid = False
        messages["powder_clearance"] = (
            f"Powder clearance gap {powder_clearance_gap:.2f} mm is below depowdering threshold "
            f"({min_powder_clearance_mm:.2f} mm). Residual metal powder entrapment risk."
        )

    return is_valid, messages


def member_overhang_angles(theta_deg: float, build_tilt_deg: float) -> dict[str, dict[str, float]]:
    """Overhang angles (from the build plate) of the panel members for a chassis tilted about its y axis.

    The build direction in chassis axes is ``b = (sin(phi), 0, cos(phi))`` (phi = tilt; z = launch axis),
    as in the 45 deg L-PBF orientation figure. Per member family (V05): the axis angle is
    ``asin(|d . b|)`` for the strut unit vector ``d``; the surface angle is ``acos(|n . b|)`` minimized over
    the faces of the strut (normals ``d x p`` and the panel normal ``p``).

    Args:
        theta_deg: Inclined strut angle from the horizontal panel axis (deg).
        build_tilt_deg: Chassis tilt about y relative to the build direction (deg); 0 = upright.

    Returns:
        ``{"panel_x" | "panel_y": {...angles in deg...}}``.
    """
    import numpy as np

    phi, th = math.radians(build_tilt_deg), math.radians(theta_deg)
    b = np.array([math.sin(phi), 0.0, math.cos(phi)])
    out: dict[str, dict[str, float]] = {}
    for panel, s_axis, p in (
        ("panel_y", 0, np.array([0.0, 1.0, 0.0])),
        ("panel_x", 1, np.array([1.0, 0.0, 0.0])),
    ):

        def unit(sign: float, axis: int = s_axis) -> "np.ndarray":
            d = np.zeros(3)
            d[axis], d[2] = sign * math.cos(th), math.sin(th)
            return d

        members = {
            "inclined_plus": unit(1.0),
            "inclined_minus": unit(-1.0),
            "vertical": np.array([0.0, 0.0, 1.0]),
        }
        axis = {k: math.degrees(math.asin(min(1.0, abs(float(d @ b))))) for k, d in members.items()}
        surf = {
            k: min(
                math.degrees(math.acos(min(1.0, abs(float(n @ b))))) for n in (np.cross(d, p), p)
            )
            for k, d in members.items()
        }
        out[panel] = {
            **{f"{k}_axis_deg": v for k, v in axis.items()},
            **{f"{k}_surface_deg": v for k, v in surf.items()},
            "inclined_axis_min_deg": min(axis["inclined_plus"], axis["inclined_minus"]),
            "inclined_surface_min_deg": min(surf["inclined_plus"], surf["inclined_minus"]),
            "vertical_axis_deg": axis["vertical"],
        }
    return out


def crossing_clearance_mm(
    theta_deg: float, thickness_t: float, length_l: float, height_h: float
) -> float:
    """Clearance at the waist of the tiled bow-tie: ``h - 2 l sin(theta) - t`` (mm).

    The two vertical walls that meet at ``s = l cos(theta)`` leave a mid-line gap ``h - 2 l sin(theta)``;
    with walls of finite thickness ``t`` they touch when the gap falls below ``t``. Negative clearance means
    the cell is closed (X-braced), positive means the re-entrant hinge is free. The mid-line criterion
    ``h/l > 2 sin(theta)`` is the ``t -> 0`` limit.
    """
    return height_h - 2.0 * length_l * math.sin(math.radians(theta_deg)) - thickness_t


def inclined_strut_free_length(theta_deg: float, length_l: float, height_h: float) -> float:
    """Longest centerline segment of an inclined strut between joints and crossings of the tiled bow-tie.

    Uses the RVE lattice ``a1 = (l cos, h - l sin)``, ``a2 = (l cos, l sin - h)`` of
    :func:`src.analysis.bloch_floquet.reentrant_wall_indicator`; for a non-crossing cell this is ``l``.
    """
    import numpy as np

    th = math.radians(theta_deg)
    lc, ls = length_l * math.cos(th), length_l * math.sin(th)
    motif = [
        ((0.0, 0.0), (0.0, height_h)),
        ((0.0, height_h), (lc, height_h - ls)),
        ((0.0, 0.0), (lc, ls)),
    ]
    a1, a2 = np.array([lc, height_h - ls]), np.array([lc, ls - height_h])
    p0, d0 = np.array([0.0, 0.0]), np.array([lc, ls])
    params = [0.0, 1.0]
    for n1 in range(-2, 3):
        for n2 in range(-2, 3):
            for q0, q1 in motif:
                q = np.add(q0, n1 * a1 + n2 * a2)
                e = np.add(q1, n1 * a1 + n2 * a2) - q
                den = d0[0] * e[1] - d0[1] * e[0]
                if abs(den) < 1e-12:
                    continue
                s = ((q - p0)[0] * e[1] - (q - p0)[1] * e[0]) / den
                u = ((q - p0)[0] * d0[1] - (q - p0)[1] * d0[0]) / den
                if 1e-9 < s < 1 - 1e-9 and -1e-9 <= u <= 1 + 1e-9:
                    params.append(s)
    return float(length_l * np.max(np.diff(np.sort(params))))


def maxwell_cell_count(theta_deg: float, length_l: float, height_h: float) -> tuple[int, int]:
    """Bars and pin joints per primitive cell of the tiled bow-tie centerline frame (2D Maxwell counting).

    Same lattice as :func:`src.analysis.bloch_floquet.reentrant_wall_indicator`. Non-crossing cell
    (``h > 2 l sin(theta)``): one vertical and two inclined walls meeting at two three-bar joints, so
    ``(b, j) = (3, 2)``, ``b - 2j = -1`` and connectivity ``Z = 2b/j = 3`` (bending-dominated). Crossing cell
    (``4/3 l sin(theta) < h < 2 l sin(theta)``): every inclined wall crosses two walls of the opposite family
    (two four-bar joints per cell, each inclined wall split in three) and consecutive collinear vertical walls overlap
    into continuous columns with two segments per period, so ``(b, j) = (8, 4)``, ``b - 2j = 0`` and ``Z = 4``,
    the isostatic limit of a periodic 2D frame.

    Raises:
        ValueError: At the crossing boundary or when ``h <= 4/3 l sin(theta)`` (secondary crossings, not counted).
    """
    ls = length_l * math.sin(math.radians(theta_deg))
    if height_h > 2.0 * ls * (1.0 + 1e-9):
        return 3, 2
    if 4.0 / 3.0 * ls < height_h < 2.0 * ls * (1.0 - 1e-9):
        return 8, 4
    raise ValueError(
        f"h = {height_h} mm is at the crossing boundary or in the secondary-crossing range (l sin = {ls:.3f} mm)"
    )
