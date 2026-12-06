"""Plots the Bloch-FEM band structure of x0 from data/processed/artigo_I_bloch_x0.json, the file truth.json cites."""

import json
import logging
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

logger = logging.getLogger(__name__)
BLOCH_JSON = Path(__file__).resolve().parent.parent / "data" / "processed" / "artigo_I_bloch_x0.json"
LABELS = {
    "en": ("Wave vector along the irreducible Brillouin zone", "Frequency (kHz)", "GEVS random vibration band (20–2000 Hz)"),
    "pt": ("Vetor de onda ao longo da zona irredutível de Brillouin", "Frequência (kHz)", "Banda de vibração aleatória GEVS (20–2000 Hz)"),
}


def main(out_dir: Path, lang: str) -> None:
    """Computes the canonical band structure and saves ``bloch_dispersion_canonical.{pdf,png}``."""
    res = json.loads(BLOCH_JSON.read_text(encoding="utf-8"))
    k = np.asarray(res["k"])
    xlab, ylab, band = LABELS[lang]
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    for b in res["bands_hz"]:
        ax.plot(k, np.asarray(b) / 1e3, color="#1f4e79", linewidth=1.2)
    ax.axhspan(0.02, 2.0, color="#c0392b", alpha=0.35, label=band)
    ax.set_xticks([0, 1, 2, 3], [r"$\Gamma$", "X", "M", r"$\Gamma$"])
    for x in (1, 2):
        ax.axvline(x, color="0.7", linewidth=0.6)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, 1.3 * max(max(b) for b in res["bands_hz"]) / 1e3)  # headroom keeps the legend off the upper branches
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.legend(loc="upper left", fontsize=8)
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"bloch_dispersion_canonical.{ext}", bbox_inches="tight", dpi=300)
    plt.close(fig)
    logger.info("Saved Bloch dispersion figure (%s) to %s", lang, out_dir)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]), sys.argv[2])
