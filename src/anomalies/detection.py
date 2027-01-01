import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(long: pd.DataFrame) -> pd.DataFrame:
    records = []
    for _, group in long.dropna(subset=["pm10"]).groupby("station_id"):
        group = group.sort_values("date").copy()
        values = group["pm10"]
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        group["iqr_global"] = (
            (values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)
        )
        std = values.std(ddof=0)
        group["zscore_global"] = (values - values.mean()) / std if std else 0.0
        group["zscore_global_flag"] = group["zscore_global"].abs() >= 3

        month_groups = group.groupby("month")["pm10"]
        month_q1 = month_groups.transform(lambda column: column.quantile(0.25))
        month_q3 = month_groups.transform(lambda column: column.quantile(0.75))
        month_iqr = month_q3 - month_q1
        group["iqr_seasonal"] = (
            (values < month_q1 - 1.5 * month_iqr)
            | (values > month_q3 + 1.5 * month_iqr)
        )
        month_mean = month_groups.transform("mean")
        month_std = month_groups.transform("std").replace(0, np.nan)
        group["zscore_seasonal"] = ((values - month_mean) / month_std).fillna(0.0)
        group["zscore_seasonal_flag"] = group["zscore_seasonal"].abs() >= 3
        group["isolation_forest_flag"] = False
        if len(group) >= 36:
            month_radians = 2 * np.pi * group["month"] / 12
            features = pd.DataFrame({
                "pm10": values,
                "month_sin": np.sin(month_radians),
                "month_cos": np.cos(month_radians),
            }, index=group.index)
            flags = IsolationForest(
                contamination=0.03,
                random_state=42,
                n_estimators=150,
            ).fit_predict(features)
            group["isolation_forest_flag"] = flags == -1
        group["any_anomaly_flag"] = group[
            [
                "iqr_global",
                "zscore_global_flag",
                "iqr_seasonal",
                "zscore_seasonal_flag",
                "isolation_forest_flag",
            ]
        ].any(axis=1)
        records.append(group)

    scored = pd.concat(records, ignore_index=True)
    return scored.loc[scored["any_anomaly_flag"]].copy()
