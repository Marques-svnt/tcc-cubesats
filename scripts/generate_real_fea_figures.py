"""Publication-grade figure generation from authentic 3D FEA, surrogate ensemble, and fatigue data.

Adheres strictly to the `academic-figures-plots` skill:
- Anti-collision labels with `adjustText`
- Okabe-Ito colorblind-safe palettes and dual-encoding (line styles + markers)
- Vector (.pdf) and 300+ DPI raster (.png) export
- Synchronization across all deliverable directories
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from adjustText import adjust_text
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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


def generate_parity_plots() -> None:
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
    labels = [(r"$f_1$ [Hz]", C_BLUE), (r"$\sigma_{3\sigma}$ [MPa]", C_ORANGE), (r"$G_{\mathrm{rms}}$ [g]", C_GREEN)]
    fig, axes = plt.subplots(1, 3, figsize=(7.09, 2.6), dpi=300)
    for j, (ax, (lab, col)) in enumerate(zip(axes, labels, strict=True)):
        t, q = y_true[:, j], y_pred[:, j]
        r2 = 1.0 - np.sum((t - q) ** 2) / np.sum((t - t.mean()) ** 2)
        lims = [min(t.min(), q.min()), max(t.max(), q.max())]
        ax.scatter(t, q, color=col, alpha=0.6, edgecolors="none", s=14)
        ax.plot(lims, lims, color=C_DARK, ls="--", lw=1.0)
        ax.set_xlabel("FEA " + lab)
        ax.set_ylabel("Surrogate " + lab)
        ax.set_title(rf"$R^2_{{\mathrm{{test}}}} = {r2:.3f}$", fontsize=8)
        ax.grid(True, ls="--", alpha=0.4)
    fig.suptitle(f"Held-out test predictions of the 10 ensemble members (N = {len(y_true)})", fontsize=8.5)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES_DIR / f"parity_plots.{ext}")
    plt.close(fig)
    logger.info("Saved out-of-sample parity plots.")


def generate_pareto_frontier() -> None:
    """Generates Pareto frontier from authentic FEA DoE and TOPSIS optimal candidate."""
    logger.info("Generating Pareto frontier plot...")
    doe_path = DATA_DIR / "real_fea_chassis_doe.csv"
    val_path = DATA_DIR / "t06_optimization_validation.json"

    if not doe_path.exists():
        logger.warning("DoE file not found: %s", doe_path)
        return

    df = pd.read_csv(doe_path)
    
    # Load optimal candidate
    x_opt = {"f1": 868.79, "mass": 0.169, "t": 1.092, "theta": 48.56}
    if val_path.exists():
        with open(val_path, "r", encoding="utf-8") as f:
            v_data = json.load(f)
            fem = v_data.get("scikit_fem_16x32", {})
            x_opt["f1"] = fem.get("first_natural_freq_hz", x_opt["f1"])
            x_opt["mass"] = fem.get("m_structural_kg", x_opt["mass"])
            x_opt["t"] = fem.get("transmissibility_ratio", x_opt["t"])

    fig, ax = plt.subplots(figsize=(5.0, 3.6), dpi=300)

    # Filter dominated points to draw Pareto front
    masses = df["m_structural_kg"].to_numpy()
    freqs = df["first_natural_freq_hz"].to_numpy()

    ax.scatter(masses, freqs, color=C_SKY, alpha=0.45, s=20, edgecolors="none", label="3D FEA DoE Designs ($N=230$)")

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

    ax.plot(pareto_m, pareto_f, color=C_BLUE, lw=1.8, marker="s", markersize=4, label="Non-Dominated Pareto Front")

    # Mark optimal TOPSIS candidate
    ax.scatter(
        [x_opt["mass"]], [x_opt["f1"]],
        color=C_ORANGE, s=85, edgecolors=C_DARK, lw=1.2, zorder=10,
        marker="*", label=rf"Optimal Compromise $\mathbf{{x}}^*$ (TOPSIS)"
    )

    # Draw NASA GEVS minimum frequency threshold (90-100 Hz)
    ax.axhline(100.0, color="#C0392B", ls=":", lw=1.2, label=r"NASA GEVS Lower Limit ($100\ \mathrm{Hz}$)")

    texts = [
        ax.text(
            x_opt["mass"] + 0.005, x_opt["f1"] + 25,
            rf"$\mathbf{{x}}^*$: $f_1 = {x_opt['f1']:.1f}\ \mathrm{{Hz}}$" "\n"
            rf"$m = {x_opt['mass']:.3f}\ \mathrm{{kg}}$, $T = {x_opt['t']:.2f}$",
            fontsize=7.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF3E0", edgecolor=C_ORANGE, alpha=0.92)
        )
    ]
    adjust_text(texts, ax=ax, arrowprops=dict(arrowstyle="->", color=C_DARK, lw=0.8))

    ax.set_xlabel(r"Chassis Structural Mass $m_{\mathrm{struct}}\ \mathrm{[kg]}$")
    ax.set_ylabel(r"Fundamental Natural Frequency $f_1\ \mathrm{[Hz]}$")
    ax.set_title(r"Multiobjective Structural Optimization: Stiffness vs. Mass")
    ax.grid(True, ls="--", alpha=0.45)
    ax.set_xlim(0.145, 0.295)
    ax.set_ylim(50, 1650)
    ax.legend(loc="upper left", framealpha=0.92, fontsize=7.2)

    fig.tight_layout()
    out_png = FIGURES_DIR / "pareto_frontier.png"
    out_pdf = FIGURES_DIR / "pareto_frontier.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)
    logger.info("Saved Pareto frontier to %s and %s", out_png.name, out_pdf.name)


def generate_psd_gevs_vs_payload() -> None:
    """GEVS base PSD vs. the payload acceleration PSD computed by the chassis FEA at x*."""
    logger.info("Generating PSD comparison plot from the FEA output...")
    d = json.loads((DATA_DIR / "spectral_fatigue_and_murakami_results.json").read_text(encoding="utf-8"))
    f = np.asarray(d["psd"]["freq_hz"])
    base, pay = np.asarray(d["psd"]["base_g2_hz"]), np.asarray(d["psd"]["payload_g2_hz"])
    g_base, g_pay = (float(np.sqrt(np.trapezoid(v, f))) for v in (base, pay))
    fig, ax = plt.subplots(figsize=(5.0, 3.4), dpi=300)
    ax.loglog(f, base, color="#C0392B", lw=1.6, label=rf"NASA GEVS base ({g_base:.2f} $G_{{\mathrm{{rms}}}}$)")
    ax.loglog(f, pay, color=C_BLUE, lw=1.4, label=rf"Payload at $\mathbf{{x}}^*$, FEA ({g_pay:.2f} $G_{{\mathrm{{rms}}}}$, $T = {g_pay / g_base:.3f}$)")
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel(r"Acceleration PSD $\mathrm{[g^2/Hz]}$")
    ax.grid(True, which="both", ls="--", alpha=0.4)
    ax.legend(fontsize=7.5)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES_DIR / f"psd_gevs_vs_payload_response.{ext}")
    plt.close(fig)
    logger.info("Saved FEA PSD comparison plot.")


def generate_spectral_fatigue_and_defects() -> None:
    """Generates spectral fatigue comparison and Murakami defect sensitivity curves."""
    logger.info("Generating spectral fatigue and Murakami curves...")
    fatigue_path = DATA_DIR / "spectral_fatigue_and_murakami_results.json"
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.09, 3.2), dpi=300)

    # Subplot 1: Spectral Fatigue Basquin Damage Across Methods
    methods = ["Dirlik", "Tovo-Benasciutti", "Narrowband", "Steinberg"]
    # 120s cumulative damage at x*
    fat = json.loads(fatigue_path.read_text(encoding="utf-8"))["spectral_fatigue_120s"]
    damages = [fat["d_dirlik"], fat["d_tovo_benasciutti"], fat["d_narrowband"], fat["d_steinberg"]]
    colors = [C_BLUE, C_GREEN, C_ORANGE, C_PURPLE]
    
    bars = ax1.bar(methods, damages, color=colors, width=0.55, edgecolor=C_DARK, lw=0.8)
    ax1.set_yscale("log")
    ax1.set_ylim(1e-16, 1.0)
    ax1.axhline(0.25, color="#C0392B", ls="--", lw=1.2, label=r"NASA Limit ($D_{\mathrm{allow}} = 0.25$)")
    ax1.set_ylabel(r"120 s Cumulative Damage $D$")
    ax1.set_title(r"(a) Spectral Fatigue Benchmark ($\mathbf{x}^*$)")
    ax1.grid(True, which="both", ls="--", alpha=0.4)
    ax1.tick_params(axis="x", rotation=15)
    ax1.legend(loc="upper right", fontsize=7.2, framealpha=0.9)

    for bar, d_val in zip(bars, damages):
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0, d_val * 2.5,
            f"{d_val:.2e}", ha="center", va="bottom", fontsize=7.0, rotation=0
        )

    # Subplot 2: Murakami Defect Tolerance Limit
    sqrt_area = np.linspace(20, 100, 100)
    # Murakami formula: sigma_w = 1.43 * (HV + 120) / (sqrt_area)^(1/6)
    sigma_w_100 = 1.43 * (100.0 + 120.0) / (sqrt_area ** (1.0 / 6.0))
    sigma_w_115 = 1.43 * (115.0 + 120.0) / (sqrt_area ** (1.0 / 6.0))
    sigma_w_120 = 1.43 * (120.0 + 120.0) / (sqrt_area ** (1.0 / 6.0))

    ax2.plot(sqrt_area, sigma_w_100, color=C_SKY, ls="--", lw=1.3, label=r"$HV = 100\ \mathrm{HV}$ (Conservative)")
    ax2.plot(sqrt_area, sigma_w_115, color=C_BLUE, ls="-", lw=1.8, label=r"$HV = 115\ \mathrm{HV}$ (Nominal as-built)")
    ax2.plot(sqrt_area, sigma_w_120, color=C_DARK, ls=":", lw=1.3, label=r"$HV = 120\ \mathrm{HV}$ (Upper bound)")

    # Operational stress levels
    ax2.axhline(1.72, color=C_GREEN, ls="-.", lw=1.2, label=r"Macro Stress $\sigma_{3\sigma} = 1.72\ \mathrm{MPa}$")
    ax2.axhline(8.60, color=C_ORANGE, ls="--", lw=1.2, label=r"Local Bound $\sigma_{\mathrm{peak}} \leq 8.60\ \mathrm{MPa}$ ($K_t \leq 5$)")

    ax2.set_xlabel(r"Internal Defect Size $\sqrt{\mathrm{area}}\ \mathrm{[\mu m]}$")
    ax2.set_ylabel(r"Fatigue Strength Limit $\sigma_w\ \mathrm{[MPa]}$")
    ax2.set_title(r"(b) Murakami Defect Tolerance (AlSi10Mg)")
    ax2.grid(True, ls="--", alpha=0.4)
    ax2.set_xlim(20, 100)
    ax2.set_ylim(0, 240)
    ax2.legend(loc="center right", fontsize=6.8, framealpha=0.92)

    fig.tight_layout()
    out_png = FIGURES_DIR / "sota_pareto_spectral_fatigue.png"
    out_pdf = FIGURES_DIR / "sota_pareto_spectral_fatigue.pdf"
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close(fig)
    logger.info("Saved spectral fatigue plot to %s and %s", out_png.name, out_pdf.name)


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
    main()
