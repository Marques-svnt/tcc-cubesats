"""F4: numbers, tables and figures of Artigo I (cell to chassis; merge of Papers 1 + 2), from code artifacts only.

Macros: every FUV v2.1 macro of scripts/export_fuv_macros.py (prefix ``fuv``) plus the Artigo I numbers
(prefix ``artI``), read from truth.json and data/processed artifacts. Tables are written next to main.tex and
included with ``\\input``. Figure data that truth.json does not hold (PSD curves of three chassis cases and the
Bloch bands of x0) are recomputed with the production solvers once and cached in data/processed/.
Rerun after build_truth_json; tests/test_artigo_I_artifacts.py fails if the .tex files are stale.

Usage: ``.venv/bin/python -m scripts.export_artigo_I_artifacts``

Outputs (Entregas-finais/02-Artigos-Cientificos/02-Aerospace-Science-and-Technology-Elsevier/):
    artigo_I_numbers.tex, tab_*.tex, figures/fig{1..5}_*.pdf
"""

import json
import logging
import math
import shutil
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.export_fuv_macros import macro_values as fuv_macro_values
from src.core.geometry import crossing_clearance_mm

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "Entregas-finais" / "02-Artigos-Cientificos" / "02-Aerospace-Science-and-Technology-Elsevier"
SUBMISSION_DIR = OUT_DIR / "submission_ast"  # official manuscript (11 pt); OUT_DIR keeps the generated tables and figures
PSD_CACHE = ROOT / "data" / "processed" / "artigo_I_psd_curves.json"
BLOCH_CACHE = ROOT / "data" / "processed" / "artigo_I_bloch_x0.json"
DOE = ROOT / "data" / "processed" / "real_fea_chassis_doe.csv"
PSD_CASES = ("guided_rails_z", "guided_rails_x", "clamped_feet_x")
F1 = "first_natural_freq_hz"
ELS_TEXTWIDTH_IN = 468.0 / 72.27  # elsarticle preprint 3p text width


def _doe_clearance() -> tuple[np.ndarray, np.ndarray]:
    """Mid-line margin h/l - 2 sin(theta) and finite-thickness clearance (mm) of the DoE rows."""
    d = pd.read_csv(DOE)
    mid = d["height_h"] / d["length_l"] - 2 * np.sin(np.radians(d["theta_deg"]))
    fin = [crossing_clearance_mm(*r) for r in d[["theta_deg", "thickness_t", "length_l", "height_h"]].itertuples(index=False)]
    return mid.to_numpy(), np.asarray(fin)


def _panel() -> tuple[float, float, float]:
    """Width, height and wall thickness (mm) of the cellular part of one side panel (between rails and frames)."""
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    c = ChassisModelConfig()
    return c.width_mm - 2 * c.rail_side_mm, c.height_mm - 2 * c.frame_height_mm, c.panel_thickness_mm


def macro_values(t: dict) -> dict[str, str]:
    """Macro name -> formatted number (FUV v2.1 macros + Artigo I macros)."""
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

    x0, xs, gy = t["reference_cell_x0"], t["x_star"], t["matched_density_reentrant_vs_gyroid"]
    re_, gyr = gy["reentrant"], gy["gyroid"]
    c08 = t["F1_chassis_C01_C08_C12"]["c08"]["cases"]
    c11x = t["F1_C11_local_stress"]["cases"]["guided_rails|payload_1p0kg|x"]  # design case: guided rails, 1.0 kg
    mur = t["stress_and_fatigue_x_star"]["murakami"]
    c21 = t["F1_C21_memorial"]
    mid, fin = _doe_clearance()
    f = np.geomspace(20.0, 2000.0, 4000)
    spec: list[tuple[str, Callable[[], float], str]] = [
        # crossing criterion (mid-line gap h - 2 l sin theta in mm; clearance = gap - t)
        ("artIXzGapMm", lambda: x0["h_mm"] - 2 * x0["l_mm"] * math.sin(math.radians(x0["theta_deg"])), ".2f"),
        ("artIXsGapMm", lambda: xs["height_h"] - 2 * xs["length_l"] * math.sin(math.radians(xs["theta_deg"])), ".3f"),
        ("artINcGapMm", lambda: 25.0 - 2 * x0["l_mm"] * math.sin(math.radians(x0["theta_deg"])), ".2f"),
        ("artIXsClear", lambda: crossing_clearance_mm(xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"]), ".3f"),
        ("artIXsMargin", lambda: xs["height_h"] / xs["length_l"] - 2 * math.sin(math.radians(xs["theta_deg"])), ".4f"),
        ("artIXsTl", lambda: xs["thickness_t"] / xs["length_l"], ".4f"),
        ("artIXzTl", lambda: x0["t_mm"] / x0["l_mm"], ".4f"),
        ("artIXsCellHeight", lambda: 2 * (xs["height_h"] - xs["length_l"] * math.sin(math.radians(xs["theta_deg"]))), ".2f"),
        ("artIXsCellWidth", lambda: 2 * xs["length_l"] * math.cos(math.radians(xs["theta_deg"])), ".2f"),
        ("artIXzCellWidth", lambda: 2 * x0["l_mm"] * math.cos(math.radians(x0["theta_deg"])), ".2f"),
        ("artISinFortyFive", lambda: 2 * math.sin(math.radians(45.0)), ".3f"),
        # cells across one side panel of the 1U envelope (ChassisModelConfig defaults: rails and frames excluded)
        ("artIPanelW", lambda: _panel()[0], ".1f"), ("artIPanelH", lambda: _panel()[1], ".1f"),
        ("artIPanelCellsX", lambda: _panel()[0] / (2 * xs["length_l"] * math.cos(math.radians(xs["theta_deg"]))), ".1f"),
        ("artIPanelCellsZ", lambda: _panel()[1] / (2 * (xs["height_h"] - xs["length_l"] * math.sin(math.radians(xs["theta_deg"])))), ".1f"),
        ("artIWallOverCell", lambda: _panel()[2] / (2 * xs["length_l"] * math.cos(math.radians(xs["theta_deg"]))), ".2f"),
        ("artINcSpecEz", lambda: t["F1_C03_C02_C01_rve"]["C03_convergence"]["noncrossing_h25"]["e_z_gpa"]["values"][2]
         / t["F1_C03_C02_C01_rve"]["C03_convergence"]["noncrossing_h25"]["relative_density_voxel"]["values"][2], ".1f"),
        ("artIXzSpecEz", lambda: t["F1_C03_C02_C01_rve"]["C03_convergence"]["x0"]["e_z_gpa"]["values"][2]
         / t["F1_C03_C02_C01_rve"]["C03_convergence"]["x0"]["relative_density_voxel"]["values"][2], ".1f"),
        ("artIDoeN", lambda: len(mid), ".0f"),
        ("artIDoeMidCross", lambda: int(np.sum(mid < 0)), ".0f"),
        ("artIDoeFinCross", lambda: int(np.sum(fin < 0)), ".0f"),
        ("artIDoeFinCrossPct", lambda: 100 * np.mean(fin < 0), ".0f"),
        ("artIDoeBandOnly", lambda: int(np.sum((fin < 0) & (mid >= 0))), ".0f"),
        # matched density: re-entrant x0 shape vs sheet gyroid
        *[(f"artIRe{n}", (lambda k=k: re_[k]), fmt) for n, k, fmt in (
            ("Rho", "relative_density_voxel", ".4f"), ("Thick", "thickness_t_mm", ".3f"), ("Ex", "e_x_gpa", ".2f"),
            ("Ey", "e_y_gpa", ".2f"), ("Ez", "e_z_gpa", ".2f"), ("Gxz", "g_xz_gpa", ".2f"), ("Gyz", "g_yz_gpa", ".2f"),
            ("Gxy", "g_xy_gpa", ".2f"), ("Nuzx", "nu_zx_eff", ".2f"), ("SpecEz", "specific_e_z_gpa", ".1f"),
            ("EigMin", "min_eigenvalue_gpa", ".2f"))],
        *[(f"artIGyr{n}", (lambda k=k: gyr[k]), fmt) for n, k, fmt in (
            ("Rho", "relative_density_voxel", ".4f"), ("E", "e_z_gpa", ".2f"), ("G", "g_xz_gpa", ".2f"), ("Nu", "nu_zx_eff", ".2f"),
            ("SpecE", "specific_e_z_gpa", ".1f"), ("Cell", "cell_size_mm", ".2f"), ("Level", "level_set_c", ".3f"),
            ("EigMin", "min_eigenvalue_gpa", ".2f"))],
        ("artIStiffGain", lambda: 100 * (re_["e_z_gpa"] / gyr["e_z_gpa"] - 1), ".0f"),
        ("artIReAniso", lambda: re_["e_y_gpa"] / re_["e_x_gpa"], ".1f"),
        ("artIReExOverGyr", lambda: re_["e_x_gpa"] / gyr["e_z_gpa"], ".2f"),
        # Bloch-FEM of x0
        ("artIBlochGaps", lambda: t["bloch_x0"]["n_complete_gaps"], ".0f"),
        ("artIBlochBands", lambda: len(t["bloch_x0"]["band_max_hz"]), ".0f"),
        ("artIBlochTopMax", lambda: max(t["bloch_x0"]["band_max_hz"]) / 1e3, ".0f"),
        ("artIBlochRatio", lambda: t["bloch_x0"]["band_min_hz"][3] / 2000.0, ".0f"),
        ("artIBlochRatioShock", lambda: t["bloch_x0"]["band_min_hz"][3] / 1e4, ".0f"),
        # x0 chassis (FUV reference) and Code_Aster check
        *[(f"artIXzFone{n}", (lambda k=k: t["chassis_x0"]["f1_mesh_convergence_hz"][k]), ".1f")
          for n, k in (("A", "8x16"), ("B", "12x24"), ("C", "16x32"), ("D", "24x48"))],
        ("artIXzAsterDiff", lambda: t["chassis_x0"]["code_aster_max_rel_diff_first12"], ".1e"),
        ("artIFoneRatio", lambda: xs[F1] / 100.0, ".1f"),
        ("artIFoneOverBand", lambda: xs[F1] / 2000.0, ".2f"),
        # base PSD (GSFC-STD-7000B qualification) integrated on the solver grid
        ("artIBaseGrms", lambda: math.sqrt(np.trapezoid(np.asarray(evaluate_nasa_gevs_psd(f), dtype=float), f)), ".2f"),
        ("artIXsTIntegrated", lambda: xs["payload_grms"] / math.sqrt(np.trapezoid(np.asarray(evaluate_nasa_gevs_psd(f), dtype=float), f)), ".3f"),
        # C08: participation along the excitation axis (cumulative effective mass of the extracted modes)
        *[(f"artIEffMass{s}{a.upper()}", (lambda k=f"{sk}_{a}": 100 * c08[k]["effective_mass_fraction_cumulative"]), ".1f")
          for s, sk in (("Gd", "guided_rails"), ("Cl", "clamped_feet")) for a in "xyz"],
        ("artIClampFoneDrop", lambda: 100 * (1 - c08["clamped_feet_x"]["f1_hz"] / c08["guided_rails_x"]["f1_hz"]), ".1f"),
        ("artIClampSigmaRatio", lambda: c08["clamped_feet_x"]["sigma_3sigma_vm_mpa"] / c08["guided_rails_x"]["sigma_3sigma_vm_mpa"], ".0f"),
        # C11 local stress and local fatigue (lateral axis governs)
        *[(f"artILocD{n}{m}", (lambda src=src, k=k: src()[k]), ".1e")
          for n, src in (("Bound", lambda: c11x["fatigue_bound_120s"]), ("Rve", lambda: c11x["rve_localization"]["192"]["fatigue_120s"]))
          for m, k in (("Dirlik", "d_dirlik"), ("Tovo", "d_tovo_benasciutti"), ("Narrow", "d_narrowband"), ("Steinberg", "d_steinberg"))],
        ("artILocSigmaRmsBound", lambda: c11x["fatigue_bound_120s"]["sigma_rms_mpa"], ".2f"),
        ("artILocSigmaRmsRve", lambda: c11x["rve_localization"]["192"]["fatigue_120s"]["sigma_rms_mpa"], ".2f"),
        ("artILocNuZeroRve", lambda: c11x["rve_localization"]["192"]["fatigue_120s"]["nu0_hz"], ".0f"),
        ("artILocAlphaRve", lambda: c11x["rve_localization"]["192"]["fatigue_120s"]["alpha2"], ".3f"),
        ("artIMurakamiOverBound", lambda: mur["HV115"]["fatigue_limit_mpa"]["100um"] / c11x["bound_kt_over_rho_sigma_3sigma_mpa"], ".1f"),
        *[(f"artIMurakami{hn}{n}", (lambda h=h, k=k: mur[f"HV{h}"]["fatigue_limit_mpa"][k]), ".0f")
          for hn, h in (("Low", "100"), ("High", "125")) for n, k in (("A", "20um"), ("B", "50um"), ("C", "100um"))],
        # C21 memorial extras
        ("artIHeliMS", lambda: c21["helicoil_m3"]["ms_pullout_ultimate_1.4"], ".1f"),
        ("artIHeliEngage", lambda: c21["helicoil_m3"]["engagement_mm"], ".1f"),
        ("artIHeliSti", lambda: c21["helicoil_m3"]["d_sti_mm"], ".2f"),
        ("artIStrutSlender", lambda: c21["quasi_static_analytic"]["preload_55.6N_K1"]["strut_slenderness"], ".1f"),
        ("artIStrutTransition", lambda: c21["quasi_static_analytic"]["preload_55.6N_K1"]["transition_slenderness"], ".1f"),
        ("artIFreeLengthRatio", lambda: c21["buckling_free_length_mm"]["inclined_strut_free_length"] / xs["length_l"], ".3f"),
        ("artIRhoOver", lambda: 100 * (t["x_star_fuv_v2_history"]["relative_density_voxel"] / xs["relative_density_voxel"] - 1), ".1f"),
        # derived figures quoted in the text
        ("artIClusterMin", lambda: t["F1_chassis_C01_C08_C12"]["c01"]["cases"]["rve96_jitter_eps1e-05"]["frequencies_hz"][0], ".2f"),
        ("artIClusterMax", lambda: t["F1_chassis_C01_C08_C12"]["c01"]["cases"]["rve96_jitter_eps1e-05"]["frequencies_hz"][3], ".2f"),
        ("artIClusterSpread", lambda: 100 * (lambda f: f[3] / f[0] - 1)(t["F1_chassis_C01_C08_C12"]["c01"]["cases"]["rve96_jitter_eps1e-05"]["frequencies_hz"]), ".3f"),
        ("artIConvergedShift", lambda: 100 * (1 - xs[F1] / t["x_star_fuv_v2_history"][F1]), ".2f"),
        ("artILayerShift", lambda: 100 * (1 - t["F1_chassis_C01_C08_C12"]["c12"]["cases"]["16x32_layers3"]["f1_hz"] / xs[F1]), ".2f"),
        ("artIQsMax", lambda: max([v for a in "xz" for v in c21["quasi_static_fea_15g"][f"guided_rails|{a}"]["von_mises_max_by_region_mpa"].values()]
                                  + [c21["quasi_static_fea_15g"][f"guided_rails|{a}"][k] for a in "xz"
                                     for k in ("panel_local_rve_mpa", "panel_local_bound_kt_over_rho_mpa")]), ".2f"),
        ("artIFatSpread", lambda: (lambda d: max(d) / min(d))([t["stress_and_fatigue_x_star"][k] for k in
                                                                ("d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg")]), ".2f"),
        ("artIOpenStiffRatio", lambda: (lambda c: (c["x0"]["e_z_gpa"]["values"][2] / c["x0"]["relative_density_voxel"]["values"][2])
                                        / (c["noncrossing_h25"]["e_z_gpa"]["values"][2] / c["noncrossing_h25"]["relative_density_voxel"]["values"][2]))(
            t["F1_C03_C02_C01_rve"]["C03_convergence"]), ".1f"),
        ("artIOpenEzRatio", lambda: (lambda c: c["x0"]["e_z_gpa"]["values"][2] / c["noncrossing_h25"]["e_z_gpa"]["values"][2])(
            t["F1_C03_C02_C01_rve"]["C03_convergence"]), ".1f"),
        ("artINcGapOverT", lambda: (25.0 - 2 * x0["l_mm"] * math.sin(math.radians(x0["theta_deg"]))) / x0["t_mm"], ".1f"),
        ("artIHvSpread", lambda: 100 * max(abs(mur[f"HV{h}"]["fatigue_limit_mpa"]["100um"] / mur["HV115"]["fatigue_limit_mpa"]["100um"] - 1)
                                           for h in ("100", "125")), ".1f"),
    ]
    out = fuv_macro_values(t)
    for name, fn, fmt in spec:
        if name in out:
            raise ValueError(f"duplicate macro {name}")
        out[name] = format(float(fn()), fmt)
    return out


def render(macros: dict[str, str], commit: str) -> str:
    """LaTeX source of the macro file."""
    head = ["% Generated by scripts/export_artigo_I_artifacts.py from truth.json (FUV v2.1). Do not edit by hand.",
            f"% git commit of truth.json: {commit}"]
    return "\n".join(head + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]) + "\n"


def _n(m: dict, k: str) -> str:
    return f"\\num{{\\{k}}}" if k in m else "--"


def _wrap(caption: str, label: str, body: list[str], star: bool = False, size: str = "\\footnotesize") -> str:
    env = "table*" if star else "table"
    return "\n".join(["% Generated by scripts/export_artigo_I_artifacts.py. Do not edit by hand.",
                      f"\\begin{{{env}}}[!htbp]", "\\centering", size, f"\\caption{{{caption}}}", f"\\label{{{label}}}",
                      *body, f"\\end{{{env}}}", ""])


def tables(t: dict) -> dict[str, str]:
    """File name -> LaTeX table source (numbers as macros of artigo_I_numbers.tex)."""
    m = macro_values(t)
    out: dict[str, str] = {}

    # Homogenization: RVE refinement (C03) and void-phase sensitivity (C02)
    rows = []
    for cn, cell in (("Xz", "Reference cell $\\mathbf{x}_0$"), ("Xs", "Selected design $\\mathbf{x}^*$"),
                     ("Nc", "Open cell ($h = 25$~mm)")):
        rows.append(f"\\multicolumn{{8}}{{l}}{{\\textit{{{cell}}}}} \\\\")
        for qn, q in (("Rho", "$\\rho_\\mathrm{voxel}$"), ("Ex", "$E_x^H$ (GPa)"), ("Ez", "$E_z^H$ (GPa)"),
                      ("Gxz", "$G_{xz}^H$ (GPa)"), ("Nuzx", "$\\nu_{zx}^H$")):
            r = f"fuvRve{cn}{qn}"
            e = f"fuvEps{cn}{qn}"
            rows.append(f"\\quad {q} & {_n(m, r + 'A')} & {_n(m, r + 'B')} & {_n(m, r + 'C')} & {_n(m, r + 'X')} & "
                        f"{_n(m, e + 'B')} & {_n(m, e + 'C')} \\\\")
    out["tab_homogenization_convergence.tex"] = _wrap(
        "Periodic homogenization of the three cells. Columns 2--5: refinement of the voxel RVE (elements along the cell "
        "width, stratified voxel sampling, void ratio $\\varepsilon = 10^{-3}$) and Richardson limit (``--'': no monotone "
        "sequence, no observed order). Columns 6--7: void-phase stiffness ratio $\\varepsilon$ at 96 elements "
        "(the 96-element column is $\\varepsilon = 10^{-3}$).",
        "tab:homogenization", [
            "\\begin{tabular}{lrrrrrr}", "\\toprule",
            "Quantity & 48 & 96 & 192 & Richardson & $\\varepsilon = 10^{-4}$ & $\\varepsilon = 10^{-5}$ \\\\", "\\midrule",
            *[r.replace("\\multicolumn{8}", "\\multicolumn{7}") for r in rows], "\\bottomrule", "\\end{tabular}"], star=True)

    # C01: engineering constants of x* and the matched-density comparison
    orth = [("$E_L$, $E_T$, $E_N$ (MPa)", "fuvOrthEL", "fuvOrthET", "fuvOrthEN"),
            ("$\\nu_{LT}$, $\\nu_{LN}$, $\\nu_{TN}$", "fuvOrthNuLT", "fuvOrthNuLN", "fuvOrthNuTN"),
            ("$G_{LT}$, $G_{LN}$, $G_{TN}$ (MPa)", "fuvOrthGLT", "fuvOrthGLN", "fuvOrthGTN")]
    out["tab_elastic_constants.tex"] = _wrap(
        "Orthotropic engineering constants of the panel of $\\mathbf{x}^*$ (converged tensor: 96-element RVE, jitter, $\\varepsilon = 10^{-5}$; $L$ = panel width $x$, "
        "$T$ = through-thickness $y$, $N$ = launch axis $z$), as passed to both finite element codes, and checks of "
        "the tensor.",
        "tab:elastic", [
            "\\begin{tabular}{lrrr}", "\\toprule", "Constant & \\multicolumn{3}{c}{Value} \\\\", "\\midrule",
            *[f"{lab} & {_n(m, a)} & {_n(m, b)} & {_n(m, c)} \\\\" for lab, a, b, c in orth],
            "Smallest eigenvalue of $\\mathbb{C}^H$ (GPa) & \\multicolumn{3}{r}{" + _n(m, "fuvOrthEigMin") + "} \\\\",
            "Lempriere determinant $\\Delta$ & \\multicolumn{3}{r}{" + _n(m, "fuvOrthDelta") + "} \\\\",
            "Non-orthotropic residual (relative) & \\multicolumn{3}{r}{" + _n(m, "fuvOrthResidual") + "} \\\\",
            "\\bottomrule", "\\end{tabular}"])

    # Modal verification (12 modes) and chassis mesh convergence
    v30 = json.loads((ROOT / "data" / "processed" / "x_star_fuv_v30.json").read_text(encoding="utf-8"))  # FUV v3.0 x* run
    sk, ca = v30["fea"]["frequencies_hz"][:12], v30["code_aster_frequencies_hz"]
    modal = [f"{i + 1} & \\num{{{a:.3f}}} & \\num{{{b:.3f}}} & \\num{{{abs(a / b - 1):.1e}}} \\\\"
             for i, (a, b) in enumerate(zip(sk, ca, strict=True))]
    mesh = [f"{lab} & {_n(m, 'fuvMeshFone' + k)} & {_n(m, 'fuvMeshT' + k)} & {_n(m, 'fuvMeshSigma' + k)} \\\\"
            for lab, k in (("$8\\times16$", "A"), ("$12\\times24$", "B"), ("$16\\times32$ (nominal)", "C"), ("$24\\times48$", "D"))]
    mesh += [f"$16\\times32$, {n} layers & {_n(m, 'fuvMeshFone' + k)} & -- & -- \\\\" for n, k in (("2", "LayTwo"), ("3", "LayThree"))]
    mesh += ["\\midrule", f"Richardson limit & {_n(m, 'fuvMeshFoneX')} & {_n(m, 'fuvMeshTX')} & {_n(m, 'fuvMeshSigmaX')} \\\\",
             f"Observed order $p$ & {_n(m, 'fuvMeshFoneP')} & & \\\\", f"GCI of $24\\times48$ (\\%) & {_n(m, 'fuvMeshFoneGci')} & & \\\\"]
    out["tab_modal_aster_verification.tex"] = _wrap(
        "Verification of the chassis model of $\\mathbf{x}^*$. Left: first 12 natural frequencies (Hz) on the nominal "
        "$16\\times32$ mesh from scikit-fem and Code\\_Aster 17.4.0 (same mesh, same orthotropic constants) and their "
        "relative difference. Right: in-plane refinement of the chassis mesh (one quadratic element through the 1.6~mm "
        "wall unless stated) with the Richardson extrapolation of the three finest meshes.",
        "tab:modal", [
            "\\begin{minipage}[t]{0.46\\textwidth}\\centering", "\\begin{tabular}{rrrr}", "\\toprule",
            "Mode & scikit-fem & Code\\_Aster & Rel.\\ diff. \\\\", "\\midrule", *modal, "\\bottomrule", "\\end{tabular}",
            "\\end{minipage}\\hfill", "\\begin{minipage}[t]{0.52\\textwidth}\\centering", "\\begin{tabular}{lrrr}", "\\toprule",
            "Mesh & $f_1$ (Hz) & $T$ & $\\sigma_{3\\sigma}$ (MPa) \\\\", "\\midrule", *mesh, "\\bottomrule", "\\end{tabular}",
            "\\end{minipage}"], star=True)

    # C08 boundary conditions x axes
    bc = []
    for s, lab in (("Gd", "Guided rails (nominal)"), ("Cl", "Clamped feet")):
        for a in "XYZ":
            p = f"fuvAx{s}{a}"
            bc.append(f"{lab if a == 'X' else ''} & ${a.lower()}$ & {_n(m, p + 'Fone')} & {_n(m, f'artIEffMass{s}{a}')} & "
                      f"{_n(m, p + 'Grms')} & {_n(m, p + 'T')} & {_n(m, p + 'Sigma')} & {_n(m, p + 'D')} \\\\")
        if s == "Gd":
            bc.append("\\midrule")
    out["tab_boundary_conditions_sensitivity.tex"] = _wrap(
        "Response of $\\mathbf{x}^*$ to the qualification PSD along each axis for the two support models: first "
        "frequency, cumulative effective mass of the extracted modes along the excitation axis, payload "
        "$G_\\mathrm{rms}$, transmissibility $T = G_\\mathrm{rms,pay}/14.1$, peak $3\\sigma$ von Mises stress of the "
        "homogenized model and largest 120~s damage of the four spectral methods.",
        "tab:bc", ["\\begin{tabular}{llrrrrrr}", "\\toprule",
                   "Support & Axis & $f_1$ (Hz) & $\\sum m_\\mathrm{eff}$ (\\%) & $G_\\mathrm{rms}$ (g) & $T$ & $\\sigma_{3\\sigma}$ (MPa) & $D_{\\max}$ \\\\",
                   "\\midrule", *bc, "\\bottomrule", "\\end{tabular}"], star=True)

    # C11 + fatigue
    fat = [("Rails, homogenized ($z$)", "fuvXsSigma", "fuvXsSigmaRms", "fuvXsDdirlik", "fuvXsDtovo", "fuvXsDnarrow", "fuvXsDsteinberg"),
           ("Panel strut, RVE localization ($x$)", "fuvLocRveLatC", "artILocSigmaRmsRve", "artILocDRveDirlik", "artILocDRveTovo",
            "artILocDRveNarrow", "artILocDRveSteinberg"),
           ("Panel strut, bound $K_t\\Sigma/\\rho^*$ ($x$)", "fuvLocBoundLat", "artILocSigmaRmsBound", "artILocDBoundDirlik",
            "artILocDBoundTovo", "artILocDBoundNarrow", "artILocDBoundSteinberg")]
    out["tab_local_stress_and_fatigue.tex"] = _wrap(
        "Stress levels of $\\mathbf{x}^*$ and spectral fatigue damage for 120~s of the qualification PSD per axis "
        "(Basquin $m = \\fuvMatBasquinM$). The homogenized panel stress on the governing lateral axis is "
        "$\\Sigma_{3\\sigma} = \\SI{\\fuvLocSigmaPanelLat}{MPa}$.",
        "tab:fatigue", ["\\resizebox{\\textwidth}{!}{%", "\\begin{tabular}{lrrrrrr}", "\\toprule",
                        "Location & $\\sigma_{3\\sigma}$ (MPa) & $\\sigma_\\mathrm{rms}$ (MPa) & Dirlik & Tovo--Benasciutti & Narrow band & Steinberg \\\\",
                        "\\midrule", *[f"{r[0]} & " + " & ".join(_n(m, k) for k in r[1:]) + " \\\\" for r in fat],
                        "\\bottomrule", "\\end{tabular}}"], star=True)

    # C15 margins
    fs = t["F1_C15_margins"]["fs_sets_yield_ultimate"]
    sets = (("Pf", "nasa_std_5001b_protoflight", "NASA-STD-5001B protoflight"), ("Pt", "nasa_std_5001b_prototype", "NASA-STD-5001B prototype"),
            ("Rd", "gsfc_std_7000b_random_test_verified", "GSFC-STD-7000B random"), ("Na", "gsfc_std_7000b_analysis_only_no_test", "GSFC-STD-7000B analysis only"))
    lev = (("Rail", "Rails ($z$), \\fuvXsSigma~MPa"), ("Rve", "Strut, RVE ($x$), \\fuvLocRveLatC~MPa"),
           ("Bound", "Strut, bound ($x$), \\fuvLocBoundLat~MPa"), ("Clamp", "Clamped feet ($x$), \\fuvAxClXSigma~MPa$^\\dagger$"))
    head = " & ".join(f"\\multicolumn{{2}}{{c}}{{{lab}}}" for _, _, lab in sets)
    fsrow = " & ".join(f"{fs[k][0]:.2f} & {fs[k][1]:.2f}" for _, k, _ in sets)
    out["tab_safety_margins.tex"] = _wrap(
        "Margins of safety $MS = \\sigma_\\mathrm{allow}/(FS\\,\\sigma_{3\\sigma}) - 1$ of $\\mathbf{x}^*$ "
        "($\\sigma_y = \\fuvMatSy$~MPa, $\\sigma_u = \\fuvMatSu$~MPa) for four factor-of-safety sets; Y = yield, "
        "U = ultimate. $^\\dagger$Boundary-condition sensitivity, not a design case.",
        "tab:margins", [
            "\\resizebox{\\textwidth}{!}{%", "\\begin{tabular}{lrrrrrrrr}", "\\toprule", f"Stress level & {head} \\\\",
            "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\\cmidrule(lr){8-9}",
            f"$FS$ (Y / U) & {fsrow} \\\\", "\\midrule",
            *[f"{lab} & " + " & ".join(f"{_n(m, f'fuvMS{sn}{fn}Y')} & {_n(m, f'fuvMS{sn}{fn}U')}" for fn, _, _ in sets) + " \\\\"
              for sn, lab in lev],
            "\\bottomrule", "\\end{tabular}}"], star=True)

    # C21 memorial
    mem = [
        ("Self-support (vertical build)", "Strut axis to build plate (deg)", _n(m, "fuvOverUpright"), "$\\geq 45$"),
        ("", "Depowdering gap of the cell (mm)", _n(m, "fuvXsGap"), "open"),
        ("Quasi-static, 2.0 kg, 15 g ($z$)", "Rails / frames (MPa)", f"{_n(m, 'fuvQsRailZ')} / {_n(m, 'fuvQsFrameZ')}", f"$\\sigma_y$ = {_n(m, 'fuvMatSy')}"),
        ("", "Strut RVE / bound (MPa)", f"{_n(m, 'fuvQsStrutRveZ')} / {_n(m, 'fuvQsStrutBoundZ')}", ""),
        ("Quasi-static, 2.0 kg, 15 g ($x$)", "Rails / frames (MPa)", f"{_n(m, 'fuvQsRailLat')} / {_n(m, 'fuvQsFrameLat')}", ""),
        ("", "Strut RVE / bound (MPa)", f"{_n(m, 'fuvQsStrutRveLat')} / {_n(m, 'fuvQsStrutBoundLat')}", ""),
        ("Rail under spring preload", "Stress, 40 N / 55.6 N (MPa)", f"{_n(m, 'fuvQaRailA')} / {_n(m, 'fuvQaRailB')}", ""),
        ("", "Yield / buckling factor (40 N)", f"{_n(m, 'fuvQaSfYieldA')} / {_n(m, 'fuvQaSfRailBuckA')}", "$> 1$"),
        ("Euler buckling", "Free length of crossing strut (mm)", _n(m, "fuvFreeLength"), f"$l$ = {_n(m, 'fuvXsL')}"),
        ("", "Strut factor, $K = 1$ / $0.5$", f"{_n(m, 'fuvQaSfStrutKone')} / {_n(m, 'fuvQaSfStrutKhalf')}", "$> 1$"),
        ("", "Vertical wall factor, $K = 1$ / $0.5$", f"{_n(m, 'fuvQaSfWallKone')} / {_n(m, 'fuvQaSfWallKhalf')}", "$> 1$"),
        ("Helicoil M3 boss", "Pull-out capacity / load per boss (N)", f"{_n(m, 'fuvHeliCapacity')} / {_n(m, 'fuvHeliApplied')}", ""),
        ("", "Margin (ultimate, $FS = 1.4$)", _n(m, "artIHeliMS"), "$> 0$"),
        ("", "Thread strip / screw proof load", _n(m, "fuvHeliRatio"), "$> 1$"),
    ]
    out["tab_manufacturing_memorial.tex"] = _wrap(
        "Manufacturing and integrity checks of $\\mathbf{x}^*$ beyond random vibration (vertical L-PBF build, "
        "$z$ = growth and launch axis).",
        "tab:memorial", ["\\begin{tabular}{llrl}", "\\toprule", "Check & Quantity & Value & Limit \\\\", "\\midrule",
                         *[" & ".join(r) + " \\\\" for r in mem], "\\bottomrule", "\\end{tabular}"], star=True)
    out.update(_v3_tables(t, out))
    return out


def _v3_tables(t: dict, old: dict[str, str]) -> dict[str, str]:
    """FUV v3.0 tables (G2, G5, M1, M2, M5): the SpringerBriefs layouts with the labels this article cites.

    The earlier single-support tables stay as secondary tables in the same files (labels renamed).
    """
    from scripts.export_springer_brief_artifacts import v3_tables

    book = v3_tables(t)

    def take(name: str, label: str) -> str:
        src = book[name].replace("scripts/export_springer_brief_artifacts.py", "scripts/export_artigo_I_artifacts.py")
        return src.replace(src[src.index("\\label{"):src.index("}", src.index("\\label{")) + 1], f"\\label{{{label}}}")

    def relabel(src: str, label: str) -> str:
        i = src.index("\\label{")
        return src[:i] + f"\\label{{{label}}}" + src[src.index("}", i) + 1:]

    return {
        "tab_baselines.tex": take("tab_baselines.tex", "tab:baselines"),
        "tab_resolved_vs_homogenized.tex": take("tab_resolved_vs_homogenized.tex", "tab:resolved"),
        "tab_boundary_conditions_sensitivity.tex": take("tab_supports.tex", "tab:supports") + "\n" + old["tab_boundary_conditions_sensitivity.tex"],
        "tab_local_stress_and_fatigue.tex": take("tab_fatigue.tex", "tab:fatigue") + "\n" + relabel(old["tab_local_stress_and_fatigue.tex"], "tab:damage"),
        "tab_safety_margins.tex": take("tab_margins.tex", "tab:margins") + "\n" + relabel(old["tab_safety_margins.tex"], "tab:margins-fs"),
        "tab_manufacturing_memorial.tex": take("tab_memorial.tex", "tab:memorial") + "\n" + take("tab_wall_buckling.tex", "tab:wall-buckling"),
    }


# ----------------------------------------------------------------------------------------------- figure data
def _psd_job(key: str) -> tuple[str, dict]:
    from threadpoolctl import threadpool_limits

    from scripts.run_f1_chassis_studies import cases
    from src.analysis.chassis_fea_interface import ChassisModelConfig
    from src.analysis.scikit_fem_chassis_solver import solve_chassis

    cfg = ChassisModelConfig(**cases("c08")[key])
    with threadpool_limits(limits=1):
        r = solve_chassis(cfg)
    return key, {"freq_hz": r.stress_psd_freq_hz, "payload_g2_hz": r.payload_psd_g2_hz, "stress_vm_mpa2_hz": r.stress_psd_mpa2_hz,
                 "sigma_3sigma_vm_mpa": r.peak_3sigma_von_mises_mpa, "critical_region": r.peak_stress_region, "f1_hz": r.frequencies_hz[0]}


def psd_curves() -> dict:
    """Payload and stress PSD of x* for the cases of Fig. 4/5 (cached; three solve_chassis runs)."""
    if PSD_CACHE.exists():
        return json.loads(PSD_CACHE.read_text())
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(3) as ex:
        data = {"cases": dict(ex.map(_psd_job, PSD_CASES)),
                "source": "solve_chassis(cases('c08')[key]) of scripts/run_f1_chassis_studies.py (FUV v3.0 converged C^H)"}
    PSD_CACHE.write_text(json.dumps(data))
    return data


def bloch_bands() -> dict:
    """Bloch-FEM bands of x0 along Gamma-X-M-Gamma (same call as truth.json bloch_x0; cached)."""
    if BLOCH_CACHE.exists():
        return json.loads(BLOCH_CACHE.read_text())
    from src.analysis.bloch_floquet import BlochFloquetAnalyzer

    res = BlochFloquetAnalyzer().compute_dispersion_relation(65.75, 0.613, 10.42, 14.85, num_k_samples=30, mesh_subdivisions=128)
    data = {"k": list(res.wave_vectors_k), "bands_hz": [list(b) for b in res.dispersion_bands_hz], "labels": res.k_path_labels}
    BLOCH_CACHE.write_text(json.dumps(data))
    return data


# ----------------------------------------------------------------------------------------------- figures
def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 8, "xtick.labelsize": 8,
                         "ytick.labelsize": 8, "pdf.fonttype": 42, "font.family": "serif"})
    return plt


def _cell_image(ax, theta: float, t: float, ln: float, h: float, nx: float = 2.0, nz: float = 1.5, res: int = 500) -> None:
    from src.analysis.bloch_floquet import reentrant_wall_indicator

    lc = ln * math.cos(math.radians(theta))
    s, z = np.meshgrid(np.linspace(-0.5 * lc, (nx * 2 - 0.5) * lc, res), np.linspace(-0.3 * h, nz * h, res))
    ax.imshow(reentrant_wall_indicator(s, z, theta, t, ln, h), origin="lower", extent=(s.min(), s.max(), z.min(), z.max()),
              cmap="Greys", vmin=0, vmax=1.5, interpolation="nearest")
    ax.set_aspect("equal")


def _save(fig, path: Path, frac: float, width_in: float) -> None:
    from scripts.export_springer_brief_artifacts import _save as save_checked

    save_checked(fig, path, frac, width_in)


def fig1_multiscale(path: Path, t: dict) -> None:
    """(a) dimensioned cell of x*, (b) 3D RVE, (c) side panel, (d) 1U chassis on the deployer rails."""
    plt = _plt()
    from src.analysis.bloch_floquet import reentrant_wall_indicator
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    xs = t["x_star"]
    th, tt, ln, hh = xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"]
    lc, ls = ln * math.cos(math.radians(th)), ln * math.sin(math.radians(th))
    cfg = ChassisModelConfig()
    fig = plt.figure(figsize=(ELS_TEXTWIDTH_IN, 3.0))
    a = fig.add_axes((0.0, 0.06, 0.22, 0.82))
    _cell_image(a, th, tt, ln, hh, nx=1.0, nz=1.25)
    kw = {"arrowstyle": "<->", "lw": 0.8, "shrinkA": 0, "shrinkB": 0}
    a.annotate("", xy=(-0.3 * lc, hh), xytext=(-0.3 * lc, 0), arrowprops={**kw, "color": "C3"})
    a.text(-0.36 * lc, 0.5 * hh, "$h$", color="C3", ha="right", va="center")
    a.annotate("", xy=(lc, ls), xytext=(0, 0), arrowprops={**kw, "color": "C0"})
    a.text(0.62 * lc, 0.35 * ls, "$l$", color="C0", ha="left", va="top")
    a.plot([0, 0.5 * lc], [0, 0], color="C2", lw=0.8)
    arc = np.linspace(0, math.radians(th), 20)
    a.plot(0.32 * lc * np.cos(arc), 0.32 * lc * np.sin(arc), color="C2", lw=0.8)
    a.text(0.36 * lc, 0.02 * hh, r"$\theta$", color="C2", va="bottom")
    a.annotate("$t$", xy=(0, 0.7 * hh), xytext=(0.35 * lc, 0.95 * hh), color="C4", arrowprops={"arrowstyle": "->", "color": "C4", "lw": 0.7})
    a.annotate("", xy=(1.3 * lc, 1.15 * hh), xytext=(1.3 * lc, 0.55 * hh), arrowprops={"arrowstyle": "-|>", "color": "k", "lw": 1.0})
    a.text(1.22 * lc, 0.85 * hh, "build /\nlaunch $z$", ha="right", va="center", fontsize=8)
    a.set_axis_off()
    a.set_title("(a) cell", fontsize=8, loc="left")
    # (b) RVE: wall pattern extruded through the panel wall (voxels)
    b = fig.add_axes((0.22, 0.04, 0.22, 0.84), projection="3d")
    nx_, ny_, nz_ = 36, 4, 40
    w_cell, h_cell = 2 * lc, 2 * (hh - ls)
    xg, zg = np.meshgrid((np.arange(nx_) + 0.5) / nx_ * w_cell, (np.arange(nz_) + 0.5) / nz_ * h_cell, indexing="ij")
    vox = np.repeat(reentrant_wall_indicator(xg, zg, th, tt, ln, hh)[:, None, :], ny_, axis=1)
    b.voxels(vox, facecolors="0.6", edgecolor="none")
    b.set_box_aspect((w_cell, 1.6 * 3, h_cell))
    b.set_axis_off()
    b.view_init(elev=15, azim=-60)
    b.set_title("(b) periodic RVE", fontsize=8, loc="left")
    # (c) panel
    c = fig.add_axes((0.52, 0.14, 0.15, 0.74))
    pw, ph = cfg.width_mm - 2 * cfg.rail_side_mm, cfg.height_mm - 2 * cfg.frame_height_mm
    s, z = np.meshgrid(np.linspace(0, pw, 500), np.linspace(0, ph, 640))
    s, z = np.mod(s, 2 * lc), np.mod(z, 2 * (hh - ls))  # the indicator tiles only a few cells around the origin
    c.imshow(reentrant_wall_indicator(s, z, th, tt, ln, hh), origin="lower", extent=(0, pw, 0, ph), cmap="Greys", vmin=0, vmax=1.5)
    c.add_patch(plt.Rectangle((0, 0), pw, ph, fill=False, lw=0.8))
    c.set_xlabel("$x$ (mm)")
    c.set_ylabel("$z$ (mm)", labelpad=1)
    c.set_title("(c) side panel", fontsize=8, loc="left")
    # (d) chassis with the four rails guided by the deployer
    d = fig.add_axes((0.70, 0.0, 0.30, 0.88), projection="3d")
    w, hz, r = cfg.width_mm, cfg.height_mm, cfg.rail_side_mm
    for cx in (0.0, w - r):
        for cy in (0.0, w - r):
            for (x0, x1, y0, y1) in ((cx, cx, cy, cy + r), (cx + r, cx + r, cy, cy + r), (cx, cx + r, cy, cy), (cx, cx + r, cy + r, cy + r)):
                d.plot_surface(np.array([[x0, x1], [x0, x1]]), np.array([[y0, y1], [y0, y1]]), np.array([[0, 0], [hz, hz]]), color="0.45")
            gx, gy = cx + (-2 if cx == 0 else r + 2), cy + (-2 if cy == 0 else r + 2)  # deployer guide angle (schematic)
            d.plot([gx, gx], [gy, gy], [-10, hz + 10], color="C3", lw=1.6)
    for y0 in (0.0, w):
        d.plot_surface(np.array([[r, w - r], [r, w - r]]), np.full((2, 2), y0), np.array([[0, 0], [hz, hz]]), color="C0", alpha=0.3)
    for x0 in (0.0, w):
        d.plot_surface(np.full((2, 2), x0), np.array([[r, w - r], [r, w - r]]), np.array([[0, 0], [hz, hz]]), color="C0", alpha=0.15)
    xx, yy = np.meshgrid([20, 80], [20, 80])
    for zz in (hz / 2 - 20, hz / 2 + 20):
        d.plot_surface(xx, yy, np.full_like(xx, zz, dtype=float), color="C1", alpha=0.5)
    d.set_box_aspect((w, w, hz))
    d.set_axis_off()
    d.view_init(elev=16, azim=-55)
    d.set_title("(d) 1U chassis;\nred: deployer guides", fontsize=8, loc="left")
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def fig2_crossing(path: Path, t: dict) -> None:
    """(a-c) open, boundary and crossing cells; (d) DoE in the (theta, h/l) plane with both crossing boundaries."""
    plt = _plt()
    x0, xs = t["reference_cell_x0"], t["x_star"]
    cells = [(x0["theta_deg"], x0["t_mm"], x0["l_mm"], 25.0, "(a) open cell"),
             (xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"], r"(b) $\mathbf{x}^*$"),
             (x0["theta_deg"], x0["t_mm"], x0["l_mm"], x0["h_mm"], r"(c) $\mathbf{x}_0$")]
    fig = plt.figure(figsize=(ELS_TEXTWIDTH_IN, 3.6))
    for i, (th, tt, ln, hh, lab) in enumerate(cells):
        ax = fig.add_axes((0.005 + 0.165 * i, 0.03, 0.14, 0.82))
        _cell_image(ax, th, tt, ln, hh, nx=1.0, nz=1.6, res=420)
        lc = ln * math.cos(math.radians(th))
        ax.axvline(lc, color="C3", lw=0.6, ls=":")
        ax.set_axis_off()
        ax.set_title(lab + f"\n$h/l$ = {hh / ln:.2f}", fontsize=8, loc="left")
    ax = fig.add_axes((0.58, 0.40, 0.41, 0.55))
    d = pd.read_csv(DOE)
    mid, fin = _doe_clearance()
    hl = d["height_h"] / d["length_l"]
    for sel, mk, lab in ((fin >= 0, "o", "open (clearance $\\geq 0$)"), ((fin < 0) & (mid >= 0), "s", "closed by wall thickness only"),
                         (mid < 0, "x", "crossing at mid-line")):
        ax.scatter(d["theta_deg"][sel], hl[sel], s=9, marker=mk, lw=0.7, alpha=0.7, label=lab)
    th = np.linspace(40, 85, 200)
    ax.plot(th, 2 * np.sin(np.radians(th)), "k-", lw=1.1, label=r"$h/l = 2\sin\theta$")
    tl = xs["thickness_t"] / xs["length_l"]
    ax.plot(th, 2 * np.sin(np.radians(th)) + tl, "k--", lw=1.0, label=rf"$h/l = 2\sin\theta + t/l$ ($t/l$ = {tl:.3f})")
    ax.axvline(45.0, color="0.5", lw=0.8, ls=":")
    ax.text(45.6, 4.3, "self-support limit", fontsize=8, color="0.4")
    for (tt_, hl_), mk, lab in (((x0["theta_deg"], x0["h_over_l"]), "D", r"$\mathbf{x}_0$"),
                                ((xs["theta_deg"], xs["height_h"] / xs["length_l"]), "*", r"$\mathbf{x}^*$"),
                                ((x0["theta_deg"], 25.0 / x0["l_mm"]), "^", "open cell")):
        ax.plot(tt_, hl_, mk, color="C3", ms=8 if mk == "*" else 5, mec="k", mew=0.5)
        ax.annotate(lab, (tt_, hl_), xytext=(4, 3), textcoords="offset points", fontsize=8)
    ax.set(xlabel=r"$\theta$ (deg)", ylabel=r"$h/l$", xlim=(42, 82))
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(-0.22, -0.2), ncol=1, borderaxespad=0)
    ax.set_title("(d)", fontsize=8, loc="left")
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def fig3_bloch(path: Path) -> None:
    """Bloch-FEM bands of x0 with the launch random-vibration and shock bands."""
    plt = _plt()
    bl = bloch_bands()
    k = np.asarray(bl["k"])
    fig, ax = plt.subplots(figsize=(0.62 * ELS_TEXTWIDTH_IN, 3.6), constrained_layout=True)
    for i, b in enumerate(bl["bands_hz"]):
        bb = np.asarray(b) / 1e3
        ax.plot(k[bb > 0.05], bb[bb > 0.05], color="C0" if i < 3 else "C1", lw=1.1,
                label=("acoustic branches" if i == 0 else "optical branches" if i == 3 else None))
    ax.axhspan(0.02, 2.0, facecolor="C3", edgecolor="C3", alpha=0.35, hatch="///", label="random vibration, 20–2000 Hz")  # hatch: colour-blind safe
    ax.axhspan(0.1, 10.0, color="0.6", alpha=0.25, label="shock response spectrum, 0.1–10 kHz")
    ax.set_xticks(range(len(bl["labels"])), [r"$\Gamma$" if s in ("G", "Gamma", "Γ") else s for s in bl["labels"]])
    for x in range(1, len(bl["labels"]) - 1):
        ax.axvline(x, color="0.7", lw=0.6)
    ax.set(yscale="log", ylim=(0.01, 400), xlim=(0, len(bl["labels"]) - 1), xlabel="Reduced wave vector", ylabel="Frequency (kHz)")
    # legend below the axes: inside, it covered the shaded launch bands
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=1)
    _save(fig, path, 0.62, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def fig4_dynamics(path: Path) -> None:
    """(a) base and payload acceleration PSD; (b) payload transmissibility |T(f)| for the three cases."""
    plt = _plt()
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

    c = psd_curves()["cases"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(ELS_TEXTWIDTH_IN, 3.8), constrained_layout=True)
    f = np.asarray(c["guided_rails_z"]["freq_hz"])
    base = np.asarray(evaluate_nasa_gevs_psd(f), dtype=float)
    a.loglog(f, base, "k-", lw=1.6, label="base (qualification PSD)")
    labels = {"guided_rails_z": "guided rails, axial $z$", "guided_rails_x": "guided rails, lateral $x$",
              "clamped_feet_x": "clamped feet, lateral $x$"}
    for (key, lab), ls in zip(labels.items(), ("-", "--", "-."), strict=True):
        p = np.asarray(c[key]["payload_g2_hz"])
        g = math.sqrt(np.trapezoid(p, f))
        a.loglog(f, p, ls, lw=1.1, label=f"payload, {lab} ({g:.1f} g rms)")
        b.loglog(f, np.sqrt(p / base), ls, lw=1.1, label=lab)
    a.set(xlabel="Frequency (Hz)", ylabel=r"Acceleration PSD (g$^2$/Hz)", xlim=(20, 2000))
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    a.set_title("(a)", fontsize=8, loc="left")
    b.axhline(1.0, color="0.5", lw=0.7)
    b.set(xlabel="Frequency (Hz)", ylabel=r"Payload transmissibility $|T(f)|$", xlim=(20, 2000))
    b.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    b.set_title("(b)", fontsize=8, loc="left")
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def fig5_fatigue(path: Path, t: dict) -> None:
    """(a) von Mises stress PSD of the critical elements; (b) Murakami fatigue limit vs defect size and stress levels."""
    plt = _plt()
    from src.analysis.spectral_fatigue_flife import murakami_fatigue_limit_mpa

    c = psd_curves()["cases"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(ELS_TEXTWIDTH_IN, 3.8), constrained_layout=True)
    for key, lab, ls in (("guided_rails_z", "rails, axial $z$", "-"), ("guided_rails_x", "frames, lateral $x$", "--")):
        a.loglog(c[key]["freq_hz"], c[key]["stress_vm_mpa2_hz"], ls, lw=1.1, label=f"{lab} ($3\\sigma$ = {c[key]['sigma_3sigma_vm_mpa']:.2f} MPa)")
    a.set(xlabel="Frequency (Hz)", ylabel=r"von Mises stress PSD (MPa$^2$/Hz)", xlim=(20, 2000))
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    a.set_title("(a)", fontsize=8, loc="left")
    sa = np.geomspace(10, 500, 200)
    for hv, ls in zip(t["stress_and_fatigue_x_star"]["murakami"]["hv_assumed"], (":", "-", "--"), strict=True):
        b.semilogx(sa, murakami_fatigue_limit_mpa(sa, hv), ls, color="C0", lw=1.1, label=f"$\\sigma_w$, {hv:.0f} HV")
    c11 = t["F1_C11_local_stress"]["cases"]["guided_rails|payload_1p0kg|x"]  # design case: guided rails, 1.0 kg
    for v, lab, col, ls in ((c11["bound_kt_over_rho_sigma_3sigma_mpa"], r"strut bound $K_t\Sigma/\rho^*$ ($3\sigma$)", "C3", "-."),
                            (c11["rve_localization"]["192"]["local_sigma_3sigma_mpa"], r"strut RVE localization ($3\sigma$)", "C1", (0, (6, 2))),
                            (t["x_star"]["peak_3sigma_stress_mpa"], r"rails, homogenized ($3\sigma$)", "C2", (0, (1, 3)))):  # distinct dashes: colour alone fails under CVD
        b.axhline(v, color=col, lw=1.2, ls=ls, label=f"{lab}: {v:.2f} MPa")
    b.set(xlabel=r"Defect size $\sqrt{\mathrm{area}}$ ($\mu$m)", ylabel="Stress amplitude (MPa)", yscale="log", ylim=(1, 400))
    b.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    b.set_title("(b)", fontsize=8, loc="left")
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def _truth() -> dict:
    return json.loads((ROOT / "truth.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    truth = _truth()
    for d in (OUT_DIR, SUBMISSION_DIR):
        (d / "artigo_I_numbers.tex").write_text(render(macro_values(truth), truth["git_commit"]), encoding="utf-8")
    for name, src in tables(truth).items():
        (OUT_DIR / name).write_text(src, encoding="utf-8")
    figs = OUT_DIR / "figures"
    figs.mkdir(exist_ok=True)
    fig1_multiscale(figs / "fig1_multiscale.pdf", truth)
    fig2_crossing(figs / "fig2_crossing.pdf", truth)
    fig3_bloch(figs / "fig3_bloch_dispersion.pdf")
    fig4_dynamics(figs / "fig4_random_vibration.pdf")
    fig5_fatigue(figs / "fig5_fatigue_murakami.pdf", truth)
    from scripts.build_ast_submission_tables import main as rebuild_submission_tables

    rebuild_submission_tables()  # tab_fatigue and tab_manufacturing_memorial of submission_ast follow the exporter (they depend on sigma_u)
    for n, name in enumerate(("fig1_multiscale", "fig2_crossing", "fig3_bloch_dispersion", "fig4_random_vibration", "fig5_fatigue_murakami"), 1):
        shutil.copy(figs / f"{name}.pdf", SUBMISSION_DIR / f"Figure_{n}.pdf")  # the submission PDF reads Figure_N.pdf
    logger.info("Wrote Artigo I macros, %d tables and 5 figures to %s", len(tables(truth)), OUT_DIR)
