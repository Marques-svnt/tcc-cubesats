#!/usr/bin/env python3
"""Translates the AM material orientation schematic figure to English.

Generates both high-resolution PNG (300 DPI) and vector-wrapped PDF matching
Springer and Q1 aerospace publishing standards.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from PIL import Image, ImageDraw
import numpy as np


def generate_english_am_orientation_figure(src_png: Path, out_paths: list[Path]) -> None:
    """Loads the base CAD schematic, wipes legacy text areas, and re-renders clean English labels."""
    im = Image.open(src_png).convert("RGB")
    draw = ImageDraw.Draw(im)

    # 1. Cleanly erase legacy Portuguese text bounding boxes with pure white
    # (x1, y1, x2, y2)
    erase_boxes = [
        (620, 35, 845, 145),   # 3 Direção da gravidade
        (10, 170, 295, 240),   # Ângulo de impressão
        (335, 165, 475, 235),  # Plano B
        (695, 200, 795, 295),  # Plano C
        (495, 575, 640, 640),  # Plano A
        (70, 495, 270, 590),   # Direção 2 transversal
        (670, 645, 1024, 785), # Direção da fibra (direção de impressão) - full box
    ]
    for box in erase_boxes:
        draw.rectangle(box, fill=(255, 255, 255))

    arr = np.array(im)
    h_px, w_px, _ = arr.shape

    fig, ax = plt.subplots(figsize=(w_px / 100.0, h_px / 100.0), dpi=300)
    ax.imshow(arr)

    # 1. Build Direction (Top blue label)
    ax.text(
        630, 65,
        "Build Direction\n(Z-Axis / Gravity)",
        color="#0E5A8A", fontsize=20, fontweight="bold", family="sans-serif",
        va="top", ha="left"
    )

    # 2. Build Angle (Raster) - Top-left black label
    ax.text(
        150, 202,
        "Build Angle (Raster)",
        color="#111111", fontsize=18, fontweight="bold", family="sans-serif",
        va="center", ha="center"
    )

    # 3. Plane B - Inclined along Plane B
    ax.text(
        405, 200,
        "Plane B",
        color="#B02020", fontsize=23, fontweight="bold", family="sans-serif",
        va="center", ha="center", rotation=22
    )

    # 4. Plane C - Inclined along Plane C
    ax.text(
        745, 248,
        "Plane C",
        color="#B02020", fontsize=23, fontweight="bold", family="sans-serif",
        va="center", ha="center", rotation=36
    )

    # 5. Plane A - On bottom horizontal plane
    ax.text(
        565, 608,
        "Plane A",
        color="#B02020", fontsize=23, fontweight="bold", family="sans-serif",
        va="center", ha="center", rotation=16
    )

    # 6. Direction 2 (Transverse) - Yellow arrow label
    ax.text(
        165, 515,
        "Direction 2\n(Transverse)",
        color="#D68910", fontsize=19, fontweight="bold", family="sans-serif",
        va="top", ha="center"
    )

    # 7. Deposition Direction (Raster / X-Axis) - Bottom-right red label
    ax.text(
        845, 680,
        "Deposition Direction\n(Raster / X-Axis)",
        color="#B02020", fontsize=19, fontweight="bold", family="sans-serif",
        va="top", ha="center"
    )

    ax.set_xlim(0, w_px)
    ax.set_ylim(h_px, 0)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.02)
        fig.savefig(p.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.02)

    plt.close(fig)
    print("Successfully generated clean English AM orientation figures.")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    src = root / "figures" / "orientacoes_impressao_pla.png"
    targets = [
        root / "Entregas-finais" / "04-Monografia-SpringerBriefs" / "figures" / "orientacoes_impressao_pla.png",
        root / "Entregas-finais" / "02-Artigos-Cientificos" / "01-Materials-and-Design-Elsevier" / "figures" / "orientacoes_impressao_pla.png",
        root / "Entregas-finais" / "02-Artigos-Cientificos" / "02-Aerospace-Science-and-Technology-Elsevier" / "figures" / "orientacoes_impressao_pla.png",
        root / "Entregas-finais" / "02-Artigos-Cientificos" / "03-Engineering-Applications-of-AI-Elsevier" / "figures" / "orientacoes_impressao_pla.png",
    ]
    generate_english_am_orientation_figure(src, targets)
