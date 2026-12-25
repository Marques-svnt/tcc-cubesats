"""F2: LaTeX number macros are generated from truth.json only and the committed .tex stays in sync."""

import json
import re
from pathlib import Path

import pytest

T = json.loads(Path("truth.json").read_text())


def test_macros_are_rounded_truth_values() -> None:
    from scripts.export_fuv_macros import macro_values

    m = macro_values(T)
    assert m["fuvXsFone"] == f"{T['x_star']['first_natural_freq_hz']:.2f}"
    assert m["fuvXsT"] == f"{T['x_star']['transmissibility_ratio']:.3f}"
    assert m["fuvXzNuTwoD"] == f"{T['reference_cell_x0']['nu_2d_beam_theory']:.2f}"
    assert m["fuvMinMargin"] == f"{T['F1_C15_margins']['min_margin_design_case']:.2f}"
    assert all(re.fullmatch(r"fuv[A-Za-z]+", k) for k in m)
    assert all(re.fullmatch(r"[+-]?\d+(\.\d+)?(e[+-]?\d+)?", v) for v in m.values()), (
        "values must be plain numbers"
    )


def test_tex_file_is_in_sync_with_truth() -> None:
    from scripts.export_fuv_macros import TEX_OUT, macro_values, render

    if not TEX_OUT.parent.exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    assert TEX_OUT.read_text(encoding="utf-8") == render(macro_values(T))


def test_v3_macros_reuse_the_book_numbers() -> None:
    """F8-T01: the FUV v3.0 numbers of the TCC are the book's (same functions, sb -> fuv), plus the mass reduction."""
    from scripts.export_fuv_macros import macro_values
    from scripts.export_springer_brief_artifacts import macro_values as book_values

    m, b = macro_values(T), book_values(T)
    for k in (
        "DoeShiftOpen",
        "ATrange",
        "BFront",
        "BRankFront",
        "ResHiFone",
        "FatKa",
        "FatSe",
        "BuckGd",
        "BuckCl",
        "BndFbefore",
        "BndFafter",
        "ProdConfVal",
        "ProdConfCross",
        "SupClOneDispX",
        "ClearCold",
        "MsWallClTwo",
    ):
        assert m["fuv" + k] == b["sb" + k], k
    bs = T["F1_baselines"]["summary"]
    red = 100 * (
        1
        - bs["x_star"]["guided_rails"]["m_structural_kg"]
        / bs["solid_panel_1p6mm"]["guided_rails"]["m_structural_kg"]
    )
    assert m["fuvBlMassRedPct"] == f"{red:.1f}"


def test_monografia_is_in_sync_with_the_tcc_deliverable() -> None:
    """F8-T01: every .tex, the macro packages and the compiled PDF in monografia/ equal those of Entregas-finais/03-TCC."""
    src, dst = Path("Entregas-finais/03-TCC-Graduacao-UESC"), Path("monografia")
    if not src.exists() or not dst.exists():
        pytest.skip("Entregas-finais/ or monografia/ is not present in this checkout")
    files = [
        p.relative_to(src)
        for p in src.rglob("*")
        if p.is_file() and (p.suffix in {".tex", ".cls"} or p.name == "Main.pdf")
    ]
    assert any(f.name == "fuv-v21.tex" for f in files)
    for f in files:
        assert (dst / f).read_bytes() == (src / f).read_bytes(), f
    assert (dst / "TCC_CubeSat_Auxetico_ABNT.pdf").read_bytes() == (src / "Main.pdf").read_bytes()
