"""Unit and regression tests for FUV v3.0 truth artifact and defense presentation synthesis.

Ensures that ``truth.json`` (FUV v3.0 canonical source of truth), the Pareto dataset,
and the defense presentation script remain intact and well-formed.
"""

import csv
import json
from pathlib import Path

import pytest


@pytest.fixture
def project_root() -> Path:
    """Returns the project root directory."""
    return Path(__file__).resolve().parent.parent


def test_fuv_v3_truth_and_pareto_artifacts(project_root: Path) -> None:
    """Validates the integrity of FUV v3.0 truth.json and the legacy Pareto CSV."""
    truth_path = project_root / "truth.json"
    csv_path = project_root / "data" / "pareto_optimal_designs.csv"

    assert truth_path.exists(), f"Canonical truth.json missing at {truth_path}"
    assert csv_path.exists(), f"Pareto CSV missing at {csv_path}"

    with open(truth_path, encoding="utf-8") as f:
        truth = json.load(f)

    assert truth.get("x_star"), "x_star missing from truth.json"
    assert "F1_baselines" in truth
    assert truth["x_star"]["first_natural_freq_hz"] >= 100.0
    assert 0.1 < truth["x_star"]["m_structural_kg"] < 0.3

    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 100
    assert "theta_deg" in rows[0]
    assert "total_mass_kg" in rows[0]
    assert "transmissibility_ratio" in rows[0]


def test_defense_presentation_script(project_root: Path) -> None:
    """Verifies that the 20-minute defense presentation script is complete."""
    presentation_path = project_root / "reports" / "apresentacao_banca_tcc.md"
    assert presentation_path.exists(), f"Presentation script missing at {presentation_path}"

    content = presentation_path.read_text(encoding="utf-8")

    assert "## Slide 1 — Capa do Projeto" in content
    assert "## Slide 20 — Síntese Final e Arguição" in content
    assert "20 minutos" in content
    assert "Prof.ª Dr.ª Nila Cecília de Faria Lopes Medeiros" in content
