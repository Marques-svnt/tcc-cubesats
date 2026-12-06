"""Splits the EAAI ``main.tex`` into the two files of the double-anonymized review: ``title_page.tex`` and ``manuscript_anonymous.tex``.

``main.tex`` stays the single source. The title page carries authors, affiliations, CRediT, competing interests and funding;
the anonymous manuscript drops them, drops the highlights and the graphical abstract (separate files for the journal) and
blanks the PDF metadata. ``highlights.txt`` is written from the highlights of ``main.tex``.
"""

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)
DIR = Path(__file__).resolve().parent.parent / "Entregas-finais" / "02-Artigos-Cientificos" / "03-Engineering-Applications-of-AI-Elsevier"
NAMED_SECTIONS = ("CRediT authorship contribution statement", "Funding", "Declaration of competing interest")


def _section(src: str, title: str) -> str:
    m = re.search(r"\\section\*\{" + re.escape(title) + r"\}\n(.*?)(?=\n\\section\*\{|\n\\bibliographystyle)", src, re.S)
    if m is None:
        raise ValueError(f"section {title!r} not found in main.tex")
    return m.group(0).rstrip() + "\n"


def main() -> None:
    """Writes the title page, the anonymous manuscript and the highlights file next to ``main.tex``."""
    src = (DIR / "main.tex").read_text(encoding="utf-8")
    preamble = src[: src.index("\\begin{document}")]
    front = src[src.index("\\begin{frontmatter}"): src.index("\\begin{abstract}")]
    title = re.search(r"\\title\{.*\}", front).group(0)
    authors = re.search(r"\\author\[uesc\].*?\\address\[uesc\]\{.*?\}\n", front, re.S).group(0)
    # Title page: names, affiliations, corresponding author, CRediT, competing interests, funding (no body, no acknowledgments)
    page = (preamble + "\\begin{document}\n\n\\begin{frontmatter}\n\n" + title + "\n\n" + authors + "\n\\end{frontmatter}\n\n"
            + "\n".join(_section(src, t) for t in NAMED_SECTIONS) + "\n\\end{document}\n")
    (DIR / "title_page.tex").write_text(page, encoding="utf-8")
    # Anonymous manuscript: no authors, no highlights/graphical abstract, no CRediT/competing interests/funding, empty metadata
    anon = src.replace(authors, "")
    anon = re.sub(r"\\begin\{graphicalabstract\}.*?\\end\{graphicalabstract\}\n\n", "", anon, flags=re.S)
    anon = re.sub(r"\\begin\{highlights\}.*?\\end\{highlights\}\n\n", "", anon, flags=re.S)
    for t in NAMED_SECTIONS:
        anon = anon.replace(_section(src, t), "")
    anon = anon.replace("\\begin{document}", "\\hypersetup{pdfauthor={}, pdftitle={Anonymized manuscript}, pdfsubject={}, pdfkeywords={}}\n\\begin{document}", 1)
    (DIR / "manuscript_anonymous.tex").write_text(anon, encoding="utf-8")
    items = re.findall(r"\\item (.*)", re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", src, re.S).group(1))
    text = "\n".join(re.sub(r"\\textbf\{(.*?)\}", r"\1", i).replace("--", "-").replace("\\", "") for i in items) + "\n"
    (DIR / "highlights.txt").write_text(text, encoding="utf-8")
    logger.info("Wrote title_page.tex, manuscript_anonymous.tex and highlights.txt in %s", DIR)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
