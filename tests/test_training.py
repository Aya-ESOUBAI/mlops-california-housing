import pandas as pd

from src.training.train import build_models, subgroup_metrics


def test_build_models_contains_three_models():
    config = {
        "data": {"random_state": 42},
        "models": {
            "random_forest": {"n_estimators": 10, "max_depth": 5, "min_samples_leaf": 2, "n_jobs": 1},
            "gradient_boosting": {"n_estimators": 10, "learning_rate": 0.05, "max_depth": 3},
        },
    }
    assert set(build_models(config)) == {"linear_regression", "random_forest", "gradient_boosting"}


def test_subgroup_metrics():
    frame = pd.DataFrame({
        "HouseAge": [20, 40],
        "MedHouseVal": [2.0, 3.0],
    })
    metrics = subgroup_metrics(frame, [1.8, 3.2], 30)
    assert abs(metrics["recent_mae"] - 0.2) < 1e-12
    assert abs(metrics["old_mae"] - 0.2) < 1e-12
