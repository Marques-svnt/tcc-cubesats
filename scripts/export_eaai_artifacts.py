"""F3.1: numbers, tables and the anytime-HV figure of the EAAI paper (Artigo 3), from code artifacts only.

Macros: every FUV v2.1 macro of scripts/export_fuv_macros.py (prefix ``fuv``) plus the F3 numbers
(prefix ``eaai``), all read from truth.json. Tables: C16 ablation, C17 benchmark and tests, C18 routes.
Figure: anytime normalized HV (C17 means over 30 seeds; C18 qLogNEHVI on the FEA) from the artifacts.
Rerun after build_truth_json; tests/test_eaai_artifacts.py fails if the .tex files are stale.

Outputs (Entregas-finais/02-Artigos-Cientificos/03-Engineering-Applications-of-AI-Elsevier/):
    eaai-numbers.tex, tab_c16_ablation.tex, tab_c17_benchmark.tex, tab_c17_tests.tex, tab_c18_routes.tex,
    figures/anytime_hypervolume.pdf
"""

import json
import logging
import shutil
from collections.abc import Callable
from pathlib import Path

import scipy.constants

from scripts.export_fuv_macros import macro_values as fuv_macro_values

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "Entregas-finais" / "02-Artigos-Cientificos" / "03-Engineering-Applications-of-AI-Elsevier"
PROD = "resnet_ga0.0075_mono0.1"
LABELS = {  # variant -> (model, effective lambda_GA, lambda_mono, regime feature)
    "resnet_ga0_mono0": ("PG-ResNet", "0", "0", ""), "resnet_ga0_mono0.1": ("PG-ResNet", "0", "0.1", ""),
    "resnet_ga0.0075_mono0": ("PG-ResNet", "0.0075", "0", ""), PROD: ("PG-ResNet (production)", "0.0075", "0.1", ""),
    "resnet_ga0.15_mono0": ("PG-ResNet", "0.15", "0", ""), "resnet_ga0.15_mono0.1": ("PG-ResNet", "0.15", "0.1", ""),
    "resnet_ga0_mono0_regime": ("PG-ResNet", "0", "0", "yes"), "resnet_ga0.0075_mono0.1_regime": ("PG-ResNet", "0.0075", "0.1", "yes"),
    "mlp_ga0_mono0": ("MLP", "0", "0", ""), "gp": ("GP (Mat\\'ern, ARD)", "--", "--", ""),
    "rf": ("Random forest", "--", "--", ""), "prs": ("Polynomial RS", "--", "--", ""),
}
CAMEL = {"NSGA-II": "NsgaTwo", "NSGA-III": "NsgaThree", "MOEA/D": "Moead", "qLogNEHVI": "Qlog"}
ROUTE = {"qlognehvi_on_fea": "Bo", "surrogate_nsga2_same_cost": "Sur", "full_doe_230_plus_x_star": "Doe"}
F1 = "first_natural_freq_hz"
ELS_TEXTWIDTH_IN = 468.0 / 72.27  # elsarticle preprint 3p text width
BASE = "fuv_v30_converged_c_h"  # x* FEA on the DoE base (F7-T01 converged C^H)


def _variant_macros(c16: dict) -> list[tuple[str, Callable[[], float], str]]:
    v = c16["variants"]

    def bias(k: str) -> float:
        return 100 * v[k]["x_star_bias"][BASE][F1]

    def own(k: str) -> float:
        return 100 * v[k]["own_optimum"]["bias"][F1]

    mono = [k for k in LABELS if LABELS[k][2] == "0.1"]
    nomono = [k for k in LABELS if LABELS[k][2] == "0" and k.startswith("resnet")]
    nets = [k for k in LABELS if k.startswith(("resnet", "mlp"))]
    spec: list[tuple[str, Callable[[], float], str]] = [
        ("eaaiMonoBiasMin", lambda: min(bias(k) for k in mono), ".1f"), ("eaaiMonoBiasMax", lambda: max(bias(k) for k in mono), ".1f"),
        ("eaaiMonoOwnMin", lambda: min(own(k) for k in mono), ".1f"), ("eaaiMonoOwnMax", lambda: max(own(k) for k in mono), ".1f"),
        ("eaaiNoMonoBiasMin", lambda: min(bias(k) for k in nomono), ".1f"), ("eaaiNoMonoBiasMax", lambda: max(bias(k) for k in nomono), ".1f"),
        ("eaaiNoMonoOwnMin", lambda: min(own(k) for k in nomono), ".1f"), ("eaaiNoMonoOwnMax", lambda: max(own(k) for k in nomono), ".1f"),
        ("eaaiNetCovTwoMin", lambda: min(v[k]["external_coverage_2sigma"][F1] for k in nets), ".2f"),
        ("eaaiNetCovTwoMax", lambda: max(v[k]["external_coverage_2sigma"][F1] for k in nets), ".2f"),
        ("eaaiOwnThetaMin", lambda: min(v[k]["own_optimum"]["x"]["theta_deg"] for k in LABELS), ".1f"),
        ("eaaiOwnThetaMax", lambda: max(v[k]["own_optimum"]["x"]["theta_deg"] for k in LABELS), ".1f"),
        ("eaaiOwnFoneMin", lambda: min(v[k]["own_optimum"]["fea_16x32_converged_c_h"][F1] for k in LABELS), ".0f"),
        ("eaaiOwnFoneMax", lambda: max(v[k]["own_optimum"]["fea_16x32_converged_c_h"][F1] for k in LABELS), ".0f"),
        ("eaaiOwnMassBiasMaxAbs", lambda: 100 * max(abs(v[k]["own_optimum"]["mass_bias"]) for k in LABELS), ".1e"),
        ("eaaiProdMemberFoneMin", lambda: v[PROD]["x_star_member_f1_range_hz"][0], ".0f"),
        ("eaaiProdMemberFoneMax", lambda: v[PROD]["x_star_member_f1_range_hz"][1], ".0f"),
    ]
    for k, name in ((PROD, "Prod"), ("resnet_ga0_mono0", "NoPrior"), ("resnet_ga0_mono0_regime", "Regime"),
                    ("resnet_ga0.0075_mono0.1_regime", "ProdRegime"), ("mlp_ga0_mono0", "Mlp"), ("gp", "Gp"), ("rf", "Rf"), ("prs", "Prs")):
        r = v[k]
        spec += [
            (f"eaai{name}TestRtwo", lambda r=r: r["test_per_seed"]["r2_f1"]["mean"], ".3f"),
            (f"eaai{name}TestRtwoSd", lambda r=r: r["test_per_seed"]["r2_f1"]["std"], ".3f"),
            (f"eaai{name}TestRtwoSigma", lambda r=r: r["test_per_seed"]["r2_stress"]["mean"], ".3f"),
            (f"eaai{name}ExtRtwo", lambda r=r: r["external_ensemble"]["r2_f1"], ".3f"),
            (f"eaai{name}CovOne", lambda r=r: r["external_coverage_1sigma"][F1], ".2f"),
            (f"eaai{name}CovTwo", lambda r=r: r["external_coverage_2sigma"][F1], ".2f"),
            (f"eaai{name}XsPred", lambda r=r: r["x_star_prediction"][F1], ".1f"),
            (f"eaai{name}XsSd", lambda r=r: r["x_star_ensemble_std"][F1], ".1f"),
            (f"eaai{name}XsBias", lambda r=r: 100 * r["x_star_bias"][BASE][F1], ".2f"),
            (f"eaai{name}XsBiasVtwoone", lambda r=r: 100 * r["x_star_bias"]["history_fuv_v21_rve192_eps1e-3"][F1], ".2f"),
            (f"eaai{name}OwnTheta", lambda r=r: r["own_optimum"]["x"]["theta_deg"], ".2f"),
            (f"eaai{name}OwnBias", lambda r=r: 100 * r["own_optimum"]["bias"][F1], ".2f"),
        ]
    cov = c16["doe_coverage"]
    spec += [("eaaiDoeThetaLow", lambda: cov["n_theta_45_52"], ".0f"),
             ("eaaiDoeThetaLowPct", lambda: 100 * cov["n_theta_45_52"] / cov["n_total"], ".1f"),
             ("eaaiDoeThetaLowUniformPct", lambda: 100 * cov["uniform_expected_fraction_theta_45_52"], ".0f"),
             ("eaaiDoeNearRegime", lambda: cov["n_regime_margin_abs_lt_0.05"], ".0f"),
             ("eaaiDoeCrossing", lambda: cov["n_crossing_regime_feature_lt_0"], ".0f"),
             ("eaaiXsRegime", lambda: cov["x_star_regime_feature"], ".4f"),
             ("eaaiDoeRhoMax", lambda: cov["rho_star_max"], ".2f"), ("eaaiDoeRhoAboveOne", lambda: cov["n_rho_star_above_1"], ".0f"),
             ("eaaiDoePairsDecreasing", lambda: 100 * cov["fraction_pairs_f1_decreasing_with_rho"], ".0f"),
             ("eaaiDoeStepsPenalized", lambda: 100 * cov["fraction_sorted_steps_penalized"], ".0f"),
             ("eaaiDoeSortedSteps", lambda: cov["n_sorted_steps"], ".0f")]
    return spec


def macro_values(t: dict) -> dict[str, str]:
    """Macro name -> formatted number (FUV v2.1 macros + F3 macros)."""
    c16, c17, c18 = t["F3_C16_surrogate_ablation"], t["F3_C17_benchmark"], t["F3_C18_fea_bo"]
    hist, base = t["x_star_fuv_v2_history"], t["x_star"]
    summ = {r["algorithm"]: r for r in c17["summary"]}
    tests = {(str(r["budget"]), r["comparison"]): r for r in c17["tests"]}
    bo_any = c18["bo_anytime_hv_norm"]
    hv_doe = c18["full_doe_230_plus_x_star"]["hv_norm"]
    spec: list[tuple[str, Callable[[], float], str]] = [
        # x* on the production C^H (the base of the DoE and of the bias)
        # yield strength (EOS data sheet), its allowable with the protoflight factor of safety, and 14.1 g_rms (GEVS level) in SI
        ("eaaiMatSy", lambda: t["material"]["yield_mpa"], ".0f"),
        ("eaaiAllow", lambda: t["material"]["yield_mpa"] / t["F1_C15_margins"]["fs_sets_yield_ultimate"]["nasa_std_5001b_protoflight"][0], ".0f"),
        ("eaaiGrmsBaseSI", lambda: 14.1 * scipy.constants.g, ".0f"),
        ("eaaiXsProdFone", lambda: base[F1], ".2f"), ("eaaiXsProdAster", lambda: base["code_aster_f1_hz"], ".2f"),
        ("eaaiXsProdMass", lambda: base["m_structural_kg"], ".4f"), ("eaaiXsProdT", lambda: base["transmissibility_ratio"], ".4f"),
        ("eaaiXsProdSigma", lambda: base["peak_3sigma_stress_mpa"], ".3f"), ("eaaiXsProdGrms", lambda: base["payload_grms"], ".2f"),
        ("eaaiExtN", lambda: c16["n_external"], ".0f"),
        ("eaaiRhoOver", lambda: 100 * (hist["relative_density_voxel"] / t["x_star"]["relative_density_voxel"] - 1), ".1f"),
        *_variant_macros(c16),
        # C17
        ("eaaiRefMass", lambda: c17["reference_point"][0], ".2f"), ("eaaiRefT", lambda: c17["reference_point"][1], ".2f"),
        ("eaaiRefFone", lambda: -c17["reference_point"][2], ".0f"), ("eaaiRefFront", lambda: c17["reference_front_size"], ".0f"),
        ("eaaiBenchRuns", lambda: summ["NSGA-II"]["n_runs"], ".0f"),
    ]
    for a, n in CAMEL.items():
        spec += [(f"eaai{n}HvHundred", lambda a=a: summ[a]["hv_norm_at_100_mean"], ".3f"),
                 (f"eaai{n}HvHundredSd", lambda a=a: summ[a]["hv_norm_at_100_std"], ".3f"),
                 (f"eaai{n}Hv", lambda a=a: summ[a]["hv_norm_final_mean"], ".3f"),
                 (f"eaai{n}HvSd", lambda a=a: summ[a]["hv_norm_final_std"], ".3f"),
                 (f"eaai{n}Evals", lambda a=a: summ[a]["n_evaluations"], ".0f")]
    for key, n in ((("100", "NSGA-II vs qLogNEHVI"), "QlogHundred"), (("1000", "NSGA-II vs NSGA-III"), "ThreeThousand"),
                   (("1000", "NSGA-II vs MOEA/D"), "MoeadThousand"), (("NSGA-II 1000 vs qLogNEHVI 100", "NSGA-II vs qLogNEHVI"), "QlogTenfold")):
        spec += [(f"eaaiTest{n}Holm", lambda key=key: tests[key]["holm_p"], ".1e"),
                 (f"eaaiTest{n}A", lambda key=key: tests[key]["a12_nsga2_better"], ".3f")]
    # NSGA-II budget at which its mean anytime HV first reaches the qLogNEHVI value at 100 evaluations
    nsga_any = c17["anytime_hv_norm"]["NSGA-II"]
    spec.append(("eaaiNsgaMatchesQlog", lambda: next(b for b, h in zip(nsga_any["budgets"], nsga_any["mean"], strict=True)
                                                     if h >= summ["qLogNEHVI"]["hv_norm_final_mean"]), ".0f"))
    doe = c18["full_doe_230_plus_x_star"]
    spec += [("eaaiRouteDoeHv", lambda: doe["hv_norm"], ".3f"), ("eaaiRouteDoeFea", lambda: doe["n_fea"], ".0f"),
             ("eaaiRouteDoeFeasible", lambda: doe["n_feasible"], ".0f"), ("eaaiRouteDoeNd", lambda: doe["n_nondominated"], ".0f"),
             ("eaaiCeightSeeds", lambda: c18["n_seeds"], ".0f")]
    for route, n in ((r, n) for r, n in ROUTE.items() if r != "full_doe_230_plus_x_star"):
        runs, hv = c18["routes_per_seed"][route], c18["hv_norm"][route]
        spec += [(f"eaaiRoute{n}Hv", lambda hv=hv: hv["mean"], ".3f"), (f"eaaiRoute{n}HvSd", lambda hv=hv: hv["std"], ".3f"),
                 (f"eaaiRoute{n}Fea", lambda runs=runs: runs[0]["n_fea"], ".0f"),
                 (f"eaaiRoute{n}Feasible", lambda runs=runs: sum(r["n_feasible"] for r in runs) / len(runs), ".1f"),
                 (f"eaaiRoute{n}Nd", lambda runs=runs: sum(r["n_nondominated"] for r in runs) / len(runs), ".1f")]
    pb = c18["paired_bo_minus_surrogate"]
    first_match = next((n for n, h in zip(bo_any["n_fea"], bo_any["mean"], strict=True) if h >= hv_doe), float("nan"))
    spec += [
        ("eaaiPairWilcoxonP", lambda: pb["wilcoxon_p"], ".3f"), ("eaaiPairDiff", lambda: pb["mean"], ".3f"), ("eaaiPairDiffSd", lambda: pb["std"], ".3f"),
        ("eaaiPairBoBetter", lambda: pb["n_bo_better"], ".0f"),
        ("eaaiBoMatchesDoe", lambda: first_match, ".0f"), ("eaaiBoMatchesDoePct", lambda: 100 * first_match / doe["n_fea"], ".0f"),
        ("eaaiBoHvTwentyfour", lambda: bo_any["mean"][bo_any["n_fea"].index(24)], ".3f"),
        ("eaaiBoInit", lambda: c18["settings"]["bo"]["init_sobol"], ".0f"),
        ("eaaiBoIters", lambda: c18["settings"]["bo"]["iterations"], ".0f"),
        ("eaaiBoQ", lambda: c18["settings"]["bo"]["q"], ".0f"),
        ("eaaiSurDoeRows", lambda: c18["settings"]["surrogate"]["doe_rows"], ".0f"),
        ("eaaiSurFront", lambda: c18["settings"]["surrogate"]["front_validations"], ".0f"),
        ("eaaiSurFrontBiasMin", lambda: 100 * c18["surrogate_front_f1_bias"]["min"], ".1f"),
        ("eaaiSurFrontBiasMax", lambda: 100 * c18["surrogate_front_f1_bias"]["max"], ".1f"),
        ("eaaiSurFrontBiasMean", lambda: 100 * c18["surrogate_front_f1_bias"]["mean"], ".1f"),
    ]
    tol, rep = t["F3_tolerance_sensitivity"]["summary"], t["F3_C16_replicates"]
    spec += [(f"eaaiTol{n}", (lambda k=k, sc=sc: tol[k] * sc), fmt) for n, k, sc, fmt in (
        ("N", "n_designs", 1, ".0f"), ("FoneNom", "f1_nominal_hz", 1, ".1f"), ("FoneMin", "f1_min_hz", 1, ".1f"),
        ("FoneMax", "f1_max_hz", 1, ".1f"), ("FoneChangeMin", "f1_rel_change_min", 100, ".1f"),
        ("FoneChangeMax", "f1_rel_change_max", 100, ".1f"), ("TMin", "t_min", 1, ".4f"), ("TMax", "t_max", 1, ".4f"),
        ("MassMin", "mass_min_kg", 1, ".4f"), ("MassMax", "mass_max_kg", 1, ".4f"), ("MsMin", "ms_yield_min", 1, ".1f"),
        ("MarginMin", "crossing_margin_min", 1, ".4f"), ("MarginMax", "crossing_margin_max", 1, ".4f"),
        ("NonCrossing", "n_non_crossing", 1, ".0f"), ("SlopeTheta", "df1_dtheta_hz_per_deg", 1, ".1f"),
        ("SlopeT", "df1_dt_hz_per_mm", 1, ".0f"), ("SlopeL", "df1_dl_hz_per_mm", 1, ".0f"), ("SlopeH", "df1_dh_hz_per_mm", 1, ".0f"))]
    spec += [("eaaiTolFoneAbsMax", lambda: 100 * max(abs(tol["f1_rel_change_min"]), abs(tol["f1_rel_change_max"])), ".1f"),
             ("eaaiTolTRangePct", lambda: 100 * (tol["t_max"] / tol["t_min"] - 1), ".2f")]
    for v, n in (("resnet_ga0_mono0", "Plain"), ("resnet_ga0_mono0.1", "Mono"), ("resnet_ga0.0075_mono0", "Ga"),
                 ("resnet_ga0.0075_mono0.1", "Prod")):
        r = rep["variants"][v]
        for q, key in (("EnsBias", "ensemble_bias_pct"), ("MemBias", "member_bias_pct_descriptive")):
            spec += [(f"eaaiRep{n}{q}", (lambda r=r, key=key: r[key]["mean"]), ".2f"),
                     (f"eaaiRep{n}{q}Lo", (lambda r=r, key=key: r[key]["ci95_low"]), ".2f"),
                     (f"eaaiRep{n}{q}Hi", (lambda r=r, key=key: r[key]["ci95_high"]), ".2f")]
        spec.append((f"eaaiRep{n}TestRtwo", (lambda r=r: r["test_r2_f1"]["mean"]), ".3f"))
    for pair, n in (("resnet_ga0_mono0.1_vs_resnet_ga0_mono0", "A"), ("resnet_ga0.0075_mono0.1_vs_resnet_ga0.0075_mono0", "B")):
        tp = rep["tests_mono_on_vs_off"][pair]
        spec += [(f"eaaiRepTest{n}EnsT", (lambda tp=tp: tp["ensemble_level_k5"]["paired_t_p"]), ".1e"),
                 (f"eaaiRepTest{n}EnsW", (lambda tp=tp: tp["ensemble_level_k5"]["wilcoxon_p"]), ".4f"),
                 (f"eaaiRepTest{n}EnsDiff", (lambda tp=tp: tp["ensemble_level_k5"]["mean_difference_pct"]), ".2f"),
                 (f"eaaiRepTest{n}MemT", (lambda tp=tp: tp["member_level_50_pseudo_replicated"]["paired_t_p"]), ".1e"),
                 (f"eaaiRepTest{n}MemW", (lambda tp=tp: tp["member_level_50_pseudo_replicated"]["wilcoxon_p"]), ".1e"),
                 (f"eaaiRepTest{n}MemN", (lambda tp=tp: tp["member_level_50_pseudo_replicated"]["n_pairs"]), ".0f")]
    prod_reps = rep["variants"]["resnet_ga0.0075_mono0.1"]["ensemble_bias_per_replicate"]
    spec += [("eaaiRepProdRange", lambda: 100 * (max(prod_reps) - min(prod_reps)), ".1f"),
             ("eaaiRepProdEnsBiasSd", lambda: rep["variants"]["resnet_ga0.0075_mono0.1"]["ensemble_bias_pct"]["std"], ".1f"),
             ("eaaiProdVsStoredDiff", lambda: abs(100 * t["F3_C16_surrogate_ablation"]["variants"]["resnet_ga0.0075_mono0.1"]
                                                 ["x_star_bias"][BASE][F1]
                                                 - 100 * t["surrogate_bias_rounds"][-1]["relative_error"]), ".1f")]
    spec += [("eaaiRepK", lambda: len(rep["variants"]["resnet_ga0_mono0"]["ensemble_bias_per_replicate"]), ".0f")]
    pooled = rep["stored_production_ensemble_test_r2"]
    spec += [(f"eaai{a}Rtwo{n}", (lambda a=a, k=k: pooled["pooled" if a == "Pooled" else "per_seed_mean"][k]), ".3f")
             for a in ("Pooled", "SeedMean") for n, k in (("Fone", "r2_f1"), ("Sigma", "r2_stress"), ("Grms", "r2_grms"))]
    spec.append(("eaaiPooledN", lambda: pooled["n_test_pairs"], ".0f"))
    out = fuv_macro_values(t)
    for name, fn, fmt in spec:
        if name in out:
            raise ValueError(f"duplicate macro {name}")
        out[name] = format(float(fn()), fmt)
    return out


def _pm(m: dict, mean: str, sd: str) -> str:
    return f"${m[mean]} \\pm {m[sd]}$"


def tables(t: dict) -> dict[str, str]:
    """File name -> LaTeX table source."""
    v, c17, c18 = t["F3_C16_surrogate_ablation"]["variants"], t["F3_C17_benchmark"], t["F3_C18_fea_bo"]
    dom = t["F3_C16_surrogate_ablation"]["external_domain_sizes"]
    rows = []
    for k, (model, ga, mono, reg) in LABELS.items():
        r = v[k]
        bd, cal = r["f1_bias_domains"], r["calibration"]
        name = (model.replace(" (production)", "*") + (" + regime" if reg else ""))
        rows.append(" & ".join([
            name, ga, mono,
            f"{r['test_per_seed']['r2_f1']['mean']:.3f}", f"{r['external_ensemble']['r2_f1']:.3f}", f"{r['external_ensemble']['r2_stress']:.3f}",
            f"{r['external_coverage_2sigma'][F1]:.2f}", f"{cal['validation_conformal_external_coverage'][F1]['mean']:.2f}",
            f"${100 * r['x_star_bias'][BASE][F1]:+.2f}$", f"${100 * bd['external_crossing_cells']['mean']:+.1f}$", f"${100 * bd['external_all']['mean']:+.1f}$",
            f"{r['own_optimum']['x']['theta_deg']:.2f}", f"${100 * r['own_optimum']['bias'][F1]:+.2f}$"]) + r" \\")
    c16_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_C16). Do not edit by hand.",
        r"\begin{table*}[!t]", r"\centering", r"\scriptsize",
        r"\caption{Surrogate ablation and baselines on the converged finite element base. Ten seeds on identical 70/15/15 splits "
        r"(test $R^2$ of $f_1$, mean over seeds); external set of \eaaiExtN{} new FEA samples: external $R^2$ of the ten-member ensemble "
        r"for $f_1$ and $\sigma_{3\sigma}$, and coverage of the 95\% band of $f_1$, raw $\pm2\sigma$ (nominal 0.954) and with the "
        r"split-conformal multiplier of the validation split (Conf., mean over seeds). Bias = ensemble $f_1$ / FEA $f_1$ $-1$ at "
        r"$\mathbf{x}^*$ (FEA \SI{\eaaiXsProdFone}{\hertz}, same panel tensor as the training data), as the mean on the crossing "
        rf"cells ($N = {dom['external_crossing_cells']}$) and on the whole external set ($N = {dom['external_all']}$), and at each variant's "
        r"own NSGA-II/TOPSIS optimum (validated by FEA; angle $\theta$). $\lambda_\mathrm{GA}$: effective Gibson--Ashby weight; "
        r"* production recipe. The confidence intervals of the bias at $\mathbf{x}^*$ over independent ensembles are in \cref{tab:c16replicates}.}",
        r"\label{tab:c16}", r"\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{@{}lcccccccccccc@{}}", r"\toprule",
        r" & & & & \multicolumn{2}{c}{External $R^2$} & \multicolumn{2}{c}{Coverage $\pm2\sigma$} & \multicolumn{3}{c}{Bias of $f_1$, \%} & \multicolumn{2}{c}{Own optimum} \\",
        r"\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(lr){9-11}\cmidrule(l){12-13}",
        r"Model & $\lambda_{\mathrm{GA}}$ & $\lambda_{\mathrm{mono}}$ & Test $R^2$ & $f_1$ & $\sigma_{3\sigma}$ & Raw & Conf. & $\mathbf{x}^*$ & Cross. & Global & $\theta$, deg & Bias, \% \\",
        r"\midrule", *rows, r"\bottomrule", r"\end{tabular}", r"\end{table*}", ""])
    summ = c17["summary"]
    c17_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_C17). Do not edit by hand.",
        r"\begin{table}[!t]", r"\centering", r"\small",
        r"\caption{Benchmark on the current surrogate: normalized hypervolume (mean $\pm$ s.d., \eaaiBenchRuns{} seeds) "
        r"of the feasible archive at 100 evaluations and at the full budget, IGD$^+$ and feasible fraction of the evaluations.}",
        r"\label{tab:c17}", r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
        r"Algorithm & Evals & HV at 100 & HV final & IGD$^+$ final & Feasible \\", r"\midrule",
        *[f"{r['algorithm']} & {r['n_evaluations']} & ${r['hv_norm_at_100_mean']:.3f} \\pm {r['hv_norm_at_100_std']:.3f}$ & "
          f"${r['hv_norm_final_mean']:.3f} \\pm {r['hv_norm_final_std']:.3f}$ & "
          f"${r['igd_plus_final_mean']:.3f} \\pm {r['igd_plus_final_std']:.3f}$ & {r['feasible_fraction_mean']:.2f} \\\\" for r in summ],
        r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    tests_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_C17). Do not edit by hand.",
        r"\begin{table}[!t]", r"\centering", r"\small",
        r"\caption{Paired two-sided Wilcoxon signed-rank tests on the normalized hypervolume, Holm correction over the "
        r"family, and Vargha--Delaney $A_{12} = P(\mathrm{HV}_{\text{NSGA-II}} > \mathrm{HV}_{\text{other}})$.}",
        r"\label{tab:c17tests}", r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}llccc@{}}", r"\toprule", r"Budget & Comparison & $p$ & $p_{\text{Holm}}$ & $A_{12}$ \\", r"\midrule",
        *[f"{str(r['budget']).replace('NSGA-II 1000 vs qLogNEHVI 100', '1000 vs 100')} & {r['comparison']} & "
          f"\\num{{{r['wilcoxon_p']:.2e}}} & \\num{{{r['holm_p']:.2e}}} & {r['a12_nsga2_better']:.3f} \\\\" for r in c17["tests"]],
        r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    sset = c18["settings"]["surrogate"]
    names = {"qlognehvi_on_fea": "qLogNEHVI on the FEA",
             "surrogate_nsga2_same_cost": f"Surrogate NSGA-II ({sset['doe_rows']} DoE + {sset['front_validations']} front)"}

    def route_row(k: str) -> str:
        runs, hv = c18["routes_per_seed"][k], c18["hv_norm"][k]
        mean = lambda q: sum(r[q] for r in runs) / len(runs)  # noqa: E731
        return (f"{names[k]} & {runs[0]['n_fea']} & {mean('n_feasible'):.1f} & {mean('n_nondominated'):.1f} & "
                f"{hv['mean']:.3f} $\\pm$ {hv['std']:.3f} \\\\")

    doe, pb = c18["full_doe_230_plus_x_star"], c18["paired_bo_minus_surrogate"]
    p_txt = "n/a" if pb["wilcoxon_p"] != pb["wilcoxon_p"] else f"{pb['wilcoxon_p']:.3g}"
    c18_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_C18). Do not edit by hand.",
        r"\begin{table*}[!t]", r"\centering", r"\small",
        f"\\caption{{FEA-in-the-loop Bayesian optimization against surrogate-assisted NSGA-II at the same finite element "
        f"budget over {c18['n_seeds']} seeds (mean over seeds; HV mean $\\pm$ standard deviation). HV is computed on the FEA "
        f"objectives with the normalization of Table~\\ref{{tab:c17}}. Paired difference BO $-$ surrogate: "
        f"{pb['mean']:.3f} $\\pm$ {pb['std']:.3f}, BO better in {pb['n_bo_better']} of {c18['n_seeds']} seeds, "
        f"Wilcoxon $p$ = {p_txt}.}}",
        r"\label{tab:c18}", r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}lcccc@{}}", r"\toprule", r"Route & FEA & Feasible & Non-dom. & HV \\", r"\midrule",
        *[route_row(k) for k in names],
        f"Reference: full DoE + $\\mathbf{{x}}^*$ & {doe['n_fea']} & {doe['n_feasible']} & {doe['n_nondominated']} & {doe['hv_norm']:.3f} \\\\",
        r"\bottomrule", r"\end{tabular}", r"\end{table*}", ""])
    tol = t["F3_tolerance_sensitivity"]
    kinds = {"nominal": "nominal", "one_at_a_time_theta_deg": "one at a time", "one_at_a_time_thickness_t": "one at a time",
             "one_at_a_time_length_l": "one at a time", "one_at_a_time_height_h": "one at a time",
             "theta_t_corner": r"$(\theta, t)$ corner", "crossing_margin_extreme": "crossing margin",
             "all_variable_corner": "all-variable corner"}
    tol_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_tolerance_sensitivity). Do not edit by hand.",
        r"\begin{table*}[!t]", r"\centering", r"\small",
        r"\caption{Finite element sensitivity of $\mathbf{x}^*$ to L-PBF geometric tolerances (converged panel tensor, "
        r"$16 \times 32$ chassis mesh). Crossing margin $h/l - 2\sin\theta$ (negative: inclined struts cross); "
        r"MS = yield margin of the macroscopic 3-sigma stress of the homogenized chassis (not of the cell-wall stress) with a factor of safety of 1.25.}",
        r"\label{tab:tolerance}", r"\setlength{\tabcolsep}{4pt}",
        r"\resizebox{\textwidth}{!}{%", r"\begin{tabular}{@{}lrrrrrcccc@{}}", r"\toprule",
        r"Perturbation & $\Delta\theta$ (deg) & $\Delta t$ (mm) & $\Delta l$ (mm) & $\Delta h$ (mm) & Crossing margin & "
        r"$m$ (kg) & $f_1$ (Hz) & $T$ & MS \\", r"\midrule",
        *[f"{kinds[d['kind']]} & ${d['delta'][0]:+.0f}$ & ${d['delta'][1]:+.2f}$ & ${d['delta'][2]:+.1f}$ & ${d['delta'][3]:+.1f}$ & "
          f"${d['crossing_margin']:+.4f}$ & {d['mass_kg']:.4f} & {d['f1_hz']:.1f} & {d['transmissibility']:.4f} & {d['ms_yield']:.1f} \\\\"
          for d in tol["designs"] if d["kind"] in kinds],  # print-tolerance cases; t and boundary sweeps are figures,
        r"\bottomrule", r"\end{tabular}}", r"\end{table*}", ""])
    sw = tol["finite_wall_boundary_sweep"]
    tol_tab += "\n".join([
        r"\begin{table}[!t]", r"\centering", r"\small",
        r"\caption{First frequency of the chassis across the finite-wall clearance $c = h - 2l\sin\theta - t$ (sweep of $h$ at "
        r"$\mathbf{x}^*$, converged panel tensor). For $c \le 0$ the walls of neighbouring cells touch through their thickness.}",
        r"\label{tab:boundary}", r"\begin{tabular}{@{}rrr@{}}", r"\toprule", r"$c$ (mm) & $f_1$ (Hz) & $m$ (kg) \\", r"\midrule",
        *[f"${c:+.2f}$ & {f:.1f} & {mm:.4f} \\\\" for c, f, mm in zip(sw["clearance_mm"], sw["f1_hz"], sw["mass_kg"], strict=True)],
        r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return {"tab_c16_ablation.tex": c16_tab, "tab_c17_benchmark.tex": c17_tab, "tab_c17_tests.tex": tests_tab,
            "tab_c18_routes.tex": c18_tab, "tab_f3_tolerance_sensitivity.tex": tol_tab, **_v3_tables(t)}


def _v3_tables(t: dict) -> dict[str, str]:
    """FUV v3.0 tables: replicate-level tests (G4), formulations A/B (G1); the bias by domain is part of tab_c16_ablation."""
    rep = t["F3_C16_replicates"]
    names = {"resnet_ga0_mono0.1_vs_resnet_ga0_mono0": "mono on vs off ($\\lambda_\\mathrm{GA} = 0$)",
             "resnet_ga0.0075_mono0.1_vs_resnet_ga0.0075_mono0": "mono on vs off ($\\lambda_\\mathrm{GA} = 0.0075$)"}
    rows = []
    for k, lab in names.items():
        r = rep["tests_mono_on_vs_off"][k]
        for lvl, key in (("ensemble, $K = 5$, at $\\mathbf{x}^*$", "ensemble_level_k5"),
                         ("ensemble, $K = 5$, crossing cells", "ensemble_level_k5_external_crossing"),
                         ("members, 50 pairs (descriptive)", "member_level_50_pseudo_replicated")):
            q = r[key]
            rows.append(f"{lab if key == 'ensemble_level_k5' else ''} & {lvl} & {q['n_pairs']} & ${q['mean_difference_pct']:+.2f}$ & "
                        f"\\num{{{q['paired_t_p']:.2g}}} & \\num{{{q['wilcoxon_p']:.2g}}} \\\\")
    rep_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F3_C16 replicates). Do not edit by hand.",
        r"\begin{table*}[!t]", r"\centering", r"\small",
        r"\caption{Effect of the monotonicity prior on the bias of $f_1$ (percentage points), tested at the level of independent "
        r"ensembles (five replicates of ten networks each). The 50 member pairs share data and splits within an ensemble and "
        r"are reported for description only; with five pairs the Wilcoxon test cannot go below $p = 0.0625$.}",
        r"\label{tab:c16replicates}", r"\resizebox{\textwidth}{!}{%", r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
        r"Comparison & Level and domain & Pairs & Mean difference & Paired $t$ $p$ & Wilcoxon $p$ \\", r"\midrule", *rows,
        r"\bottomrule", r"\end{tabular}}", r"\end{table*}", ""])
    c19 = t["F1_C19_nondominance_topsis"]
    b, dg = c19["formulation_b"], c19["formulation_a_diagnostics"]
    rows = [("Feasible dominators of $\\mathbf{x}^*$", c19["dominance_feasible"]["n_dominating_samples"], b["dominance_feasible"]["n_dominating_samples"]),
            ("Feasible front size (with $\\mathbf{x}^*$)", c19["pareto_front"]["n_points"], b["pareto_front"]["n_points"]),
            (f"TOPSIS rank among {c19['topsis_fea_data']['n_alternatives']} designs", c19["topsis_fea_data"]["x_star_rank"], b["topsis_fea_data"]["x_star_rank"]),
            ("TOPSIS rank on the front", c19["topsis_fea_pareto_front"]["x_star_rank"], b["topsis_fea_pareto_front"]["x_star_rank"]),
            ("Knee rank on the front", c19["knee"]["x_star_knee_rank"], b["knee"]["x_star_knee_rank"]),
            ("Weight vectors with $\\mathbf{x}^*$ in the top five (\\%)", round(100 * c19["topsis_weight_sensitivity"]["fraction_x_star_top5"]),
             round(100 * b["topsis_weight_sensitivity"]["fraction_x_star_top5"]))]
    c19_tab = "\n".join([
        "% Generated by scripts/export_eaai_artifacts.py from truth.json (F1_C19). Do not edit by hand.",
        r"\begin{table}[!t]", r"\centering", r"\small",
        r"\caption{Position of $\mathbf{x}^*$ among the finite element samples in Formulation A (min $m$, min $T$, max $f_1$, guided rails) "
        f"and Formulation B (min $m$, max $f_1$ with clamped feet, min wall-stress bound, $MS_\\mathrm{{wall}} > 0$). Over the database "
        f"$T$ varies by {100 * dg['transmissibility_relative_range']:.1f}\\% and the first guided mode has an effective-mass fraction of "
        f"\\num{{{dg['f1_guided_effective_mass_fraction_mode1_x']['x_star']:.1e}}} at $\\mathbf{{x}}^*$.}}",
        r"\label{tab:c19}", r"\begin{tabular}{@{}lcc@{}}", r"\toprule", r"Indicator & Formulation A & Formulation B \\", r"\midrule",
        *[f"{lab} & {a} & {bb} \\\\" for lab, a, bb in rows], r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    return {"tab_c16_replicates.tex": rep_tab, "tab_c19_formulations.tex": c19_tab}


def render(macros: dict[str, str], commit: str) -> str:
    """LaTeX source of the macro file."""
    head = ["% Generated by scripts/export_eaai_artifacts.py from truth.json (FUV v2.1 + F3). Do not edit by hand.",
            f"% git commit of truth.json: {commit}"]
    return "\n".join(head + [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]) + "\n"


def _save(fig, path: Path, frac: float, width_in: float) -> None:
    """Saves through the book's checked writer: cropped to frac x the text width, every text >= 8 pt in print."""
    from scripts.export_springer_brief_artifacts import _save as save_checked

    save_checked(fig, path, frac, width_in)


def boundary_figure(path: Path, t: dict) -> None:
    """f1 of the chassis across the finite-wall clearance c = h - 2 l sin(theta) - t (converged C^H, h sweep at x*)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8})
    tol = t["F3_tolerance_sensitivity"]
    sw = tol["finite_wall_boundary_sweep"]
    pts = [d for d in tol["designs"] if d["kind"] != "finite_wall_boundary"]
    fig, ax = plt.subplots(figsize=(0.62 * ELS_TEXTWIDTH_IN, 2.6), constrained_layout=True)
    ax.scatter([d["crossing_clearance_mm"] for d in pts], [d["f1_hz"] for d in pts], s=12, color="0.55", label="tolerance runs")
    ax.plot(sw["clearance_mm"], sw["f1_hz"], "o-", color="C3", ms=3.5, lw=1.2, label="sweep of $h$ at $\\mathbf{x}^*$")
    ax.axvline(0.0, color="k", ls="--", lw=0.8)
    ax.set(xlabel=r"$c = h - 2l\sin\theta - t$ (mm)", ylabel="$f_1$ (Hz)")
    ax.legend(frameon=False, loc="center left")
    _save(fig, path, 0.62, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def anytime_figure(path: Path, frac: float = 0.95, png: bool = False) -> None:
    """Anytime normalized HV: C17 means +- s.d. (surrogate) and C18 qLogNEHVI on the FEA.

    ``frac`` is the printed width as a fraction of the text width; ``png`` also writes a 300 dpi bitmap (graphical abstract).
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    c17 = json.loads((ROOT / "data" / "processed" / "f3_c17_benchmark.json").read_text(encoding="utf-8"))
    c18 = json.loads((ROOT / "data" / "processed" / "f3_c18_fea_bo.json").read_text(encoding="utf-8"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(frac * ELS_TEXTWIDTH_IN, 3.0), constrained_layout=True)
    for (name, cur), ls in zip(c17["anytime_hv_norm"].items(), ("-", "--", "-.", ":"), strict=True):
        x, m, s = np.asarray(cur["budgets"]), np.asarray(cur["mean"]), np.asarray(cur["std"])
        a.plot(x, m, ls, lw=1.4, label=name)
        a.fill_between(x, m - s, m + s, alpha=0.15)
    a.set(xscale="log", xlabel="Surrogate evaluations", ylabel="Normalized HV", title=f"(a) Surrogate problem, {len(c17['per_run_hv_norm_final']['NSGA-II'])} seeds")
    a.legend(fontsize=8, frameon=False)
    bo, k = c18["bo_anytime_hv_norm"], c18["n_seeds"]
    bm, bs = np.asarray(bo["mean"]), np.asarray(bo["std"])
    b.plot(bo["n_fea"], bm, "-o", ms=2.5, lw=1.4, label="BO on the FEA (mean)")
    b.fill_between(bo["n_fea"], bm - bs, bm + bs, alpha=0.15)
    b.axhline(c18["hv_norm"]["surrogate_nsga2_same_cost"]["mean"], ls="--", color="k", lw=1.0, label="surrogate route (mean)")
    b.axhline(c18["full_doe_230_plus_x_star"]["hv_norm"], ls=":", color="k", lw=1.0, label="DoE + $\\mathbf{x}^*$")
    b.set(xlabel="Finite element analyses", ylabel="Normalized HV (FEA objectives)", title=f"(b) FEA in the loop, {k} seeds")
    b.legend(fontsize=8, frameon=False, loc="lower right")
    path.parent.mkdir(parents=True, exist_ok=True)
    _save(fig, path, frac, ELS_TEXTWIDTH_IN)
    if png:
        fig.savefig(path.with_suffix(".png"), dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def cell_and_chassis_figure(path: Path, t: dict) -> None:
    """(a) Re-entrant panel at x* (exact wall pattern of the RVE) with its parameters; (b) 1U chassis schematic."""
    import math

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.patheffects as pe
    import matplotlib.pyplot as plt
    import numpy as np

    from src.analysis.bloch_floquet import reentrant_wall_indicator
    from src.analysis.chassis_fea_interface import ChassisModelConfig

    xs = t["x_star"]
    th, tt, ln, hh = xs["theta_deg"], xs["thickness_t"], xs["length_l"], xs["height_h"]
    lc, ls = ln * math.cos(math.radians(th)), ln * math.sin(math.radians(th))
    fig = plt.figure(figsize=(ELS_TEXTWIDTH_IN, 3.6), constrained_layout=True)
    a = fig.add_subplot(1, 2, 1)
    s, z = np.meshgrid(np.linspace(-lc, 3 * lc, 700), np.linspace(-0.6 * hh, 1.6 * hh, 700))
    solid = reentrant_wall_indicator(s, z, th, tt, ln, hh)
    a.imshow(solid, origin="lower", extent=(s.min(), s.max(), z.min(), z.max()), cmap="Greys", vmin=0, vmax=1.6, alpha=0.9)
    kw = {"color": "C3", "lw": 1.0}
    a.annotate("", xy=(-0.35 * lc, hh), xytext=(-0.35 * lc, 0.0), arrowprops={"arrowstyle": "<->", **kw})
    a.text(-0.42 * lc, 0.5 * hh, r"$h$", color="C3", ha="right", va="center", bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.92})
    a.annotate("", xy=(lc, ls), xytext=(0.0, 0.0), arrowprops={"arrowstyle": "<->", "color": "C0", "lw": 1.0,
                                                               "shrinkA": 0, "shrinkB": 0})
    a.text(0.55 * lc, 0.5 * ls - 0.07 * hh, r"$l$", color="C0", ha="left", va="top", bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.92})
    a.plot([0, 0.55 * lc], [0, 0], color="C2", lw=0.8)
    arc = np.linspace(0, math.radians(th), 30)
    a.plot(0.35 * lc * np.cos(arc), 0.35 * lc * np.sin(arc), color="C2", lw=0.8)
    a.text(0.40 * lc, -0.12 * ls, r"$\theta$", color="C2", va="top", bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.92})
    a.annotate(r"$t$", xy=(0.0, 0.75 * hh), xytext=(-0.3 * lc, 1.2 * hh), color="C4", bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.92},
               arrowprops={"arrowstyle": "->", "color": "C4", "lw": 0.8})
    a.annotate("", xy=(2.85 * lc, 1.45 * hh), xytext=(2.85 * lc, 0.85 * hh), arrowprops={"arrowstyle": "-|>", "color": "k", "lw": 1.2,
                                                                                   "path_effects": [pe.withStroke(linewidth=4, foreground="white")]})
    a.text(2.75 * lc, 1.15 * hh, "L-PBF build\ndirection $z$", ha="right", va="center", fontsize=8, bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.92})
    a.set(xlabel="mm", ylabel="mm", aspect="equal", title="(a)")
    cfg = ChassisModelConfig()
    w, hz, r = cfg.width_mm, cfg.height_mm, cfg.rail_side_mm
    b = fig.add_subplot(1, 2, 2, projection="3d")
    for cx in (0.0, w - r):
        for cy in (0.0, w - r):  # four corner rails
            xx, yy = np.meshgrid([cx, cx + r], [cy, cy + r])
            for zz in (0.0, hz):
                b.plot_surface(xx, yy, np.full_like(xx, zz), color="0.35")
            for (x0, x1, y0, y1) in ((cx, cx, cy, cy + r), (cx + r, cx + r, cy, cy + r), (cx, cx + r, cy, cy), (cx, cx + r, cy + r, cy + r)):
                b.plot_surface(np.array([[x0, x1], [x0, x1]]), np.array([[y0, y1], [y0, y1]]), np.array([[0, 0], [hz, hz]]), color="0.45")
    for y0 in (0.0, w):  # panels on two faces (others translucent)
        b.plot_surface(np.array([[r, w - r], [r, w - r]]), np.full((2, 2), y0), np.array([[0, 0], [hz, hz]]), color="C0", alpha=0.25)
    for x0 in (0.0, w):
        b.plot_surface(np.full((2, 2), x0), np.array([[r, w - r], [r, w - r]]), np.array([[0, 0], [hz, hz]]), color="C0", alpha=0.12)
    pc, ph = 0.5 * w, 0.5 * hz  # payload block (schematic)
    for zz in (ph - 20, ph + 20):
        xx, yy = np.meshgrid([pc - 30, pc + 30], [pc - 30, pc + 30])
        b.plot_surface(xx, yy, np.full_like(xx, zz), color="C1", alpha=0.6)
    b.quiver(-25, -25, 0, 0, 0, 40, color="k", arrow_length_ratio=0.25, lw=1.2)
    b.set(xlabel="x (mm)", ylabel="y (mm)", zlabel="z (mm)", box_aspect=(w, w, hz), title="(b)",
          xticks=[0, 50, 100], yticks=[0, 50, 100])  # sparse ticks: the x and y labels collide at the corner otherwise
    b.view_init(elev=18, azim=-55)
    b.tick_params(labelsize=8)
    path.parent.mkdir(parents=True, exist_ok=True)
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def workflow_figure(path: Path, t: dict) -> None:
    """Methodological flow of the paper (counts read from truth.json)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    c18 = t["F3_C18_fea_bo"]
    n_doe, n_seeds = t["surrogate"]["n_samples"], t["surrogate"]["n_seeds"]
    n_bo = c18["routes_per_seed"]["qlognehvi_on_fea"][0]["n_fea"]
    boxes = [
        ("LHS DoE\n" + f"{n_doe} designs\n" + r"$[\theta, t, l, h]$", (0.01, 0.62)),
        ("RVE homo-\ngenization\n" + r"tensor $\mathbf{C}^H$", (0.26, 0.62)),
        ("Chassis FEA,\nGEVS PSD\n" + r"$f_1$, $\sigma_{3\sigma}$, $T$", (0.51, 0.62)),
        (f"PG-ResNet\nensemble\n{n_seeds} seeds", (0.76, 0.62)),
        ("NSGA-II +\nTOPSIS on the\nsurrogate", (0.76, 0.18)),
        ("FEA check\nof $\\mathbf{x}^*$\n(+ Code_Aster)", (0.51, 0.18)),
        ("Tolerances\nand boundary\naround $\\mathbf{x}^*$", (0.26, 0.18)),
        (f"qLogNEHVI\non the FEA\n{n_bo} analyses", (0.01, 0.18)),
    ]
    fig, ax = plt.subplots(figsize=(ELS_TEXTWIDTH_IN, 3.6))
    ax.set_axis_off()
    wb, hb = 0.22, 0.28
    for txt, (x0, y0) in boxes:
        ax.add_patch(FancyBboxPatch((x0, y0), wb, hb, boxstyle="round,pad=0.01", fc="0.95", ec="0.3", lw=0.8))
        ax.text(x0 + wb / 2, y0 + hb / 2, txt, ha="center", va="center", fontsize=8)
    arrow = {"arrowstyle": "-|>", "color": "0.2", "lw": 0.9}
    for (_, (x0, y0)), (_, (x1, y1)) in zip(boxes[:3], boxes[1:4], strict=True):
        ax.annotate("", xy=(x1, y1 + hb / 2), xytext=(x0 + wb, y0 + hb / 2), arrowprops=arrow)
    ax.annotate("", xy=(0.76 + wb / 2, 0.18 + hb), xytext=(0.76 + wb / 2, 0.62), arrowprops=arrow)
    for (_, (x0, y0)), (_, (x1, y1)) in zip(boxes[4:6], boxes[5:7], strict=True):
        ax.annotate("", xy=(x1 + wb, y1 + hb / 2), xytext=(x0, y0 + hb / 2), arrowprops=arrow)
    xa, xb, yl = 0.51 + 0.3 * wb, 0.01 + wb / 2, 0.54  # dashed elbow: chassis FEA -> qLogNEHVI, between the rows
    ax.plot([xa, xa, xb], [0.62, yl, yl], ls="--", color="0.2", lw=0.9)
    ax.annotate("", xy=(xb, 0.18 + hb), xytext=(xb, yl), arrowprops={**arrow, "ls": "--"})
    ax.text(0.27, yl + 0.012, "same FEA, no surrogate", fontsize=8, style="italic", color="0.3")
    ax.set(xlim=(0, 1), ylim=(0.12, 0.93))
    path.parent.mkdir(parents=True, exist_ok=True)
    _save(fig, path, 1.0, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def front_figure(path: Path, t: dict) -> None:
    """FEA training data in the mass-frequency plane, their non-dominated set and x* (no in-figure title)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    df = pd.read_csv(ROOT / "data" / "processed" / "real_fea_chassis_doe.csv")
    m, f = df["m_structural_kg"].to_numpy(), df["first_natural_freq_hz"].to_numpy()
    order = np.argsort(m)
    front = [i for k, i in enumerate(order) if f[i] > f[order[:k]].max(initial=-np.inf)]  # max f1 at min mass
    h = t["x_star"]  # x* FEA on the DoE base
    fig, ax = plt.subplots(figsize=(0.62 * ELS_TEXTWIDTH_IN, 2.9), constrained_layout=True)
    ax.scatter(m, f, s=10, color="C0", alpha=0.35, lw=0, label=f"FEA training designs ($N$ = {len(df)})")
    ax.plot(m[front], f[front], "-s", ms=3, color="C0", lw=1.2, label="Non-dominated in ($m$, $f_1$)")
    ax.plot(h["m_structural_kg"], h["first_natural_freq_hz"], "*", ms=11, color="C1", mec="k", mew=0.6,
            label=r"Selected design $\mathbf{x}^*$ (FEA)")
    ax.axhline(100.0, ls=":", color="C3", lw=1.0, label=r"Constraint $g_4$: $f_1 \geq$ 100 Hz")
    ax.set(xlabel=r"Structural mass $m$ (kg)", ylabel=r"First natural frequency $f_1$ (Hz)")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.grid(alpha=0.3, lw=0.5)
    path.parent.mkdir(parents=True, exist_ok=True)
    _save(fig, path, 0.62, ELS_TEXTWIDTH_IN)
    plt.close(fig)


def _truth() -> dict:
    return json.loads((ROOT / "truth.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    truth = _truth()
    (OUT_DIR / "eaai-numbers.tex").write_text(render(macro_values(truth), truth["git_commit"]), encoding="utf-8")
    for name, src in tables(truth).items():
        (OUT_DIR / name).write_text(src, encoding="utf-8")
    anytime_figure(OUT_DIR / "figures" / "anytime_hypervolume.pdf")
    cell_and_chassis_figure(OUT_DIR / "figures" / "cell_and_chassis.pdf", truth)
    workflow_figure(OUT_DIR / "figures" / "workflow.pdf", truth)
    front_figure(OUT_DIR / "figures" / "mass_frequency_front.pdf", truth)
    boundary_figure(OUT_DIR / "figures" / "finite_wall_boundary.pdf", truth)
    # Journal files: Figure_N in the order of the text, and a graphical abstract of the same figure at 13 cm (guide: >= 1328 px wide, readable at 13 cm)
    sub = OUT_DIR / "submission_files"
    sub.mkdir(exist_ok=True)
    for n, name in enumerate(("cell_and_chassis", "mass_frequency_front", "workflow", "parity_plots", "anytime_hypervolume", "finite_wall_boundary"), 1):
        shutil.copy(OUT_DIR / "figures" / f"{name}.pdf", sub / f"Figure_{n}.pdf")
    anytime_figure(sub / "graphical_abstract.pdf", frac=(13 / 2.54) / ELS_TEXTWIDTH_IN, png=True)
    logger.info("Wrote EAAI macros, %d tables and the anytime figure to %s", len(tables(truth)), OUT_DIR)
