"""Unit tests for the Physics-Guided ResNet surrogate model (src/neural/surrogate_model.py)."""

from pathlib import Path

import numpy as np
import pytest
import torch
from hypothesis import given, settings
from hypothesis import strategies as st

from src.neural.surrogate_model import (
    CubeSatSurrogateResNet,
    MLPSurrogate,
    PhysicsGuidedLoss,
    SurrogateDatasetScaler,
    compute_regression_metrics,
    fit_scaler_from_data,
)


def test_surrogate_resnet_architecture_and_forward() -> None:
    """Verifies tensor shapes and forward pass through residual layers."""
    model = CubeSatSurrogateResNet(input_dim=5, output_dim=3, hidden_dim=64, num_blocks=2)
    batch_size = 12
    x = torch.randn(batch_size, 5)

    y = model(x)
    assert y.shape == (batch_size, 3)
    assert not torch.isnan(y).any()
    assert not torch.isinf(y).any()

    # Test predict_with_transmissibility
    y_full = model.predict_with_transmissibility(x)
    assert y_full.shape == (batch_size, 4)
    # Check that T == Grms / 14.1
    grms = y_full[:, 2]
    t_ratio = y_full[:, 3]
    assert torch.allclose(t_ratio, grms / 14.1, atol=1e-5)


def test_mlp_surrogate_architecture_and_forward() -> None:
    """Verifies forward pass through standard dense MLP."""
    mlp = MLPSurrogate(input_dim=5, output_dim=3, hidden_dim=64, num_layers=3)
    batch_size = 8
    x = torch.randn(batch_size, 5)
    y = mlp(x)
    assert y.shape == (batch_size, 3)
    assert not torch.isnan(y).any()


def test_physics_guided_loss_components() -> None:
    """Verifies that physics-guided loss computes valid gradients and breakdown."""
    criterion = PhysicsGuidedLoss(lambda_phys=0.2, lambda_mono=0.1)

    batch_size = 16
    x_inputs = torch.randn(batch_size, 5)
    y_true = torch.randn(batch_size, 4)
    y_pred = torch.randn(batch_size, 4, requires_grad=True)

    loss, breakdown = criterion(y_pred, y_true, x_inputs)

    assert loss.item() > 0.0
    assert "loss_total" in breakdown
    assert "loss_mse" in breakdown
    assert "loss_positivity" in breakdown
    assert "loss_mono" in breakdown

    # Verify backpropagation
    loss.backward()
    assert y_pred.grad is not None
    assert not torch.isnan(y_pred.grad).any()


def test_surrogate_dataset_scaler_roundtrip(tmp_path: Path) -> None:
    """Verifies Z-score transformation, inverse transformation, and JSON persistence."""
    np.random.seed(42)
    x = np.random.uniform(10.0, 50.0, size=(40, 5)).astype(np.float32)
    y = np.random.uniform(100.0, 1000.0, size=(40, 4)).astype(np.float32)

    scaler = fit_scaler_from_data(x, y)

    # Transform and inverse transform
    x_norm = scaler.transform_x(x)
    x_recovered = scaler.inverse_transform_x(x_norm)
    assert np.allclose(x, x_recovered, atol=1e-5)

    y_norm = scaler.transform_y(y)
    y_recovered = scaler.inverse_transform_y(y_norm)
    assert np.allclose(y, y_recovered, atol=1e-5)

    # Save and load JSON
    json_path = tmp_path / "scaler.json"
    scaler.save_json(json_path)
    loaded_scaler = SurrogateDatasetScaler.load_json(json_path)

    assert np.allclose(scaler.x_mean, loaded_scaler.x_mean)
    assert np.allclose(scaler.y_std, loaded_scaler.y_std)


def test_compute_regression_metrics() -> None:
    """Verifies computation of R^2 and NRMSE metrics."""
    y_true = np.array([[100.0, 50.0], [200.0, 70.0], [300.0, 90.0]], dtype=np.float32)
    # Perfect predictions
    metrics_perfect = compute_regression_metrics(y_true, y_true)
    assert pytest.approx(metrics_perfect["r2_mean"], rel=1e-3) == 1.0
    assert pytest.approx(metrics_perfect["nrmse_mean_percent"], rel=1e-3) == 0.0

    # Perturbed predictions
    y_pred = y_true + np.array([[2.0, -1.0], [-1.0, 2.0], [1.0, -1.0]], dtype=np.float32)
    metrics_perturbed = compute_regression_metrics(y_true, y_pred)
    assert 0.95 <= metrics_perturbed["r2_mean"] < 1.0
    assert metrics_perturbed["nrmse_mean_percent"] < 5.0


def test_surrogate_single_inference_latency() -> None:
    """Verifies that single evaluation runs with low latency (< 5 ms)."""
    import time

    model = CubeSatSurrogateResNet(input_dim=5, output_dim=4, hidden_dim=64, num_blocks=2)
    model.eval()

    sample = torch.randn(1, 5)
    with torch.no_grad():
        # Warmup
        _ = model(sample)

        t0 = time.perf_counter()
        for _ in range(200):
            _ = model(sample)
        t1 = time.perf_counter()

    avg_ms = ((t1 - t0) / 200) * 1000.0
    assert avg_ms < 5.0, f"Inference took {avg_ms:.3f} ms, expected < 5.0 ms"


@given(
    rho_phys=st.floats(min_value=0.05, max_value=0.95, allow_nan=False),
    rho_mean=st.floats(min_value=0.10, max_value=0.80, allow_nan=False),
    rho_std=st.floats(min_value=0.01, max_value=0.30, allow_nan=False),
)
@settings(max_examples=50, deadline=None)
def test_property_physics_loss_unscales_z_scored_density(
    rho_phys: float, rho_mean: float, rho_std: float
) -> None:
    """Invariant: the loss recovers physical rho_rel from its Z-score (no clipping of negative z)."""
    criterion = PhysicsGuidedLoss(rho_mean=rho_mean, rho_std=rho_std)
    x_in = torch.zeros(1, 5)
    x_in[0, 4] = (rho_phys - rho_mean) / rho_std
    recovered = criterion.physical_relative_density(x_in)
    assert torch.allclose(recovered, torch.tensor([[rho_phys]]), atol=1e-5)


def test_train_surrogate_three_way_split_is_disjoint_and_leak_free() -> None:
    """Invariant: 70/15/15 split (175/37/38 for N=250), disjoint indices, checkpoint chosen on Val only."""
    from src.neural.surrogate_model import train_surrogate_model

    rng = np.random.default_rng(0)
    x = rng.uniform(0.1, 1.0, size=(250, 5)).astype(np.float32)
    y = np.stack([500.0 + 300.0 * x[:, 4], 100.0 * x[:, 1], 5.0 * x[:, 0]], axis=1).astype(
        np.float32
    )

    _, _, history = train_surrogate_model(x, y, epochs=3, batch_size=32, random_seed=1)

    split = history["split_indices"]
    tr, va, te = (set(split[k]) for k in ("train", "val", "test"))
    assert (len(tr), len(va), len(te)) == (175, 37, 38)
    assert tr.isdisjoint(va) and tr.isdisjoint(te) and va.isdisjoint(te)
    assert history["checkpoint_selected_on"] == "val"
    assert history["best_epoch"] == int(np.argmin(history["val_loss"])) + 1
    assert "r2_mean" in history["final_test_metrics"]


def test_load_real_fea_dataset_orders_features_and_targets(tmp_path: Path) -> None:
    """The real-FEA loader validates the CSV and returns x=[theta,t,l,h,rho], y=[f1,sigma,grms]."""
    import pandas as pd

    from src.neural.train_and_evaluate_surrogate import load_real_fea_dataset

    row = {
        "theta_deg": 60.0,
        "thickness_t": 0.8,
        "length_l": 6.0,
        "height_h": 15.0,
        "relative_density": 0.4,
        "relative_density_voxel": 0.35,
        "is_dfam_valid": True,
        "m_structural_kg": 0.19,
        "first_natural_freq_hz": 700.0,
        "peak_3sigma_stress_mpa": 1.5,
        "payload_grms": 15.0,
        "transmissibility_ratio": 15.0 / 14.1,
        "effective_mass_z_captured": 0.8,
        "execution_mode": "scikit_fem_p2",
    }
    csv = tmp_path / "doe.csv"
    pd.DataFrame([row, {**row, "theta_deg": 70.0}]).to_csv(csv, index=False)
    x, y = load_real_fea_dataset(csv)
    assert x.shape == (2, 5) and y.shape == (2, 3)
    assert np.allclose(x[1], [70.0, 0.8, 6.0, 15.0, 0.4]) and np.allclose(y[0], [700.0, 1.5, 15.0])


def test_surrogate_ensemble_is_mean_of_member_physical_predictions() -> None:
    """Each member keeps its own scaler; the ensemble averages predictions in physical units and
    plugs into code that applies a scaler, through an identity scaler."""
    from src.neural.surrogate_model import SurrogateEnsemble

    rng = np.random.default_rng(0)
    members = []
    for k in range(2):
        x = rng.uniform(1.0, 2.0, size=(20, 5)).astype(np.float32) * (k + 1)
        y = rng.uniform(100.0, 200.0, size=(20, 3)).astype(np.float32)
        members.append(
            (CubeSatSurrogateResNet(input_dim=5, output_dim=3).eval(), fit_scaler_from_data(x, y))
        )
    ens = SurrogateEnsemble(members).eval()
    x_raw = rng.uniform(1.0, 3.0, size=(4, 5)).astype(np.float32)
    with torch.no_grad():
        expected = np.mean(
            [
                s.inverse_transform_y(m(torch.from_numpy(s.transform_x(x_raw)).float()).numpy())
                for m, s in members
            ],
            axis=0,
        )
        ident = ens.identity_scaler()
        got = ident.inverse_transform_y(
            ens(torch.from_numpy(ident.transform_x(x_raw)).float()).numpy()
        )
    assert np.allclose(got, expected, rtol=1e-5)
