"""Rebuilds the AST submission tables that carry material-dependent numbers (wall fatigue, memorial) from the exporter output.

``submission_ast/`` holds layout-restyled copies of the tables written by ``export_artigo_I_artifacts.py``
(``restyle_tables.py`` was a one-off pass). Two of them depend on the ultimate strength (k_a of Marin's factor, the insert
pull-out), so they are rebuilt here with the same layout pass whenever the exporter runs. The other copies carry no such number.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)
OUT = Path(__file__).resolve().parent.parent / "Entregas-finais" / "02-Artigos-Cientificos" / "02-Aerospace-Science-and-Technology-Elsevier"
SUB = OUT / "submission_ast"


def _rows(table: str) -> list[list[str]]:
    body = table.split("\\midrule", 1)[1].rsplit("\\bottomrule", 1)[0]
    out = []
    for line in body.replace("\\midrule", "\n").split("\n"):
        line = line.strip()
        if line.endswith("\\\\"):
            out.append([c.strip() for c in line[:-2].split("&")])
    return out


def _grouped(ncols: int, rows: list[list[str]]) -> str:
    """Tabular body with one italic header row per support instead of repeated support and mass columns."""
    lines, cur = [], None
    for r in rows:
        if r[0]:
            if cur is not None:
                lines.append("\\addlinespace")
            cur = r[0]
            lines.append(f"\\multicolumn{{{ncols}}}{{l}}{{\\textit{{{cur}}}}} \\\\")
        r = r[:]
        r[1] = r[1].replace(" payload", "").replace(" total", "")
        lines.append(" & ".join(r[1:]) + " \\\\")
    return "\n".join(lines)


def fatigue_table(src: str) -> str:
    """Wall fatigue table (first table of ``tab_local_stress_and_fatigue.tex``) in the submission layout."""
    t = src.split("\\end{table}", 1)[0] + "\\end{table}\n"
    head = t.split("\\begin{tabular}", 1)[0].replace("\\begin{adjustbox}{max width=\\textwidth}\n", "")
    head = head.replace("[htbp]", "[!htbp]").replace("\\small\n", "\\footnotesize\n\\setlength{\\tabcolsep}{3pt}\n")
    tab = ("\\begin{tabular}{lrrrr}\n\\toprule\nMass & $\\sigma_\\mathrm{wall,bound}$ (MPa) & $MS_e$ (bound) & $MS_e$ (RVE) & $MS_\\mathrm{Mur}$ (bound) \\\\\n\\midrule\n"
           + _grouped(5, _rows(t)) + "\n\\bottomrule\n\\end{tabular}\n"
           "\\par\\smallskip\\noindent{\\footnotesize $MS_\\mathrm{Mur}$: margin against the Murakami limit. Mass: 1.0~kg payload, or 2.00~kg total.}\n")
    return head + tab + "\\end{table}\n"


def memorial_table(src: str) -> str:
    """Manufacturing memorial (first table) and wall-buckling table (second table) with wrapping text columns."""
    first, second = src.split("\\end{table}\n", 1)
    first += "\\end{table}\n"
    first = first.replace("[htbp]", "[!htbp]", 1).replace("\\small\n", "\\footnotesize\n\\setlength{\\tabcolsep}{3pt}\n", 1)
    first = first.replace("\\begin{adjustbox}{max width=\\textwidth}\n", "").replace("\\end{adjustbox}\n", "")
    first = first.replace("\\begin{tabular}{llrl}", "\\begin{tabularx}{\\textwidth}{>{\\raggedright\\arraybackslash}p{0.26\\textwidth}>{\\raggedright\\arraybackslash}Xrl}")
    first = first.replace("\\end{tabular}", "\\end{tabularx}", 1)
    second = second.replace("[htbp]", "[!htbp]", 1).replace("\\begin{adjustbox}{max width=\\textwidth}\n", "").replace("\\end{adjustbox}\n", "")
    second = second.replace("\\begin{tabular}{lllr}", "\\begin{tabularx}{\\textwidth}{lXlr}").replace("\\end{tabular}", "\\end{tabularx}", 1)
    return first + second


def main() -> None:
    """Writes ``tab_fatigue.tex`` and ``tab_manufacturing_memorial.tex`` into ``submission_ast/``."""
    (SUB / "tab_fatigue.tex").write_text(fatigue_table((OUT / "tab_local_stress_and_fatigue.tex").read_text(encoding="utf-8")), encoding="utf-8")
    (SUB / "tab_manufacturing_memorial.tex").write_text(memorial_table((OUT / "tab_manufacturing_memorial.tex").read_text(encoding="utf-8")), encoding="utf-8")
    logger.info("Rebuilt tab_fatigue.tex and tab_manufacturing_memorial.tex in %s", SUB)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
