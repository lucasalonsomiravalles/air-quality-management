from datetime import timezone

import numpy as np
import pandas as pd

from src.data_processing.config import (
    HORIZONS,
    MIN_FORECAST_COMPLETE_ROWS,
    MODEL_NAMES,
    MODEL_VERSION,
    VALIDATION_ORIGINS,
)
from src.features.supervised import make_supervised_frame
from src.models.forecast_models import build_model


def build_forecasts(long: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    prediction_rows = []
    forecast_rows = []
    generation_time = pd.Timestamp.now(tz=timezone.utc).isoformat()

    for station_id in long["station_id"].drop_duplicates().sort_values():
        series = (
            long.loc[long["station_id"] == station_id, ["date", "pm10"]]
            .sort_values("date")
            .set_index("date")["pm10"]
            .asfreq("MS")
        )
        station_name = long.loc[long["station_id"] == station_id, "station"].iloc[0]

        for horizon in HORIZONS:
            frame = make_supervised_frame(series, horizon)
            feature_columns = [
                column for column in frame.columns
                if column not in {"target", "target_date", "seasonal_naive"}
            ]
            eligible = frame.dropna(subset=["target", "target_date", "seasonal_naive"])
            if len(eligible) < MIN_FORECAST_COMPLETE_ROWS:
                continue

            test_origins = eligible.index[-min(VALIDATION_ORIGINS, len(eligible) // 3):]
            for origin in test_origins:
                test = eligible.loc[origin]
                common = {
                    "station_id": station_id,
                    "station": station_name,
                    "horizon_months": horizon,
                    "origin_date": origin,
                    "target_date": test["target_date"],
                    "actual_pm10": test["target"],
                }
                prediction_rows.append({
                    **common,
                    "model": "naive_estacional",
                    "predicted_pm10": test["seasonal_naive"],
                })
                for model_name in MODEL_NAMES:
                    train = eligible.loc[
                        (eligible.index < origin)
                        & (eligible["target_date"] <= origin)
                    ]
                    if model_name == "random_forest":
                        train = train.dropna(subset=feature_columns)
                        test_features = test[feature_columns].dropna()
                        if len(test_features) != len(feature_columns):
                            continue
                    if len(train) < 48:
                        continue
                    model = build_model(model_name)
                    model.fit(train[feature_columns], train["target"])
                    predicted = float(model.predict(test[feature_columns].to_frame().T)[0])
                    prediction_rows.append({
                        **common,
                        "model": model_name,
                        "predicted_pm10": predicted,
                    })

            forecast_origins = frame.dropna(
                subset=feature_columns + ["seasonal_naive"]
            ).index
            if len(forecast_origins) == 0:
                continue
            forecast_origin = forecast_origins[-1]
            last_features = frame.loc[forecast_origin]
            final_train = eligible.loc[eligible["target_date"] <= forecast_origin]
            forecast_models = {
                "naive_estacional": float(last_features["seasonal_naive"]),
            }
            if len(final_train) >= 48:
                for model_name in MODEL_NAMES:
                    model_train = final_train
                    if model_name == "random_forest":
                        model_train = model_train.dropna(subset=feature_columns)
                        if last_features[feature_columns].isna().any():
                            continue
                    if len(model_train) < 48:
                        continue
                    model = build_model(model_name)
                    model.fit(model_train[feature_columns], model_train["target"])
                    forecast_models[model_name] = float(model.predict(
                        last_features[feature_columns].to_frame().T
                    )[0])

            station_backtest = pd.DataFrame([
                row for row in prediction_rows
                if row["station_id"] == station_id
                and row["horizon_months"] == horizon
            ])
            if station_backtest.empty:
                mae_scores = pd.Series(dtype=float)
                rmse_scores = pd.Series(dtype=float)
            else:
                mae_scores = station_backtest.groupby("model").apply(
                    lambda group: np.mean(np.abs(
                        group["actual_pm10"] - group["predicted_pm10"]
                    )),
                    include_groups=False,
                )
                rmse_scores = station_backtest.groupby("model").apply(
                    lambda group: np.sqrt(np.mean(
                        (group["actual_pm10"] - group["predicted_pm10"]) ** 2
                    )),
                    include_groups=False,
                )

            baseline_mae = mae_scores.get("naive_estacional", np.inf)
            baseline_rmse = rmse_scores.get("naive_estacional", np.inf)
            candidates = [
                model_name for model_name in MODEL_NAMES
                if mae_scores.get(model_name, np.inf) < baseline_mae
                and rmse_scores.get(model_name, np.inf) < baseline_rmse
            ]
            selected = min(
                candidates,
                key=lambda model_name: mae_scores[model_name],
            ) if candidates else "naive_estacional"
            forecast_rows.append({
                "station_id": station_id,
                "station": station_name,
                "origin_date": forecast_origin,
                "target_date": forecast_origin + pd.DateOffset(months=horizon),
                "horizon_months": horizon,
                "predicted_pm10": forecast_models[selected],
                "selected_model": selected,
                "model_version": MODEL_VERSION,
                "generated_at_utc": generation_time,
            })

    return pd.DataFrame(prediction_rows), pd.DataFrame(forecast_rows)
