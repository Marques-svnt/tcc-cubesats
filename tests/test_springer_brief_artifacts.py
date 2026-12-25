"""F6: the SpringerBriefs numbers and tables come from truth.json / code artifacts, and the book sources stay clean."""

import json
import math
import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

T = json.loads(Path("truth.json").read_text())


def test_book_macros_are_rounded_truth_values() -> None:
    from scripts.export_springer_brief_artifacts import macro_values

    m = macro_values(T)
    xs, c12 = (
        T["x_star"],
        T["F1_chassis_C01_C08_C12"]["c12"]["convergence"]["f1_hz"]["richardson_fine3"],
    )
    assert m["fuvXsFone"] == f"{xs['first_natural_freq_hz']:.2f}"
    assert m["fuvMeshFoneX"] == f"{c12['extrapolated']:.2f}"
    assert m["fuvMinMargin"] == f"{T['F1_C15_margins']['min_margin_design_case']:.2f}"
    assert (
        m["sbGyrE"] == f"{T['matched_density_reentrant_vs_gyroid']['gyroid']['e_z_gpa']:.2f}"
    )  # Artigo I numbers, renamed
    assert (
        m["sbQlogHv"] == f"{T['F3_C17_benchmark']['summary'][3]['hv_norm_final_mean']:.3f}"
    )  # EAAI numbers, renamed
    assert m["sbQsForce"] == f"{2.0 * 9.80665 * 15.0 * math.sqrt(3.0):.1f}"
    assert all(re.fullmatch(r"(fuv|sb)[A-Za-z]+", k) for k in m)
    assert all(re.fullmatch(r"[+-]?\d+(\.\d+)?(e[+-]?\d+)?", v) for v in m.values()), (
        "values must be plain numbers"
    )


def test_steinberg_worked_example_reproduces_the_solver_damage() -> None:
    """The three-band hand calculation of Chapter 1 adds up to the Steinberg damage stored in truth.json."""
    from scripts.export_springer_brief_artifacts import steinberg_bands

    sf = T["stress_and_fatigue_x_star"]
    bands = steinberg_bands(
        sf["sigma_rms_mpa"], sf["nu0_hz"], T["material"]["basquin_m"], T["material"]["basquin_c"]
    )
    assert sum(b["damage"] for b in bands) == pytest.approx(sf["d_steinberg"], rel=1e-6)
    assert [b["cycles"] for b in bands] == sorted((b["cycles"] for b in bands), reverse=True)


def test_mesh_counts_of_the_nominal_chassis() -> None:
    from scripts.export_springer_brief_artifacts import mesh_counts

    tets, nodes, dofs = mesh_counts(16, 32)
    assert tets == T["F1_chassis_C01_C08_C12"]["c01"]["cases"]["rve48_regular_production"]["n_tets"]
    assert dofs == 3 * nodes and nodes > tets


def _periodic_counts(theta: float, ln: float, h: float) -> tuple[int, int]:
    """Bars and joints per primitive cell of the tiled bow-tie centerline frame, by explicit graph construction."""
    th = math.radians(theta)
    lc, ls = ln * math.cos(th), ln * math.sin(th)
    motif = [((0.0, 0.0), (0.0, h)), ((0.0, h), (lc, h - ls)), ((0.0, 0.0), (lc, ls))]
    a = np.array([[lc, lc], [h - ls, ls - h]])  # columns: lattice vectors a1, a2
    shifts = [(n1, n2) for n1 in range(-3, 4) for n2 in range(-3, 4)]
    segs = [(np.add(p, a @ n), np.add(q, a @ n)) for n in shifts for p, q in motif]
    central = [
        s
        for n, s in zip((n for n in shifts for _ in motif), segs, strict=True)
        if max(map(abs, n)) <= 1
    ]
    pts = [p for s in segs for p in s]
    for (p, q), (r, s) in combinations(segs, 2):
        d1, d2 = q - p, s - r
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-12:
            continue
        u = ((r - p)[0] * d2[1] - (r - p)[1] * d2[0]) / den
        v = ((r - p)[0] * d1[1] - (r - p)[1] * d1[0]) / den
        if -1e-9 <= u <= 1 + 1e-9 and -1e-9 <= v <= 1 + 1e-9:
            pts.append(p + u * d1)

    def cell(x: np.ndarray) -> tuple[float, float]:
        f = (
            np.round(np.linalg.solve(a, x) % 1.0, 3) % 1.0
        )  # 1e-3 in cell units separates distinct joints and bars
        return tuple(float(v) for v in f)

    joints, bars = set(), set()
    for p, q in central:  # far from the patch edge every crossing partner is present
        d = q - p
        on = sorted(
            {
                round(float((x - p) @ d / (d @ d)), 9)
                for x in pts
                if abs(d[0] * (x - p)[1] - d[1] * (x - p)[0]) < 1e-7
                and -1e-9 <= (x - p) @ d <= d @ d + 1e-9
            }
        )
        for s0, s1 in zip(on, on[1:], strict=False):
            if s1 - s0 > 1e-7:
                bars.add(cell(p + 0.5 * (s0 + s1) * d))
        joints.update(cell(p + s * d) for s in on)
    return len(bars), len(joints)


@settings(max_examples=25, deadline=None)
@given(
    theta=st.floats(40.0, 75.0),
    ln=st.floats(5.0, 12.0),
    frac=st.floats(0.0, 1.0),
    crossing=st.booleans(),
)
def test_maxwell_cell_count_matches_the_frame_graph(
    theta: float, ln: float, frac: float, crossing: bool
) -> None:
    """Crossing raises the connectivity of the periodic pin-jointed frame from Z = 3 to the isostatic Z = 4."""
    from src.core.geometry import maxwell_cell_count

    ls = ln * math.sin(math.radians(theta))
    h = (4 / 3 * 1.03 + frac * (2 * 0.97 - 4 / 3 * 1.03)) * ls if crossing else (2.05 + frac) * ls
    b, j = maxwell_cell_count(theta, ln, h)
    assert (b, j) == _periodic_counts(theta, ln, h)
    assert (b - 2 * j, 2 * b / j) == ((0, 4.0) if crossing else (-1, 3.0))


def test_maxwell_cell_count_rejects_boundary_and_secondary_crossings() -> None:
    from src.core.geometry import maxwell_cell_count

    ls = 10.0 * math.sin(math.radians(60.0))
    for h in (2 * ls, 1.2 * ls):
        with pytest.raises(ValueError):
            maxwell_cell_count(60.0, 10.0, h)


def test_book_tex_files_are_in_sync_with_truth() -> None:
    from scripts.export_springer_brief_artifacts import (
        MACRO_FILE,
        TABLE_DIR,
        macro_values,
        render,
        tables,
    )

    if not MACRO_FILE.parent.exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    assert MACRO_FILE.read_text(encoding="utf-8") == render(macro_values(T), T["git_commit"])
    for name, src in tables(T).items():
        assert (TABLE_DIR / name).read_text(encoding="utf-8") == src


BANNED = (
    "868.79",
    "868,79",
    "1.72~MPa",
    "1.72 MPa",
    "1.718",
    "8.59",
    "8.60",
    "-10 dB",
    "-10~dB",
    "5.46",
    "-12.63",
    "12.63",
    "-13.81",
    "-1.48",
    "0.1252",
    "0.10497",
    "283.0",
    "413.0",
    "31.5",
    "62.5",
    "-12.6",
    "50.76",
    "116.0",
    "CalculiX",
    "certified",
    "APPROVED",
    "5020B",
    "V\\&V 20",
    "GSFC-STD-7000A",
    "exploits the surrogate",
    "Candidate 28",
    "#28",
    "shielding",
    "submodel",
    "pre-stressed",
    "Pre-stressed",
    "1,028,400",
    "1{,}028{,}400",
    "219",
    "five orders",
    "nu_{\\text{eff}}",
    "functionally graded",
    "0.0053",
    "+3 dB",
    "9.95",
    # F7-T04 editorial: no drafts, internal script or ticket names, renamed integrity report
    "earlier draft",
    "run_tcc_t01",
    "frente_a",
    "Integrity Memorial",
    "F7-T0",
    "Thirty-seed",
)


def _book_sources() -> dict[str, str]:
    from scripts.export_springer_brief_artifacts import OUT_DIR

    files = [
        OUT_DIR / "main.tex",
        *sorted((OUT_DIR / "frontmatter").glob("*.tex")),
        *sorted((OUT_DIR / "chapters").glob("*.tex")),
        *sorted((OUT_DIR / "appendices").glob("*.tex")),
    ]
    return {
        p.name: "\n".join(
            x for x in p.read_text(encoding="utf-8").splitlines() if not x.lstrip().startswith("%")
        )
        for p in files
    }


def test_book_sources_are_clean_and_modular() -> None:
    from scripts.export_springer_brief_artifacts import OUT_DIR

    if not (OUT_DIR / "main.tex").exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    src = _book_sources()
    for name, body in src.items():
        for bad in BANNED:
            assert bad not in body, f"{bad!r} in {name}"
    chapters = {k: v for k, v in src.items() if re.match(r"0[1-7]_", k)}
    assert len(chapters) == 7
    for name, body in chapters.items():
        assert "\\abstract*{" in body and "\\abstract{" in body and "\\begin{svgraybox}" in body, (
            name
        )
        assert not re.search(r"\bC(0[1-9]|1\d|2[0-4])\b", body), f"internal backlog label in {name}"
    body = "\n".join(src.values())
    keys = set(
        re.findall(r"@\w+\{([^,]+),", (OUT_DIR / "references.bib").read_text(encoding="utf-8"))
    )
    cited = {
        k.strip() for grp in re.findall(r"\\cite[tp]?\*?\{([^}]+)\}", body) for k in grp.split(",")
    }
    assert cited <= keys, cited - keys
    # The companion manuscripts are unpublished: the book must neither cite them nor call them submitted
    assert not any(k.startswith("andrade2026") for k in cited)
    assert not re.search(r"submitted", body, re.IGNORECASE)
    assert len(cited) >= 70
    assert len(set(re.findall(r"\\index\{([^}!|]+)", body))) >= 100


def test_book_compiles_cleanly_within_the_springer_page_window() -> None:
    from scripts.export_springer_brief_artifacts import OUT_DIR

    log, ind = OUT_DIR / "main.log", OUT_DIR / "main.ind"
    if not log.exists():
        pytest.skip("book not compiled")
    text = log.read_text(encoding="latin-1")
    assert "LaTeX Error" not in text and "Undefined control sequence" not in text
    assert "undefined" not in re.sub(r"\s+", " ", text).replace("pdfTeX warning", ""), (
        "undefined references or citations"
    )
    pages = int(re.search(r"Output written on main\.pdf \((\d+) pages", text).group(1))
    over = [float(x) for x in re.findall(r"Overfull \\hbox \((\d+\.\d+)pt too wide", text)]
    assert max(over, default=0.0) <= 5.0, over
    assert 105 <= pages <= 122, pages
    assert len(re.findall(r"^\s*\\item ", ind.read_text(encoding="latin-1"), re.M)) >= 100


def test_margin_cells_and_figure_legibility_rules(tmp_path: Path) -> None:
    """F7-T04: trivial margins print as > 100; a figure whose text would print below 8 pt is refused."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from scripts.export_springer_brief_artifacts import MIN_PT, TEXTWIDTH_IN, _ms, _save

    assert (
        _ms(100.5) == "$> 100$" and _ms(3.889) == "\\num{+3.89}" and _ms(-0.578) == "\\num{-0.58}"
    )
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 2.0))
    ax.set_xlabel("label", fontsize=MIN_PT)
    _save(fig, tmp_path / "ok.pdf")
    ax.set_title(
        "too small", fontsize=MIN_PT / 2
    )  # below 8 pt even after scaling the cropped drawing up to the text width
    with pytest.raises(ValueError, match="below"):
        _save(fig, tmp_path / "bad.pdf")
    plt.close(fig)


def test_sota_references_are_doi_verified_entries() -> None:
    """F7-T04: every study of the state-of-the-art table is a bib entry with a DOI (metadata checked against Crossref)."""
    from scripts.export_springer_brief_artifacts import OUT_DIR, SOTA

    bib = (OUT_DIR / "references.bib").read_text(encoding="utf-8")
    entries = dict(re.findall(r"@\w+\{([^,]+),(.*?)\n\}", bib, re.S))
    for key, *_ in SOTA:
        assert key in entries, key
        assert re.search(r"doi\s*=\s*\{10\.\d{4,9}/", entries[key]), key
