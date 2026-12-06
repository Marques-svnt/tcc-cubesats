"""F2: Portuguese schematics of the TCC from the actual model geometry (no performance claims).

- auxetic_cell_geometry: re-entrant wall pattern of the RVE (src/analysis/bloch_floquet.reentrant_wall_indicator)
  for x0 (crossing ribs) and the h = 25 mm non-crossing variant; theta positive from the horizontal (V04).
- cubesat_1u_isometric_assembly: chassis layout of the FE model (rails, frames, re-entrant panels of x*).
- interface_cubesat_deployer: dimensioned 1U envelope and rails (CubeSat Design Specification Rev. 14.1 values).

Usage: python -m scripts.generate_tcc_schematics_pt <out_dir>
"""

import json
import logging
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

from src.analysis.bloch_floquet import reentrant_wall_indicator
from src.analysis.chassis_fea_interface import ChassisModelConfig

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent


def _motif(theta_deg: float, length: float, h: float) -> tuple[list, np.ndarray, np.ndarray]:
    """Wall centerlines and lattice vectors, as in reentrant_wall_indicator."""
    th = math.radians(theta_deg)
    lc, ls = length * math.cos(th), length * math.sin(th)
    motif = [((0.0, 0.0), (0.0, h)), ((0.0, h), (lc, h - ls)), ((0.0, 0.0), (lc, ls))]
    return motif, np.array([lc, h - ls]), np.array([lc, ls - h])


def _cell_panel(ax: plt.Axes, theta: float, t: float, length: float, h: float, title: str, lang: str = "pt") -> None:
    th = math.radians(theta)
    ax_w, ax_h = 2 * length * math.cos(th), 2 * (h - length * math.sin(th))
    s, z = np.meshgrid(np.linspace(-ax_w, 2 * ax_w, 900), np.linspace(-0.6 * ax_h, 1.6 * ax_h, 900))
    solid = reentrant_wall_indicator(s, z, theta, t, length, h)
    ax.imshow(solid, origin="lower", extent=(s.min(), s.max(), z.min(), z.max()), cmap="Greys", vmin=0, vmax=1.6, alpha=0.9)
    ax.add_patch(plt.Rectangle((0, 0), ax_w, ax_h, fill=False, ls="--", lw=0.9, color="#1f4e79"))
    lc, ls = length * math.cos(th), length * math.sin(th)
    ax.annotate("", xy=(-0.9, h), xytext=(-0.9, 0), arrowprops={"arrowstyle": "<->", "color": "#C0392B", "lw": 1.0})
    ax.text(-1.3, h / 2, "$h$", color="#C0392B", ha="right", va="center", fontsize=10, bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.9})
    ax.annotate("", xy=(lc, ls), xytext=(0, 0), arrowprops={"arrowstyle": "<->", "color": "#C0392B", "lw": 1.0, "shrinkA": 0, "shrinkB": 0})
    ax.text(lc / 2 + 0.5, ls / 2 - 0.5, "$l$", color="#C0392B", fontsize=10, va="top", bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.9})
    ax.add_patch(Arc((0, 0), 5.0, 5.0, theta1=0, theta2=theta, color="#8E44AD", lw=1.2))
    ax.plot([0, 3.2], [0, 0], color="#8E44AD", lw=0.8, ls=":")
    ax.text(2.9 * math.cos(th / 2), 2.9 * math.sin(th / 2), r"$\theta$", color="#8E44AD", fontsize=10, bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.9})
    ax.annotate("$t$", xy=(0.5 * t, 0.75 * h), xytext=(0.35 * ax_w, 0.75 * h + 0.18 * ax_h), fontsize=10, bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.9},
                arrowprops={"arrowstyle": "->", "lw": 0.8})
    ax.set_title(title, fontsize=9)
    ax.set_xlim(-0.35 * ax_w, 1.55 * ax_w)
    ax.set_ylim(-0.45 * ax_h, 1.45 * ax_h)
    ax.set_aspect("equal")
    ax.set_xlabel("$x$ (largura do painel) [mm]" if lang == "pt" else "$x$ (panel width) [mm]")
    ax.set_ylabel("$z$ (eixo de lançamento) [mm]" if lang == "pt" else "$z$ (launch axis) [mm]")


def cell_figure(out_dir: Path) -> None:
    """Re-entrant cell of x0 (crossing) and of the h = 25 mm variant (non-crossing)."""
    x0 = json.loads((ROOT / "truth.json").read_text())["reference_cell_x0"]
    th, t, length, h = x0["theta_deg"], x0["t_mm"], x0["l_mm"], x0["h_mm"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 4.2))
    two_sin = 2 * math.sin(math.radians(th))
    _cell_panel(axes[0], th, t, length, h, f"(a) $\\mathbf{{x}}_0$: $h/l = {h / length:.3f}$ < $2\\sin\\theta = {two_sin:.3f}$\n(costelas cruzadas)".replace(".", "{,}"))
    _cell_panel(axes[1], th, t, length, 25.0, f"(b) $h = 25$ mm: $h/l = {25.0 / length:.3f}$ > $2\\sin\\theta$\n(célula não cruzada)".replace(".", "{,}"))
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"auxetic_cell_geometry.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> list:
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    faces = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    return [v[f] for f in faces]


def _panel_lines(theta: float, length: float, h: float, width: float, z0: float, z1: float) -> list:
    """Wall centerlines of the tiled cell clipped (by sampling) to the panel window [r, w - r] x [z0, z1]."""
    motif, a1, a2 = _motif(theta, length, h)
    segs = []
    for n1 in range(-12, 13):
        for n2 in range(-12, 13):
            for p0, p1 in motif:
                p, q = np.add(p0, n1 * a1 + n2 * a2), np.add(p1, n1 * a1 + n2 * a2)
                pts = np.linspace(p, q, 30)
                ok = (pts[:, 0] >= 0) & (pts[:, 0] <= width) & (pts[:, 1] >= z0) & (pts[:, 1] <= z1)
                if ok.sum() > 1:
                    segs.append(pts[ok][[0, -1]])
    return segs


def chassis_figure(out_dir: Path, lang: str = "pt") -> None:
    """Isometric layout of the FE chassis model with the x* panel pattern."""
    cfg = ChassisModelConfig()
    xs = json.loads((ROOT / "truth.json").read_text())["x_star"]
    w, hh, r, fh = cfg.width_mm, cfg.height_mm, cfg.rail_side_mm, cfg.frame_height_mm
    fig = plt.figure(figsize=(6.4, 5.6))
    ax = fig.add_subplot(projection="3d")
    rails = [b for x in (0, w - r) for y in (0, w - r) for b in _box(x, x + r, y, y + r, 0, hh)]
    ax.add_collection3d(Poly3DCollection(rails, facecolor="#9AA5B1", edgecolor="#2C3E50", lw=0.3, alpha=0.95))
    frames = []
    for z in (0, hh - fh):
        frames += _box(r, w - r, 0, cfg.panel_thickness_mm, z, z + fh) + _box(0, cfg.panel_thickness_mm, r, w - r, z, z + fh)
    ax.add_collection3d(Poly3DCollection(frames, facecolor="#C9D2DB", edgecolor="#2C3E50", lw=0.3, alpha=0.9))
    lines = _panel_lines(xs["theta_deg"], xs["length_l"], xs["height_h"], w - 2 * r, fh, hh - fh)
    ax.add_collection3d(Line3DCollection([[(r + p[0], 0, p[1]) for p in s] for s in lines], colors="#1f4e79", lw=0.6))
    ax.add_collection3d(Line3DCollection([[(0, r + p[0], p[1]) for p in s] for s in lines], colors="#1f4e79", lw=0.6))
    ax.set_xlim(0, w)
    ax.set_ylim(0, w)
    ax.set_zlim(0, hh)
    ax.set_box_aspect((w, w, hh))
    ax.view_init(elev=22, azim=-135)
    ax.set_xlabel("$x$ [mm]")
    ax.set_ylabel("$y$ [mm]")
    ax.set_zlabel("$z$ [mm]")
    notes = [f"Envelope 1U: {w:g} × {w:g} × {hh:g} mm".replace(".", ","),
             f"Trilhos maciços de {r:g} × {r:g} mm (4×) e quadros superior e inferior".replace(".", ","),
             f"Painéis de {cfg.panel_thickness_mm:g} mm com as células reentrantes do projeto x*".replace(".", ","),
             "Carga útil (pilha PC/104) fixada aos trilhos; painéis traseiros omitidos"] if lang == "pt" else [
             f"1U envelope: {w:g} x {w:g} x {hh:g} mm", f"Solid rails of {r:g} x {r:g} mm (4x), top and bottom frames",
             f"Panels of {cfg.panel_thickness_mm:g} mm with the re-entrant wall pattern of x*", "Rear panels omitted"]
    fig.text(0.08, 0.02, "\n".join(notes), fontsize=8, va="bottom")
    fig.subplots_adjust(bottom=0.2)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"cubesat_1u_isometric_assembly.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def envelope_figure(out_dir: Path) -> None:
    """Top and side views of the 1U envelope with the four contact rails and the dimensions of the CDS."""
    w, hz, rail = 100.0, 113.5, 8.5
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.4, 3.4), gridspec_kw={"width_ratios": [1, 1]})

    def dim(ax, p0, p1, text, offset, horizontal=True):
        """Dimension arrow from p0 to p1 with its label, shifted by ``offset`` away from the part."""
        (x0, y0), (x1, y1) = p0, p1
        d = (0, offset) if horizontal else (offset, 0)
        ax.annotate("", xy=(x1 + d[0], y1 + d[1]), xytext=(x0 + d[0], y0 + d[1]), arrowprops={"arrowstyle": "<->", "lw": 0.8})
        ax.text((x0 + x1) / 2 + d[0] * (1 if horizontal else 1.5), (y0 + y1) / 2 + d[1] * (1.6 if horizontal else 1), text,
                ha="center", va="center", fontsize=8, rotation=0 if horizontal else 90)

    ax1.add_patch(plt.Rectangle((0, 0), w, w, fill=False, lw=1.2))
    for x, y in ((0, 0), (w - rail, 0), (0, w - rail), (w - rail, w - rail)):
        ax1.add_patch(plt.Rectangle((x, y), rail, rail, color="0.55"))
    ax1.annotate("trilho\n$8{,}5 \\times 8{,}5$", xy=(rail, rail / 2), xytext=(w / 2, -22), ha="center", fontsize=8,
                 arrowprops={"arrowstyle": "->", "lw": 0.7})
    dim(ax1, (0, w), (w, w), "100,0", 9)
    dim(ax1, (0, 0), (0, w), "100,0", -12, horizontal=False)
    ax1.set(xlim=(-25, w + 10), ylim=(-35, w + 25), aspect="equal", title="Vista superior")

    ax2.add_patch(plt.Rectangle((0, 0), w, hz, fill=False, lw=1.2))
    for x in (0, w - rail):
        ax2.add_patch(plt.Rectangle((x, 0), rail, hz, color="0.55"))
    ax2.text(w / 2, hz / 2, "painéis\nlaterais", ha="center", va="center", fontsize=8)
    dim(ax2, (0, hz), (w, hz), "100,0", 9)
    dim(ax2, (0, 0), (0, hz), "113,5", -12, horizontal=False)
    ax2.set(xlim=(-25, w + 10), ylim=(-35, hz + 25), aspect="equal", title="Vista lateral")
    for ax in (ax1, ax2):
        ax.axis("off")
        ax.title.set_visible(True)
    ax1.set_title("Vista superior", fontsize=9)
    ax2.set_title("Vista lateral", fontsize=9)
    fig.text(0.5, 0.02, "Cotas em mm.", ha="center", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"interface_cubesat_deployer.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    out = Path(sys.argv[1])
    cell_figure(out)
    chassis_figure(out)
    envelope_figure(out)
    logger.info("Wrote the TCC schematics to %s", out)
