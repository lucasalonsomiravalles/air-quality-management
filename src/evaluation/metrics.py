import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def calculate_model_metrics(predictions: pd.DataFrame) -> list[dict]:
    metrics = []
    if predictions.empty:
        return metrics
    for (station_id, station, horizon, model_name), group in predictions.groupby(
        ["station_id", "station", "horizon_months", "model"]
    ):
        metrics.append({
            "station_id": station_id,
            "station": station,
            "horizon_months": horizon,
            "model": model_name,
            "test_months": len(group),
            "mae": mean_absolute_error(group["actual_pm10"], group["predicted_pm10"]),
            "rmse": mean_squared_error(group["actual_pm10"], group["predicted_pm10"]) ** 0.5,
            "r2": r2_score(group["actual_pm10"], group["predicted_pm10"])
            if len(group) > 1 else np.nan,
            "model_version": "astur-air-1.0.0",
            "validation": "expanding_walk_forward_purged",
        })
    return metrics
