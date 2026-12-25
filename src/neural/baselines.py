"""F3 / C16: classical surrogate baselines (GP, RF, PRS) and calibration helpers.

Every baseline is fitted on the Train split and its hyperparameters are chosen on the Validation
split only (summed RMSE of the Train-standardized targets); the Test split never enters here.
"""

import logging
import warnings
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

logger = logging.getLogger(__name__)


def regime_feature(x: np.ndarray) -> np.ndarray:
    """Strut-crossing margin h/l - 2 sin(theta) of rows [theta_deg, t, l, h, ...] (0 on the regime boundary)."""
    x = np.asarray(x, dtype=np.float64)
    return x[:, 3] / x[:, 2] - 2.0 * np.sin(np.radians(x[:, 0]))


@dataclass
class FittedBaseline:
    """Fitted baseline in physical units: ``predict`` returns (mean, standard deviation)."""

    name: str
    x_scaler: StandardScaler
    y_mean: np.ndarray
    y_std: np.ndarray
    models: list[Any]
    hyperparameters: dict[str, Any]

    def predict(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Mean and predictive std (GP posterior, RF tree spread, zero for PRS) per target."""
        z = self.x_scaler.transform(np.asarray(x, dtype=np.float64))
        if self.name == "gp":
            out = [m.predict(z, return_std=True) for m in self.models]
            mu, sd = np.column_stack([o[0] for o in out]), np.column_stack([o[1] for o in out])
        elif self.name == "rf":
            trees = np.stack([t.predict(z) for t in self.models[0].estimators_])
            mu, sd = trees.mean(axis=0), trees.std(axis=0)
        else:
            mu = self.models[0].predict(z)
            sd = np.zeros_like(mu)
        return mu * self.y_std + self.y_mean, sd * self.y_std


def _candidates(name: str, d: int, n_out: int, seed: int) -> list[tuple[dict, Any]]:
    """(hyperparameters, factory) grid for each baseline."""
    if name == "gp":

        def gp(nu: float):
            base = (
                RBF(np.ones(d), (1e-2, 1e5))
                if np.isinf(nu)
                else Matern(np.ones(d), (1e-2, 1e5), nu=nu)
            )
            k = ConstantKernel(1.0, (1e-3, 1e5)) * base + WhiteKernel(1e-3, (1e-10, 1.0))
            return lambda: [
                GaussianProcessRegressor(k, n_restarts_optimizer=3, random_state=seed)
                for _ in range(n_out)
            ]

        return [({"kernel": "matern", "nu": nu}, gp(nu)) for nu in (1.5, 2.5)] + [
            ({"kernel": "rbf"}, gp(np.inf))
        ]
    if name == "rf":
        return [
            (
                {"min_samples_leaf": leaf, "max_features": mf},
                lambda leaf=leaf, mf=mf: [
                    RandomForestRegressor(
                        500, min_samples_leaf=leaf, max_features=mf, random_state=seed, n_jobs=1
                    )
                ],
            )
            for leaf in (1, 2, 4)
            for mf in (1.0, 0.5)
        ]
    if name == "prs":
        return [
            (
                {"degree": deg, "ridge_alpha": a},
                lambda deg=deg, a=a: [
                    make_pipeline(PolynomialFeatures(deg), StandardScaler(), Ridge(alpha=a))
                ],
            )
            for deg in (1, 2, 3)
            for a in (1e-8, 1e-4, 1e-2, 1.0)
        ]
    raise ValueError(f"Unknown baseline {name!r}.")


def fit_baseline(
    name: str,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    seed: int = 0,
) -> FittedBaseline:
    """Fits 'gp', 'rf' or 'prs' on Train and keeps the hyperparameters with the lowest Validation RMSE.

    Args:
        name: Baseline identifier.
        x_train: Train inputs (N, D).
        y_train: Train targets (N, K).
        x_val: Validation inputs used for hyperparameter selection only.
        y_val: Validation targets.
        seed: Random state of the stochastic estimators.

    Returns:
        The selected :class:`FittedBaseline`.
    """
    xs = StandardScaler().fit(np.asarray(x_train, dtype=np.float64))
    y_mean, y_std = y_train.mean(axis=0), np.maximum(y_train.std(axis=0), 1e-12)
    zx, zy = xs.transform(x_train), (y_train - y_mean) / y_std
    best: tuple[float, FittedBaseline] | None = None
    for hp, factory in _candidates(name, zx.shape[1], zy.shape[1], seed):
        models = factory()
        with warnings.catch_warnings(
            record=True
        ) as caught:  # GP hyperparameters on a bound: counted, not hidden
            warnings.simplefilter("always", ConvergenceWarning)
            if len(models) == 1:
                models[0].fit(zx, zy)
            else:
                for k, m in enumerate(models):
                    m.fit(zx, zy[:, k])
        n_conv = sum(issubclass(w.category, ConvergenceWarning) for w in caught)
        cand = FittedBaseline(
            name, xs, y_mean, y_std, models, {**hp, "convergence_warnings": n_conv}
        )
        rmse = float(np.sqrt((((cand.predict(x_val)[0] - y_val) / y_std) ** 2).mean(axis=0)).sum())
        if best is None or rmse < best[0]:
            best = (rmse, cand)
    assert best is not None
    logger.info(
        "Baseline %s selected on validation: %s (val RMSE %.4f)",
        name,
        best[1].hyperparameters,
        best[0],
    )
    return best[1]


def interval_coverage(y: np.ndarray, mu: np.ndarray, sd: np.ndarray, k: float) -> np.ndarray:
    """Fraction of rows with |y - mu| <= k sd, per target column."""
    return (np.abs(np.asarray(y) - np.asarray(mu)) <= k * np.asarray(sd)).mean(axis=0)


def conformal_quantile(
    y: np.ndarray, mu: np.ndarray, sd: np.ndarray, alpha: float = 0.05
) -> np.ndarray:
    """Split-conformal multiplier per target: the ceil((n + 1)(1 - alpha))-th smallest |y - mu| / sd on a calibration set.

    ``mu +- q sd`` then covers a new exchangeable point with probability >= 1 - alpha (Vovk et al. 2005;
    Lei et al. 2018, normalized scores). Raises if the calibration set is too small for the requested alpha.
    """
    r = np.abs(np.asarray(y, dtype=np.float64) - mu) / np.maximum(
        np.asarray(sd, dtype=np.float64), 1e-12
    )
    k = int(np.ceil((len(r) + 1) * (1.0 - alpha)))
    if k > len(r):
        raise ValueError(f"{len(r)} calibration points are too few for alpha = {alpha}")
    return np.sort(r, axis=0)[k - 1]
