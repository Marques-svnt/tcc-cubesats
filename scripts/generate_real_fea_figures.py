"""Publication-grade figure generation from authentic 3D FEA, surrogate ensemble, and fatigue data.

Adheres strictly to the `academic-figures-plots` skill:
- Anti-collision labels with `adjustText`
- Okabe-Ito colorblind-safe palettes and dual-encoding (line styles + markers)
- Vector (.pdf) and 300+ DPI raster (.png) export
- Synchronization across all deliverable directories

x* is read from truth.json (production panel tensor). Usage:
    python -m scripts.generate_real_fea_figures                 # English, figures/ + sync
    python -m scripts.generate_real_fea_figures <out_dir> pt    # Portuguese parity/Pareto/PSD only
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from adjustText import adjust_text
from matplotlib.ticker import FuncFormatter

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("generate_real_fea_figures")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIGURES_DIR = PROJECT_ROOT / "figures"
DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Okabe-Ito color palette
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_GREEN = "#009E73"
C_YELLOW = "#F0E442"
C_PURPLE = "#CC79A7"
C_SKY = "#56B4E9"
C_DARK = "#222222"
TXT = {
    "en": {"fea": "FEA ", "sur": "Surrogate ", "parity_title": "Held-out test predictions of the 10 ensemble members (N = {n})",
           "doe": "3D FEA DoE designs ($N={n}$)", "front": "Non-dominated front (mass, $f_1$)", "xs": r"Selected design $\mathbf{{x}}^*$ (TOPSIS)",
           "limit": r"Minimum $f_1$ ($100\ \mathrm{Hz}$)", "mass": r"Chassis structural mass $m\ \mathrm{[kg]}$",
           "f1": r"Fundamental frequency $f_1\ \mathrm{[Hz]}$", "freq": "Frequency [Hz]", "psd": r"Acceleration PSD $\mathrm{[g^2/Hz]}$",
           "base": "NASA GEVS base", "payload": r"Payload at $\mathbf{{x}}^*$, FEA"},
    "pt": {"fea": "FEA ", "sur": "Metamodelo ", "parity_title": "Predições de teste dos 10 membros do conjunto (N = {n})",
           "doe": "Análises FEA do DoE ($N={n}$)", "front": "Fronteira não dominada (massa, $f_1$)", "xs": r"Projeto selecionado $\mathbf{{x}}^*$ (TOPSIS)",
           "limit": r"$f_1$ mínima ($100\ \mathrm{Hz}$)", "mass": r"Massa estrutural do chassi $m\ \mathrm{[kg]}$",
           "f1": r"Frequência fundamental $f_1\ \mathrm{[Hz]}$", "freq": "Frequência [Hz]", "psd": r"PSD de aceleração $\mathrm{[g^2/Hz]}$",
           "base": "Base NASA GEVS", "payload": r"Carga útil em $\mathbf{{x}}^*$, FEA"},
}


def _n(v: float, fmt: str, lang: str) -> str:
    """Number formatted with a decimal comma in Portuguese."""
    s = format(v, fmt)
    return s.replace(".", "{,}") if lang == "pt" else s


def _comma_axes(ax: plt.Axes, lang: str) -> None:
    if lang == "pt":
        for axis in (ax.xaxis, ax.yaxis):
            if axis.get_scale() == "linear":
                axis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}".replace(".", ",")))

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Computer Modern Roman", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "cm",
    "font.size": 8.5,
    "axes.labelsize": 9.0,
    "axes.titlesize": 9.5,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 8.0,
    "figure.titlesize": 10.0,
    "axes.linewidth": 0.75,
    "grid.linewidth": 0.5,
    "grid.alpha": 0.4,
    "lines.linewidth": 1.4,
    "lines.markersize": 5.0,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})


def generate_parity_plots(out_dir: Path = FIGURES_DIR, lang: str = "en") -> None:
    """Out-of-sample parity: each ensemble member predicts its own held-out 15% test split.

    The split of member ``seed`` is rebuilt exactly as in ``train_surrogate_model``
    (``np.random.seed(seed); np.random.permutation(N)``, 70/15/15).
    """
    import torch

    from src.neural.surrogate_model import CubeSatSurrogateResNet, SurrogateDatasetScaler
    from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset

    logger.info("Generating out-of-sample parity plots from the trained ensemble...")
    x, y = load_real_fea_dataset(DATA_DIR / "real_fea_chassis_doe.csv")
    n = len(x)
    n_train, n_val = int(n * 0.70), int(n * 0.15)
    ens_dir = DATA_DIR.parent.parent / "models" / "surrogate_ensemble"
    true, pred = [], []
    for pt in sorted(ens_dir.glob("member_*.pt")):
        seed = int(pt.stem.split("_")[1])
        np.random.seed(seed)
        test = np.random.permutation(n)[n_train + n_val:]
        sc = SurrogateDatasetScaler.load_json(pt.with_suffix(".json"))
        m = CubeSatSurrogateResNet(input_dim=5, output_dim=3, hidden_dim=64, num_blocks=2)
        m.load_state_dict(torch.load(pt, weights_only=True, map_location="cpu"))
        with torch.no_grad():
            pred.append(sc.inverse_transform_y(m.eval()(torch.from_numpy(sc.transform_x(x[test])).float()).numpy()))
        true.append(y[test])
    y_true, y_pred = np.vstack(true), np.vstack(pred)
    tx = TXT[lang]
    labels = [(r"$f_1$ [Hz]", C_BLUE), (r"$\sigma_{3\sigma}$ [MPa]", C_ORANGE), (r"$G_{\mathrm{rms}}$ [g]", C_GREEN)]
    # 5.2 in wide so that 8 pt text stays 8 pt when the journals place it at ~0.8 of the text width; no title inside (it goes in the caption)
    fig, axes = plt.subplots(1, 3, figsize=(5.2, 2.5), dpi=300)
    for j, (ax, (lab, col)) in enumerate(zip(axes, labels, strict=True)):
        t, q = y_true[:, j], y_pred[:, j]
        r2 = 1.0 - np.sum((t - q) ** 2) / np.sum((t - t.mean()) ** 2)
        lims = [min(t.min(), q.min()), max(t.max(), q.max())]
        ax.scatter(t, q, color=col, alpha=0.6, edgecolors="none", s=10)
        ax.plot(lims, lims, color=C_DARK, ls="--", lw=1.0)
        ax.set_xlabel(tx["fea"] + lab, fontsize=8)
        ax.set_ylabel(tx["sur"] + lab, fontsize=8)
        ax.set_title(rf"$R^2_{{\mathrm{{test}}}} = {_n(r2, '.3f', lang)}$", fontsize=8)
        ax.tick_params(labelsize=8)
        ax.grid(True, ls="--", alpha=0.4)
        _comma_axes(ax, lang)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"parity_plots.{ext}")
    plt.close(fig)
    logger.info("Saved out-of-sample parity plots.")


def generate_pareto_frontier(out_dir: Path = FIGURES_DIR, lang: str = "en") -> None:
    """Pareto plot of the 230 FEA designs (production C^H) with x* from truth.json (converged C^H)."""
    logger.info("Generating Pareto frontier plot...")
    tx = TXT[lang]
    df = pd.read_csv(DATA_DIR / "real_fea_chassis_doe.csv")
    fem = json.loads((PROJECT_ROOT / "truth.json").read_text(encoding="utf-8"))["x_star"]
    x_opt = {"f1": fem["first_natural_freq_hz"], "mass": fem["m_structural_kg"], "t": fem["transmissibility_ratio"]}

    fig, ax = plt.subplots(figsize=(5.0, 3.6), dpi=300)

    # Filter dominated points to draw Pareto front
    masses = df["m_structural_kg"].to_numpy()
    freqs = df["first_natural_freq_hz"].to_numpy()

    ax.scatter(masses, freqs, color=C_SKY, alpha=0.45, s=20, edgecolors="none", label=tx["doe"].format(n=len(df)))

    # Compute empirical 2D Pareto front (maximize f1, minimize mass)
    sorted_indices = np.argsort(masses)
    pareto_m = []
    pareto_f = []
    current_max_f = -1.0
    for idx in sorted_indices:
        if freqs[idx] > current_max_f:
            pareto_m.append(masses[idx])
            pareto_f.append(freqs[idx])
            current_max_f = freqs[idx]

    ax.plot(pareto_m, pareto_f, color=C_BLUE, lw=1.8, marker="s", markersize=4, label=tx["front"])

    # Mark optimal TOPSIS candidate
    ax.scatter(
        [x_opt["mass"]], [x_opt["f1"]],
        color=C_ORANGE, s=85, edgecolors=C_DARK, lw=1.2, zorder=10,
        marker="*", label=tx["xs"].format()
    )

    # Draw NASA GEVS minimum frequency threshold (90-100 Hz)
    ax.axhline(100.0, color="#C0392B", ls=":", lw=1.2, label=tx["limit"])

    # Label sits in the empty lower-right region so it never covers data points.
    ax.annotate(
        rf"$\mathbf{{x}}^*$: $f_1 = {_n(x_opt['f1'], '.2f', lang)}\ \mathrm{{Hz}}$" "\n"
        rf"$m = {_n(x_opt['mass'], '.4f', lang)}\ \mathrm{{kg}}$, $T = {_n(x_opt['t'], '.3f', lang)}$",
        xy=(x_opt["mass"], x_opt["f1"]), xytext=(0.228, 215),
        fontsize=8, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=C_DARK, lw=0.8),
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF3E0", edgecolor=C_ORANGE, alpha=0.95),
    )

    ax.set_xlabel(tx["mass"])
    ax.set_ylabel(tx["f1"])
    ax.grid(True, ls="--", alpha=0.45)
    ax.set_xlim(0.145, 0.295)
    ax.set_ylim(50, 1650)
    ax.legend(loc="upper left", framealpha=0.92, fontsize=8)
    _comma_axes(ax, lang)

    fig.tight_layout()
    out_png = out_dir / "pareto_frontier.png"
    out_pdf = out_dir / "pareto_frontier.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)
    logger.info("Saved Pareto frontier to %s and %s", out_png.name, out_pdf.name)


def generate_psd_gevs_vs_payload(out_dir: Path = FIGURES_DIR, lang: str = "en") -> None:
    """GEVS base PSD vs. the payload acceleration PSD computed by the chassis FEA at x* (guided rails, z)."""
    logger.info("Generating PSD comparison plot from the FEA output...")
    tx = TXT[lang]
    from src.analysis.nasa_gevs_utils import evaluate_nasa_gevs_psd

    d = json.loads((DATA_DIR / "artigo_I_psd_curves.json").read_text(encoding="utf-8"))["cases"]["guided_rails_z"]
    f = np.asarray(d["freq_hz"])
    base, pay = np.asarray(evaluate_nasa_gevs_psd(f)), np.asarray(d["payload_g2_hz"])
    g_base, g_pay = (float(np.sqrt(np.trapezoid(v, f))) for v in (base, pay))
    fig, ax = plt.subplots(figsize=(5.0, 3.4), dpi=300)
    ax.loglog(f, base, color="#C0392B", lw=1.6, label=rf"{tx['base']} (${_n(g_base, '.2f', lang)}$ $G_{{\mathrm{{rms}}}}$)")
    ax.loglog(f, pay, color=C_BLUE, lw=1.4,
              label=rf"{tx['payload'].format()} (${_n(g_pay, '.2f', lang)}$ $G_{{\mathrm{{rms}}}}$, $T = {_n(g_pay / g_base, '.3f', lang)}$)")
    ax.set_xlabel(tx["freq"])
    ax.set_ylabel(tx["psd"])
    ax.grid(True, which="both", ls="--", alpha=0.4)
    ax.legend(fontsize=8)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"psd_gevs_vs_payload_response.{ext}")
    plt.close(fig)
    logger.info("Saved FEA PSD comparison plot.")


def generate_spectral_fatigue_and_defects(out_dir: Path = FIGURES_DIR) -> None:
    """Spectral damage of x* (four methods, three stress levels) and Murakami limits, all read from truth.json (FUV v2.1)."""
    t = json.loads((PROJECT_ROOT / "truth.json").read_text(encoding="utf-8"))
    sf, c11 = t["stress_and_fatigue_x_star"], t["F1_C11_local_stress"]["cases"]["guided_rails|payload_1p0kg|x"]  # design case
    rve = c11["rve_localization"]["192"]
    keys = ("d_dirlik", "d_tovo_benasciutti", "d_narrowband", "d_steinberg")
    levels = {  # label -> (sigma_3sigma MPa, damages of the four methods)
        "Rails (homogenized, $z$)": (sf["sigma_3sigma_vm_mpa"], [sf[k] for k in keys]),
        "Strut, RVE ($x$)": (rve["local_sigma_3sigma_mpa"], [rve["fatigue_120s"][k] for k in keys]),
        r"Strut, bound $K_t\Sigma/\rho$ ($x$)": (c11["bound_kt_over_rho_sigma_3sigma_mpa"], [c11["fatigue_bound_120s"][k] for k in keys]),
    }
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.09, 4.3), dpi=300)
    methods = ["Dirlik", "Tovo-Benasciutti", "Narrow band", "Steinberg"]
    x = np.arange(len(methods))
    for i, ((lab, (_, d)), c) in enumerate(zip(levels.items(), (C_BLUE, C_GREEN, C_ORANGE), strict=True)):
        ax1.bar(x + (i - 1) * 0.27, d, width=0.27, color=c, edgecolor=C_DARK, lw=0.5, label=lab)
    ax1.axhline(0.25, color="#C0392B", ls="--", lw=1.0, label="$D = 0.25$ (practice)")
    ax1.set(yscale="log", ylim=(1e-17, 1.0), ylabel="Damage $D$ (120 s)", xticks=x)
    ax1.set_xticklabels(methods, rotation=30, ha="right", rotation_mode="anchor", fontsize=8)  # 15 deg let the long labels overlap
    ax1.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.4), ncol=2, frameon=False)  # inside, it covered the bars; -0.2 touched the rotated labels
    ax1.text(-0.12, 1.07, "(a)", transform=ax1.transAxes, fontsize=8)  # above the top tick label, not on it
    mur = sf["murakami"]
    size = np.linspace(20, 100, 100)
    for hv, ls_, c in (("HV100", "--", C_SKY), ("HV115", "-", C_BLUE), ("HV125", ":", C_DARK)):
        hv_val = float(hv[2:])
        ax2.plot(size, 1.43 * (hv_val + 120.0) / size ** (1.0 / 6.0), color=c, ls=ls_, lw=1.3, label=f"{hv_val:.0f} HV")
        assert abs(1.43 * (hv_val + 120.0) / 100 ** (1 / 6) - mur[hv]["fatigue_limit_mpa"]["100um"]) < 0.5
    for (lab, (s3, _)), c in zip(levels.items(), (C_BLUE, C_GREEN, C_ORANGE), strict=True):
        ax2.axhline(s3, color=c, ls="-.", lw=1.0, label=f"{lab}: {s3:.2f} MPa")
    ax2.set(xlabel=r"Defect size $\sqrt{\mathrm{area}}$ ($\mu$m)", ylabel="Stress (MPa)", xlim=(20, 100), ylim=(0, 240))
    ax2.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False)  # inside, it covered the curves
    ax2.text(-0.12, 1.07, "(b)", transform=ax2.transAxes, fontsize=8)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"sota_pareto_spectral_fatigue.{ext}", dpi=300)
    plt.close(fig)
    logger.info("Saved the spectral fatigue figure to %s", out_dir)


def main() -> None:
    """Executes all figure generation tasks and synchronizes across deliverables."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    generate_parity_plots()
    generate_pareto_frontier()
    generate_psd_gevs_vs_payload()
    generate_spectral_fatigue_and_defects()

    # Synchronize across all 8 target directories
    logger.info("Invoking sync_figures()...")
    from scripts.sync_all_figures import sync_figures
    sync_figures()
    logger.info("All publication figures successfully regenerated and synchronized.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 3:  # e.g. Entregas-finais/03-TCC-Graduacao-UESC/figuras pt
        out, language = Path(sys.argv[1]), sys.argv[2]
        generate_parity_plots(out, language)
        generate_pareto_frontier(out, language)
        generate_psd_gevs_vs_payload(out, language)
        if language == "en":
            generate_spectral_fatigue_and_defects(out)
    else:
        main()
