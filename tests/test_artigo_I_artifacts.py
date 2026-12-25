"""F4: the Artigo I numbers, tables and figure data come from truth.json / code artifacts and the .tex files stay in sync."""

import json
import math
import re
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

T = json.loads(Path("truth.json").read_text())


def test_artigo_I_macros_are_rounded_truth_values() -> None:
    from scripts.export_artigo_I_artifacts import macro_values

    m = macro_values(T)
    gy = T["matched_density_reentrant_vs_gyroid"]
    assert (
        m["fuvXsFone"] == f"{T['x_star']['first_natural_freq_hz']:.2f}"
    )  # FUV v2.1 macros are included
    assert m["artIGyrE"] == f"{gy['gyroid']['e_z_gpa']:.2f}"
    assert (
        m["artIStiffGain"]
        == f"{100 * (gy['reentrant']['e_z_gpa'] / gy['gyroid']['e_z_gpa'] - 1):.0f}"
    )
    assert m["artIBlochGaps"] == f"{T['bloch_x0']['n_complete_gaps']:.0f}"
    assert m["artIXzAsterDiff"] == f"{T['chassis_x0']['code_aster_max_rel_diff_first12']:.1e}"
    assert (
        m["artIHeliMS"] == f"{T['F1_C21_memorial']['helicoil_m3']['ms_pullout_ultimate_1.4']:.1f}"
    )
    assert (
        float(m["artIXsGapMm"]) < 0 < float(m["artINcGapMm"])
    )  # x* crosses at mid-line, the h = 25 mm cell does not
    assert float(m["artIBaseGrms"]) == pytest.approx(14.14, abs=0.01)
    assert all(re.fullmatch(r"(fuv|artI)[A-Za-z]+", k) for k in m)
    assert all(re.fullmatch(r"[+-]?\d+(\.\d+)?(e[+-]?\d+)?", x) for x in m.values())


@settings(max_examples=40, deadline=None)
@given(
    theta=st.floats(40.0, 75.0),
    lt=st.floats(5.0, 12.0),
    t=st.floats(0.3, 1.2),
    gap=st.floats(-0.9, 0.9),
)
def test_finite_thickness_crossing_criterion_matches_the_wall_indicator(
    theta: float, lt: float, t: float, gap: float
) -> None:
    """Walls of adjacent cells touch at the waist iff h - 2 l sin(theta) < t (rounded-end walls of thickness t)."""
    from src.analysis.bloch_floquet import reentrant_wall_indicator
    from src.core.geometry import crossing_clearance_mm

    th = math.radians(theta)
    h = 2 * lt * math.sin(th) + gap * t * 1.5
    if h <= lt * math.sin(th):
        return  # undefined cell
    c = crossing_clearance_mm(theta, t, lt, h)
    assert c == pytest.approx(h - 2 * lt * math.sin(th) - t)
    if abs(c) < 1e-3:
        return
    # waist between the two vertical walls that meet at s = l cos(theta): z in [l sin, h - l sin] (gap > 0)
    z_mid = 0.5 * h
    solid = bool(
        reentrant_wall_indicator(np.array([lt * math.cos(th)]), np.array([z_mid]), theta, t, lt, h)[
            0
        ]
    )
    assert solid == (c < 0)


def test_artigo_I_tex_files_are_in_sync_with_truth() -> None:
    from scripts.export_artigo_I_artifacts import OUT_DIR, macro_values, render, tables

    if not OUT_DIR.exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    from scripts.export_artigo_I_artifacts import SUBMISSION_DIR

    for d in (OUT_DIR, SUBMISSION_DIR):
        assert (d / "artigo_I_numbers.tex").read_text(encoding="utf-8") == render(
            macro_values(T), T["git_commit"]
        ), d
    for name, src in tables(T).items():
        assert (OUT_DIR / name).read_text(encoding="utf-8") == src


def test_psd_curves_reproduce_the_truth_responses() -> None:
    """The cached PSD curves of Fig. 4/5 come from solve_chassis runs that reproduce the C08 / FUV v2.1 values."""
    from scripts.export_artigo_I_artifacts import PSD_CACHE

    if not PSD_CACHE.exists():
        pytest.skip("run scripts.export_artigo_I_artifacts first")
    c = json.loads(PSD_CACHE.read_text())
    c08 = T["F1_chassis_C01_C08_C12"]["c08"]["cases"]
    for key, d in c["cases"].items():
        f, p = np.asarray(d["freq_hz"]), np.asarray(d["payload_g2_hz"])
        assert math.sqrt(np.trapezoid(p, f)) == pytest.approx(c08[key]["payload_grms"], rel=1e-9)
    assert c["cases"]["guided_rails_z"]["sigma_3sigma_vm_mpa"] == pytest.approx(
        T["x_star"]["peak_3sigma_stress_mpa"], rel=1e-9
    )


def test_main_tex_is_clean_and_cites_only_known_keys() -> None:
    from scripts.export_artigo_I_artifacts import (
        SUBMISSION_DIR as OUT_DIR,  # the official manuscript
    )

    if not (OUT_DIR / "main.tex").exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    tex = "".join(
        p.read_text(encoding="utf-8") for p in [OUT_DIR / "main.tex", *OUT_DIR.glob("tab_*.tex")]
    )
    body = "\n".join(line for line in tex.splitlines() if not line.lstrip().startswith("%"))
    for bad in (
        "src/",
        "scripts/",
        "to be added",
        "TODO",
        "certified",
        "CalculiX",
        "auxetic shielding",
        "proxy",
        "GSFC-STD-7000A",
        "5020B",
        "V\\&V 20",
        "-12.6",
        "-1.48",
        "8.59",
    ):
        assert bad not in body, bad
    assert not re.search(r"\bC(0[1-9]|1\d|2[0-4])\b", body), "internal backlog labels"
    keys = set(
        re.findall(r"@\w+\{([^,]+),", (OUT_DIR / "references.bib").read_text(encoding="utf-8"))
    )
    cited = {
        k.strip() for grp in re.findall(r"\\cite[tp]?\{([^}]+)\}", body) for k in grp.split(",")
    }
    assert cited <= keys, cited - keys
    assert not any(k.startswith("andrade2026") for k in cited), (
        "unpublished companion manuscripts are not cited"
    )
    assert len(keys) >= 45


def test_v3_tables_are_generated_and_cited() -> None:
    """F9-T01: the FUV v3.0 tables (G2, G5, M1, M2, M5) exist, keep the labels main.tex cites, and the article inputs them."""
    from scripts.export_artigo_I_artifacts import OUT_DIR, tables

    tb = tables(T)
    labels = {
        "tab_baselines.tex": "tab:baselines",
        "tab_resolved_vs_homogenized.tex": "tab:resolved",
        "tab_boundary_conditions_sensitivity.tex": "tab:supports",
        "tab_local_stress_and_fatigue.tex": "tab:fatigue",
        "tab_safety_margins.tex": "tab:margins",
        "tab_manufacturing_memorial.tex": "tab:wall-buckling",
    }
    for name, label in labels.items():
        assert f"\\label{{{label}}}" in tb[name], name
    assert "Rail under spring preload and 15~g inertia" in tb["tab_manufacturing_memorial.tex"]
    if (OUT_DIR / "main.tex").exists():
        tex = (OUT_DIR / "main.tex").read_text(encoding="utf-8")
        assert all(f"\\input{{{n[:-4]}}}" in tex for n in labels)
