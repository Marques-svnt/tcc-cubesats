"""F3.1: the EAAI paper numbers, tables and figure come from truth.json and the .tex files stay in sync."""

import json
import re
from pathlib import Path

import pytest

T = json.loads(Path("truth.json").read_text())


def test_eaai_macros_are_rounded_truth_values() -> None:
    from scripts.export_eaai_artifacts import PROD, macro_values

    m = macro_values(T)
    v = T["F3_C16_surrogate_ablation"]["variants"]
    assert (
        m["fuvXsFone"] == f"{T['x_star']['first_natural_freq_hz']:.2f}"
    )  # FUV v2.1 macros are included
    assert (
        m["eaaiXsProdFone"] == f"{T['x_star']['first_natural_freq_hz']:.2f}"
    )  # x* on the DoE base (converged C^H, FUV v3.0)
    assert (
        m["eaaiProdXsBias"]
        == f"{100 * v[PROD]['x_star_bias']['fuv_v30_converged_c_h']['first_natural_freq_hz']:.2f}"
    )
    assert m["eaaiExtN"] == f"{T['F3_C16_surrogate_ablation']['n_external']:.0f}"
    assert (
        m["eaaiRefT"] == f"{T['F3_C17_benchmark']['reference_point'][1]:.2f}"
        and float(m["eaaiRefT"]) > 1.11
    )
    assert m["eaaiRouteBoHv"] == f"{T['F3_C18_fea_bo']['hv_norm']['qlognehvi_on_fea']['mean']:.3f}"
    assert float(m["eaaiMonoBiasMax"]) < float(
        m["eaaiNoMonoBiasMin"]
    )  # the monotonicity prior drives the bias
    assert all(re.fullmatch(r"(fuv|eaai)[A-Za-z]+", k) for k in m)
    assert all(re.fullmatch(r"[+-]?\d+(\.\d+)?(e[+-]?\d+)?", x) for x in m.values())


def test_eaai_tex_files_are_in_sync_with_truth() -> None:
    from scripts.export_eaai_artifacts import OUT_DIR, macro_values, render, tables

    if not OUT_DIR.exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    assert (OUT_DIR / "eaai-numbers.tex").read_text(encoding="utf-8") == render(
        macro_values(T), T["git_commit"]
    )
    for name, src in tables(T).items():
        assert (OUT_DIR / name).read_text(encoding="utf-8") == src


def test_revision_macros_come_from_the_tolerance_and_replicate_artifacts() -> None:
    from scripts.export_eaai_artifacts import macro_values

    m = macro_values(T)
    tol, rep = T["F3_tolerance_sensitivity"]["summary"], T["F3_C16_replicates"]
    assert (
        m["eaaiTolFoneMin"] == f"{tol['f1_min_hz']:.1f}"
        and m["eaaiTolN"] == f"{tol['n_designs']:.0f}"
    )
    assert m["eaaiTolMsMin"] == f"{tol['ms_yield_min']:.1f}"
    prod = rep["variants"]["resnet_ga0.0075_mono0.1"]["ensemble_bias_pct"]
    assert (
        m["eaaiRepProdEnsBias"] == f"{prod['mean']:.2f}"
        and m["eaaiRepProdEnsBiasLo"] == f"{prod['ci95_low']:.2f}"
    )
    assert (
        m["eaaiPooledRtwoFone"]
        == f"{rep['stored_production_ensemble_test_r2']['pooled']['r2_f1']:.3f}"
    )


def test_main_tex_has_no_internal_labels_code_paths_or_placeholders() -> None:
    from scripts.export_eaai_artifacts import OUT_DIR

    if not OUT_DIR.exists():
        pytest.skip("Entregas-finais/ is not versioned in this checkout")
    body = "".join(
        p.read_text(encoding="utf-8") for p in [OUT_DIR / "main.tex", *OUT_DIR.glob("tab_*.tex")]
    )
    body = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith("%"))
    for bad in ("C16", "C17", "C18", "src/", "to be added", "andrade2026"):
        assert bad not in body, bad
    # No leftover PENDING-USER placeholders after Wave 2 (Zenodo DOI deposit note is prose)
    assert body.count("PENDING-USER") == 0


def test_abstract_p_value_bound_holds_for_both_prior_pairs() -> None:
    """The abstract states p < 1e-3 for the monotonicity-prior test; both pairs of the replicate ablation must satisfy it."""
    import json
    from pathlib import Path

    t = json.loads(Path("truth.json").read_text(encoding="utf-8"))
    pairs = t["F3_C16_replicates"]["tests_mono_on_vs_off"].values()
    assert all(p["ensemble_level_k5"]["paired_t_p"] < 1e-3 for p in pairs)
