"""Generates the Portuguese CAE workflow diagram (figuras/fluxograma_cae.pdf) for the UESC thesis."""

import json
import logging
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

logger = logging.getLogger(__name__)

N_FEA = json.loads((Path(__file__).resolve().parent.parent / "truth.json").read_text())["surrogate"]["n_samples"]
STEPS = [
    ("1. Parametrização\ne regras de DfAM", "θ, t, l, h · θ ≥ 45°, t ≥ 0,5 mm\nfolga de pó · construção vertical"),
    ("2. Homogeneização\nda célula (RVE)", "tensor ℂᴴ · Bloch-Floquet\nconvergência e fase vazia"),
    ("3. FEA do chassi\n(scikit-fem P2)", "modos · GEVS 14,1 Grms, 3 eixos\ntensões, fadiga · Code_Aster"),
    ("4. Metamodelo\nPG-ResNet", f"{N_FEA} análises FEA\n10 redes, 70/15/15 cada"),
    ("5. NSGA-II e TOPSIS", "massa, transmissibilidade, f₁\nx* verificado por FEA"),
]


def main(out_dir: Path) -> None:
    """Draws the four-stage workflow and saves PDF and PNG."""
    fig, ax = plt.subplots(figsize=(14.0, 2.8))
    ax.set_xlim(0, len(STEPS))
    ax.set_ylim(0, 1)
    ax.axis("off")
    for i, (title, body) in enumerate(STEPS):
        ax.add_patch(FancyBboxPatch((i + 0.06, 0.12), 0.80, 0.76, boxstyle="round,pad=0.02",
                                    facecolor="#eef3f8", edgecolor="#1f4e79", linewidth=1.2))
        ax.text(i + 0.46, 0.66, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1f4e79")
        ax.text(i + 0.46, 0.32, body, ha="center", va="center", fontsize=7.5)
        if i < len(STEPS) - 1:
            ax.add_patch(FancyArrowPatch((i + 0.88, 0.5), (i + 1.04, 0.5), arrowstyle="-|>",
                                         mutation_scale=14, color="#1f4e79"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"fluxograma_cae.{ext}", bbox_inches="tight", dpi=300)
    plt.close(fig)
    logger.info("Saved CAE workflow figure to %s", out_dir)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
