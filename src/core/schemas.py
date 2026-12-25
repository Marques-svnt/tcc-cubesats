"""Strict runtime data contracts and schemas using Pandera and Pydantic v2.

Enforces structural, geometric, DfAM, and NASA GSFC-STD-7000A qualification
invariants across CSV datasets, DoE sampling pipelines, and Pareto frontiers.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

import pandas as pd
import pandera.pandas as pa
from pandera.typing import DataFrame, Series
from pydantic import BaseModel, Field, model_validator

logger = logging.getLogger(__name__)


class AuxeticCellParameters(BaseModel):
    """Pydantic v2 contract for 3D re-entrant auxetic unit cell parameters."""

    theta_deg: float = Field(
        ge=45.0,
        le=85.0,
        description="Inclined rib angle relative to horizontal build plate in degrees.",
    )
    thickness_t_mm: float = Field(
        ge=0.50,
        le=2.50,
        description="Strut wall thickness in millimeters.",
    )
    length_l_mm: float = Field(
        ge=4.0,
        le=16.0,
        description="Inclined rib length in millimeters.",
    )
    height_h_mm: float = Field(
        ge=6.0,
        le=22.0,
        description="Vertical rib length in millimeters.",
    )
    notch_radius_mm: float = Field(
        default=0.50,
        ge=0.10,
        le=2.00,
        description="Fillet radius at re-entrant strut root in millimeters.",
    )

    @model_validator(mode="after")
    def verify_non_self_intersecting_cell(self) -> AuxeticCellParameters:
        """Ensures vertical height avoids internal apex collision."""
        import math

        theta_rad = math.radians(self.theta_deg)
        min_h = self.length_l_mm * math.sin(theta_rad) + 0.1
        if self.height_h_mm <= min_h:
            raise ValueError(
                f"Cell self-intersection: height_h_mm ({self.height_h_mm:.2f}) must exceed "
                f"l*sin(theta) + 0.1 ({min_h:.2f} mm)."
            )
        return self


class CanonicalFlightParameters(BaseModel):
    """DEPRECATED (pre-FUV v3.0 legacy Design #28 contract kept for backward compatibility only).

    Do NOT use these defaults for FUV v3.0 reporting or qualification. The authoritative
    FUV v3.0 values for ``x_star`` live in ``truth.json``. Kept because
    ``tests/test_properties.py`` verifies the legacy schema contract.
    """

    design_id: str = Field(default="Design_028")
    structural_mass_kg: float = Field(default=0.116, gt=0.05, le=0.35)
    f1_free_hz: float = Field(default=579.62, ge=100.0)
    f1_ppod_hz: float = Field(default=304.10, ge=100.0)
    transmissibility_ratio: float = Field(default=0.39, gt=0.0, le=2.0)
    payload_grms: float = Field(default=5.50, gt=0.0, le=30.0)
    stress_3sigma_nominal_mpa: float = Field(default=68.80, gt=0.0, le=230.0)
    stress_3sigma_notch_mpa: float = Field(default=166.91, gt=0.0, le=184.0)
    notch_kt: float = Field(default=1.26, ge=1.0, le=3.0)
    margin_of_safety_yield: float = Field(default=0.102, ge=0.0)
    steinberg_damage: float = Field(default=0.0458, ge=0.0, le=0.25)
    trl_digital: Literal[4] = 4
    trl_hardware: Literal[3] = 3


class CubeSatDoeSchema(pa.DataFrameModel):
    """Pandera schema for the Latin Hypercube DoE dataset (data/cubesat_fea_doe_dataset.csv)."""

    sample_id: Series[int] = pa.Field(ge=1, coerce=True)
    theta_deg: Series[float] = pa.Field(ge=45.0, le=85.0, coerce=True)
    thickness_t: Series[float] = pa.Field(ge=0.50, le=2.50, coerce=True)
    length_l: Series[float] = pa.Field(ge=4.0, le=16.0, coerce=True)
    height_h: Series[float] = pa.Field(ge=6.0, le=22.0, coerce=True)
    relative_density: Series[float] = pa.Field(gt=0.01, le=1.50, coerce=True)
    is_dfam_valid: Series[float] = pa.Field(isin=[0.0, 1.0], coerce=True)
    poisson_ratio: Series[float] = pa.Field(lt=0.0, coerce=True)
    e_effective_gpa: Series[float] = pa.Field(gt=0.0, le=68.0, coerce=True)
    sigma_y_effective_mpa: Series[float] = pa.Field(gt=0.0, le=230.0, coerce=True)
    m_total_kg: Series[float] = pa.Field(gt=0.088, le=0.50, coerce=True)
    first_natural_freq_hz: Series[float] = pa.Field(ge=100.0, coerce=True)
    second_natural_freq_hz: Series[float] = pa.Field(ge=100.0, coerce=True)
    third_natural_freq_hz: Series[float] = pa.Field(ge=100.0, coerce=True)
    peak_3sigma_stress_mpa: Series[float] = pa.Field(gt=0.0, coerce=True)
    payload_grms: Series[float] = pa.Field(gt=0.0, coerce=True)
    transmissibility_ratio: Series[float] = pa.Field(gt=0.0, coerce=True)
    margin_of_safety_yield: Series[float] = pa.Field(ge=-1.0, coerce=True)
    fatigue_damage_steinberg: Series[float] = pa.Field(ge=0.0, le=0.25, coerce=True)
    is_nasa_gevs_compliant: Series[float] = pa.Field(isin=[0.0, 1.0], coerce=True)
    execution_mode: Series[str] = pa.Field(coerce=True)
    modal_frequencies_str: Series[str] = pa.Field(coerce=True)

    class Config:
        strict = True
        coerce = True


class ParetoOptimalSchema(pa.DataFrameModel):
    """Pandera schema for the non-dominated Pareto frontier (data/pareto_optimal_designs.csv)."""

    design_id: Series[str] = pa.Field(str_startswith="pareto_", coerce=True)
    theta_deg: Series[float] = pa.Field(ge=45.0, le=75.0, coerce=True)
    thickness_t_mm: Series[float] = pa.Field(ge=0.60, le=1.80, coerce=True)
    length_l_mm: Series[float] = pa.Field(ge=4.0, le=8.50, coerce=True)
    height_h_mm: Series[float] = pa.Field(ge=8.0, le=14.0, coerce=True)
    relative_density: Series[float] = pa.Field(gt=0.05, le=0.60, coerce=True)
    poisson_ratio: Series[float] = pa.Field(lt=0.0, coerce=True)
    total_mass_kg: Series[float] = pa.Field(gt=0.088, le=0.308, coerce=True)
    f1_hz: Series[float] = pa.Field(ge=100.0, coerce=True)
    peak_stress_3sigma_mpa: Series[float] = pa.Field(gt=0.0, le=184.0, coerce=True)
    payload_grms: Series[float] = pa.Field(gt=0.0, le=14.1, coerce=True)
    transmissibility_ratio: Series[float] = pa.Field(gt=0.0, le=1.0, coerce=True)
    margin_of_safety_yield: Series[float] = pa.Field(ge=0.0, coerce=True)
    fatigue_damage_steinberg: Series[float] = pa.Field(ge=0.0, le=0.25, coerce=True)

    class Config:
        strict = True
        coerce = True


@pa.check_types
def load_validated_doe_dataset(csv_path: Path | str) -> DataFrame[CubeSatDoeSchema]:
    """Loads and validates the DoE dataset against CubeSatDoeSchema.

    Args:
        csv_path: Path to the DoE CSV dataset.

    Returns:
        Validated pandas DataFrame conforming to CubeSatDoeSchema.
    """
    df = pd.read_csv(csv_path)
    logger.info("Loaded and validating DoE dataset from %s (%d rows)", csv_path, len(df))
    return CubeSatDoeSchema.validate(df)


@pa.check_types
def load_validated_pareto_dataset(csv_path: Path | str) -> DataFrame[ParetoOptimalSchema]:
    """Loads and validates the Pareto-optimal designs dataset against ParetoOptimalSchema.

    Args:
        csv_path: Path to the Pareto optimal designs CSV file.

    Returns:
        Validated pandas DataFrame conforming to ParetoOptimalSchema.
    """
    df = pd.read_csv(csv_path)
    logger.info("Loaded and validating Pareto dataset from %s (%d rows)", csv_path, len(df))
    return ParetoOptimalSchema.validate(df)


class MooBenchmarkSchema(pa.DataFrameModel):
    """Pandera schema for the multi-seed MOO benchmark (data/processed/moo_benchmark_30runs.csv)."""

    algorithm: Series[str] = pa.Field(isin=["NSGA-II", "NSGA-III", "MOEA/D", "qNEHVI"], unique=True)
    n_runs: Series[int] = pa.Field(ge=1)
    n_evaluations: Series[int] = pa.Field(ge=1)
    hv_mean: Series[float] = pa.Field(ge=0.0)
    hv_std: Series[float] = pa.Field(ge=0.0)
    igd_plus_mean: Series[float] = pa.Field(ge=0.0, nullable=True)
    igd_plus_std: Series[float] = pa.Field(ge=0.0, nullable=True)
    wilcoxon_p_hv: Series[float] = pa.Field(ge=0.0, le=1.0, nullable=True)
    wilcoxon_p_igd_plus: Series[float] = pa.Field(ge=0.0, le=1.0, nullable=True)

    class Config:
        strict = True


class CubeSatFeaDatasetSchema(pa.DataFrameModel):
    """Pandera schema for the real-FEA DoE (data/processed/real_fea_chassis_doe.csv)."""

    theta_deg: Series[float] = pa.Field(ge=45.0, le=85.0)
    thickness_t: Series[float] = pa.Field(gt=0.0, le=2.5)
    length_l: Series[float] = pa.Field(gt=0.0, le=16.0)
    height_h: Series[float] = pa.Field(gt=0.0, le=25.0)
    relative_density: Series[float] = pa.Field(gt=0.0)
    relative_density_voxel: Series[float] = pa.Field(gt=0.0, le=1.0)
    is_dfam_valid: Series[bool]
    m_structural_kg: Series[float] = pa.Field(gt=0.0)
    first_natural_freq_hz: Series[float] = pa.Field(gt=0.0)
    peak_3sigma_stress_mpa: Series[float] = pa.Field(gt=0.0)
    payload_grms: Series[float] = pa.Field(gt=0.0)
    transmissibility_ratio: Series[float] = pa.Field(gt=0.0)
    effective_mass_z_captured: Series[float] = pa.Field(gt=0.0, le=1.0 + 1e-9)
    execution_mode: Series[str] = pa.Field(isin=["scikit_fem_p2"])

    class Config:
        strict = True
        coerce = True
