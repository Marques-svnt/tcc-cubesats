"""Quasi-static launch load on the 1U corner rails and Euler buckling of the inclined struts.

Load case: quasi-static axial overload ``n_g`` (g) on the full CubeSat mass plus the P-POD
deployer spring preload, carried in compression by the four square corner rails. The panels
are bonded to the rails, so strain compatibility gives the panel axial strain
``eps = sigma_rail / E_s``; an inclined strut at ``theta`` from the horizontal then sees the
axial strain ``eps sin^2(theta)`` and force ``E_s t b eps sin^2(theta)``. Its Euler load is
``P_cr = pi^2 E_s (b t^3 / 12) / (K l)^2`` (in-plane bending about the thin axis). In a crossing cell the
free length is the longest segment between crossings (``strut_free_length_mm``). The vertical walls see the
full axial strain ``eps`` over their height ``h``.
"""

import logging
import math
from dataclasses import dataclass

from pydantic import BaseModel, Field

from src.core.settings import get_settings

logger = logging.getLogger(__name__)
_MAT = get_settings().alsi10mg
G0_M_S2: float = 9.80665


class QuasiStaticLaunchCase(BaseModel):
    """Inputs of the quasi-static launch check (mm, N, kg, MPa)."""

    cubesat_mass_kg: float = Field(default=1.330, gt=0.0)
    load_factor_g: float = Field(default=15.0, gt=0.0)
    spring_preload_n: float = Field(default=40.0, ge=0.0)
    rail_side_mm: float = Field(default=8.5, gt=0.0)
    rail_length_mm: float = Field(default=113.5, gt=0.0)
    rail_effective_length_factor: float = Field(default=2.0, gt=0.0)
    theta_deg: float = Field(default=65.75, gt=0.0, lt=90.0)
    thickness_t_mm: float = Field(default=0.613, gt=0.0)
    length_l_mm: float = Field(default=10.42, gt=0.0)
    height_h_mm: float = Field(default=14.85, gt=0.0)
    strut_free_length_mm: float | None = Field(default=None, gt=0.0)  # None = l (non-crossing cell)
    panel_depth_mm: float = Field(default=1.60, gt=0.0)
    strut_effective_length_factor: float = Field(default=1.0, gt=0.0)
    young_modulus_mpa: float = Field(default=_MAT.material.young_modulus_gpa * 1e3, gt=0.0)
    yield_strength_mpa: float = Field(default=_MAT.strength_limits.yield_strength_mpa, gt=0.0)


@dataclass(frozen=True, slots=True)
class QuasiStaticLaunchResult:
    """Stresses, critical loads and safety factors of the quasi-static check."""

    axial_force_n: float
    rail_stress_mpa: float
    rail_yield_safety_factor: float
    rail_buckling_safety_factor: float
    panel_axial_strain: float
    strut_axial_force_n: float
    strut_critical_load_n: float
    strut_buckling_safety_factor: float
    strut_slenderness: float
    transition_slenderness: float
    strut_critical_stress_mpa: float
    vertical_wall_axial_force_n: float
    vertical_wall_critical_load_n: float
    vertical_wall_buckling_safety_factor: float


def evaluate_quasi_static_launch(case: QuasiStaticLaunchCase) -> QuasiStaticLaunchResult:
    """Evaluates rail compression, rail Euler buckling and inclined-strut Euler buckling.

    Args:
        case: Load case and geometry.

    Returns:
        QuasiStaticLaunchResult with safety factors (capacity / demand).
    """
    e_s = case.young_modulus_mpa
    force = case.load_factor_g * G0_M_S2 * case.cubesat_mass_kg + case.spring_preload_n
    a_rail = case.rail_side_mm**2
    sigma_rail = force / (4.0 * a_rail)
    p_cr_rail = (
        math.pi**2
        * e_s
        * (case.rail_side_mm**4 / 12.0)
        / (case.rail_effective_length_factor * case.rail_length_mm) ** 2
    )

    t, b = case.thickness_t_mm, case.panel_depth_mm
    eps = sigma_rail / e_s
    sin2 = math.sin(math.radians(case.theta_deg)) ** 2
    p_strut = e_s * t * b * eps * sin2
    k_l = case.strut_effective_length_factor * (case.strut_free_length_mm or case.length_l_mm)
    p_cr_strut = math.pi**2 * e_s * (b * t**3 / 12.0) / k_l**2

    p_cr_wall = (
        math.pi**2
        * e_s
        * (b * t**3 / 12.0)
        / (case.strut_effective_length_factor * case.height_h_mm) ** 2
    )
    result = QuasiStaticLaunchResult(
        axial_force_n=force,
        rail_stress_mpa=sigma_rail,
        rail_yield_safety_factor=case.yield_strength_mpa / sigma_rail,
        rail_buckling_safety_factor=p_cr_rail / (force / 4.0),
        panel_axial_strain=eps,
        strut_axial_force_n=p_strut,
        strut_critical_load_n=p_cr_strut,
        strut_buckling_safety_factor=p_cr_strut / p_strut,
        strut_slenderness=k_l / (t / math.sqrt(12.0)),
        transition_slenderness=math.pi * math.sqrt(e_s / case.yield_strength_mpa),
        strut_critical_stress_mpa=p_cr_strut / (t * b),
        vertical_wall_axial_force_n=e_s * t * b * eps,
        vertical_wall_critical_load_n=p_cr_wall,
        vertical_wall_buckling_safety_factor=p_cr_wall / (e_s * t * b * eps),
    )
    logger.info(
        "Quasi-static %.0f g: sigma_rail=%.3f MPa, SF_strut_buckling=%.1f (K=%.2f)",
        case.load_factor_g,
        sigma_rail,
        result.strut_buckling_safety_factor,
        case.strut_effective_length_factor,
    )
    return result
