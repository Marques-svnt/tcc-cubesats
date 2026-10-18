"""Writes the LaTeX table of the multi-seed MOO benchmark from data/processed/moo_benchmark_30runs.csv."""

import logging
import sys
from pathlib import Path

import pandas as pd

from src.core.schemas import MooBenchmarkSchema

logger = logging.getLogger(__name__)
CSV = Path(__file__).resolve().parent.parent / "data" / "processed" / "moo_benchmark_30runs.csv"


def fmt_p(p: float) -> str:
    """Formats a Wilcoxon p-value (dash for the reference algorithm)."""
    return "---" if pd.isna(p) else (f"{p:.2e}" if p < 1e-3 else f"{p:.3f}")


def main(out_tex: Path) -> None:
    """Renders the validated benchmark summary as a booktabs table."""
    df = MooBenchmarkSchema.validate(pd.read_csv(CSV))
    n = int(df["n_runs"].iloc[0])
    rows = [
        f"{r.algorithm} & {r.n_evaluations} & ${r.hv_mean:.2f} \\pm {r.hv_std:.2f}$ & "
        f"${r.igd_plus_mean:.4f} \\pm {r.igd_plus_std:.4f}$ & {fmt_p(r.wilcoxon_p_hv)} & {fmt_p(r.wilcoxon_p_igd_plus)} \\\\"
        for r in df.itertuples()
    ]
    body = "\n".join(rows).replace("MOEA/D", "MOEA/D").replace("qNEHVI", "$q$NEHVI (BoTorch)")
    tex = (
        "\\begin{table}[htb]\n\\centering\n"
        f"\\caption{{Multi-objective optimizer benchmark over {n} seeds on the surrogate-based problem "
        "(mean $\\pm$ s.d.). HV: hypervolume w.r.t.\\ $[0.35~\\text{kg}, 1.0, -100~\\text{Hz}]$; IGD$^+$ in objectives "
        "normalized by the reference front (non-dominated union of all runs); $p$: two-sided paired Wilcoxon test vs.\\ NSGA-II.}\n"
        "\\label{tab:moo_benchmark}\n\\small\n\\begin{tabular}{@{}lccccc@{}}\n\\toprule\n"
        "Algorithm & Evaluations & HV & IGD$^+$ & $p_{\\text{HV}}$ & $p_{\\text{IGD}^+}$ \\\\\n\\midrule\n"
        f"{body}\n\\bottomrule\n\\end{{tabular}}\n\\end{{table}}\n"
    )
    out_tex.write_text(tex, encoding="utf-8")
    logger.info("Wrote %s", out_tex)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
