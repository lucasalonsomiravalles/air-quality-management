from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.ensemble import IsolationForest
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scipy.stats import kendalltau, linregress, spearmanr, theilslopes


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data" / "raw" / "pm10_asturias.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
PREDICTIONS_DIR = ROOT / "data" / "predictions"

DISPLAY_NAMES = {
    "aviles_llano": "Avilés-Llano Ponte",
    "aviles_llaranes": "Avilés-Llaranes",
    "aviles_guitarra": "Avilés-Plaza de la Guitarra",
    "cangas": "Cangas del Narcea",
    "castrillon": "Castrillón-Salinas",
    "gijon_argentina": "Gijón-Avenida de Argentina",
    "gijon_castilla": "Gijón-Avenida de Castilla",
    "gijon_constitucion": "Gijón-Avenida de la Constitución",
    "gijon_lauredal": "Gijón-El Lauredal",
    "gijon_montevil": "Gijón-Montevil",
    "gijon_barbara": "Gijón-Santa Bárbara",
    "langreo_merian": "Langreo-Meriñán",
    "langreo_sama": "Langreo-Sama",
    "mieres": "Mieres-Jardines Juan XXIII",
    "oviedo_deportes": "Oviedo-Palacio de los Deportes",
    "oviedo_toros": "Oviedo-Plaza de Toros",
    "oviedo_purificacion": "Oviedo-Purificación Tomás",
    "oviedo_trubia": "Oviedo-Trubia",
    "san_martin": "San Martín del Rey Aurelio-Blimea",
    "siero": "Siero-Lugones Instituto",
}


def read_source() -> pd.DataFrame:
    frame = pd.read_excel(RAW_PATH)
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m")
    return frame


def normalize_station_name(name: str) -> str:
    normalized = (
        name.lower()
        .replace("á", "a").replace("é", "e").replace("í", "i")
        .replace("ó", "o").replace("ú", "u").replace("ü", "u")
        .replace("ñ", "n")
        .replace("�", "")
        .replace(" ", "_")
    )
    if "merin" in normalized:
        normalized = "langreo_merian"
    if "purificaci" in normalized:
        normalized = "oviedo_purificacion"
    return normalized


def clean_long(frame: pd.DataFrame) -> pd.DataFrame:
    station_columns = [column for column in frame.columns if column != "date"]
    long = frame.melt(id_vars="date", value_vars=station_columns, var_name="station_id", value_name="pm10")
    long["station_id"] = long["station_id"].map(normalize_station_name)
    long["station"] = long["station_id"].map(DISPLAY_NAMES).fillna(long["station_id"])
    long["year"] = long["date"].dt.year
    long["month"] = long["date"].dt.month
    long["season"] = long["month"].map(
        lambda month: "Winter" if month in (12, 1, 2)
        else "Spring" if month in (3, 4, 5)
        else "Summer" if month in (6, 7, 8)
        else "Autumn"
    )
    long["pm10"] = pd.to_numeric(long["pm10"], errors="coerce")
    return long.sort_values(["station", "date"], kind="stable").reset_index(drop=True)


def longest_missing_run(series: pd.Series) -> int:
    missing = series.isna().astype(int)
    groups = missing.groupby((missing != missing.shift()).cumsum()).sum()
    longest = groups.where(missing.groupby((missing != missing.shift()).cumsum()).first() == 1).max()
    return int(longest) if pd.notna(longest) else 0


def quality_report(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for station_id, group in long.groupby("station_id"):
        available = group["pm10"].notna()
        count = int(available.sum())
        first = group.loc[available, "date"].min() if count else pd.NaT
        last = group.loc[available, "date"].max() if count else pd.NaT
        observed_months = ((last.year - first.year) * 12 + last.month - first.month + 1) if count else 0
        coverage = (count / observed_months * 100) if observed_months else 0.0
        q1 = group["pm10"].quantile(0.25)
        q3 = group["pm10"].quantile(0.75)
        iqr = q3 - q1
        upper = q3 + 1.5 * iqr
        outliers = int(((group["pm10"] > upper) | (group["pm10"] < (q1 - 1.5 * iqr))).sum())
        rows.append({
            "station_id": station_id,
            "station": group["station"].iloc[0],
            "measurement_count": count,
            "missing_count": int(len(group) - count),
            "first_measurement": first,
            "last_measurement": last,
            "observed_period_months": observed_months,
            "coverage_observed_pct": round(coverage, 2),
            "mean_pm10": round(group["pm10"].mean(), 2),
            "median_pm10": round(group["pm10"].median(), 2),
            "std_pm10": round(group["pm10"].std(), 2),
            "min_pm10": round(group["pm10"].min(), 2),
            "max_pm10": round(group["pm10"].max(), 2),
            "iqr_outlier_count": outliers,
            "max_consecutive_missing": longest_missing_run(
                group.set_index("date").sort_index().loc[first:last, "pm10"]
            ) if count else 0,
        })
    report = pd.DataFrame(rows).sort_values("coverage_observed_pct", ascending=False)
    return report


MODEL_VERSION = "astur-air-1.0.0"
HORIZONS = (1, 3, 6)
MODEL_NAMES = ("random_forest", "hist_gradient_boosting")
MIN_FORECAST_COMPLETE_ROWS = 60
VALIDATION_ORIGINS = 12


def make_supervised_frame(series: pd.Series, horizon: int) -> pd.DataFrame:
    features = pd.DataFrame(index=series.index)
    features["target"] = series.shift(-horizon)
    features["target_date"] = series.index + pd.DateOffset(months=horizon)
    features["lag_0"] = series
    for lag in (1, 2, 3, 12):
        features[f"lag_{lag}"] = series.shift(lag)
    features["rolling_3"] = series.shift(1).rolling(3, min_periods=3).mean()
    features["rolling_6"] = series.shift(1).rolling(6, min_periods=6).mean()
    features["target_month"] = features["target_date"].dt.month
    features["target_year"] = features["target_date"].dt.year
    features["seasonal_naive"] = series.shift(12 - horizon)
    return features


def build_model(model_name: str):
    if model_name == "random_forest":
        return RandomForestRegressor(
            n_estimators=100,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
    if model_name == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(
            max_iter=80,
            learning_rate=0.1,
            max_leaf_nodes=15,
            l2_regularization=0.1,
            random_state=42,
        )
    raise ValueError(f"Unsupported model: {model_name}")


def walk_forward_training_rows(frame: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    return frame.loc[
        frame["target"].notna()
        & frame["target_date"].notna()
        & (frame["target_date"] <= origin)
        & (frame.index < origin)
    ]


def build_forecasts(
    long: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    prediction_rows = []
    forecast_rows = []
    generation_time = pd.Timestamp.now(tz="UTC").isoformat()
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
            final_train = eligible.loc[
                (eligible["target_date"] <= forecast_origin)
            ]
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

            station_backtest = pd.DataFrame(
                [row for row in prediction_rows if row["station_id"] == station_id
                 and row["horizon_months"] == horizon]
            )
            if station_backtest.empty:
                mae_scores = pd.Series(dtype=float)
                rmse_scores = pd.Series(dtype=float)
            else:
                mae_scores = station_backtest.groupby("model").apply(
                    lambda group: mean_absolute_error(group["actual_pm10"], group["predicted_pm10"]),
                    include_groups=False,
                )
                rmse_scores = station_backtest.groupby("model").apply(
                    lambda group: mean_squared_error(group["actual_pm10"], group["predicted_pm10"]) ** 0.5,
                    include_groups=False,
                )
            baseline_mae = mae_scores.get("naive_estacional", np.inf)
            baseline_rmse = rmse_scores.get("naive_estacional", np.inf)
            candidates = [
                model_name for model_name in MODEL_NAMES
                if mae_scores.get(model_name, np.inf) < baseline_mae
                and rmse_scores.get(model_name, np.inf) < baseline_rmse
            ]
            selected = min(candidates, key=lambda model_name: mae_scores[model_name]) if candidates else "naive_estacional"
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

    predictions = pd.DataFrame(prediction_rows)
    metrics = []
    if not predictions.empty:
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
                "r2": r2_score(group["actual_pm10"], group["predicted_pm10"]) if len(group) > 1 else np.nan,
                "model_version": MODEL_VERSION,
                "validation": "expanding_walk_forward_purged",
            })
    return pd.DataFrame(metrics), pd.DataFrame(forecast_rows)


def detect_anomalies(long: pd.DataFrame) -> pd.DataFrame:
    records = []
    for station_id, group in long.dropna(subset=["pm10"]).groupby("station_id"):
        group = group.sort_values("date").copy()
        values = group["pm10"]
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        group["iqr_global"] = (values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)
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
                contamination=0.03, random_state=42, n_estimators=150
            ).fit_predict(features)
            group["isolation_forest_flag"] = flags == -1
        group["any_anomaly_flag"] = group[
            ["iqr_global", "zscore_global_flag", "iqr_seasonal",
             "zscore_seasonal_flag", "isolation_forest_flag"]
        ].any(axis=1)
        records.append(group)

    scored = pd.concat(records, ignore_index=True)
    flagged = scored.loc[scored["any_anomaly_flag"]].copy()
    return flagged


def contiguous_observed_segments(series: pd.Series) -> list[pd.Series]:
    valid = series.dropna()
    if valid.empty:
        return []
    month_index = valid.index.to_period("M").astype("int64")
    breaks = np.flatnonzero(np.diff(month_index) != 1) + 1
    boundaries = np.concatenate(([0], breaks, [len(valid)]))
    return [
        valid.iloc[start:end]
        for start, end in zip(boundaries[:-1], boundaries[1:])
        if end > start
    ]


def detect_mean_change_points(values: np.ndarray, min_size: int = 24) -> list[int]:
    values = np.asarray(values, dtype=float)
    size = len(values)
    if size < 2 * min_size:
        return []
    prefix = np.concatenate(([0.0], np.cumsum(values)))
    prefix_squared = np.concatenate(([0.0], np.cumsum(values**2)))
    penalty = max(np.var(values) * np.log(size), 1e-6)
    costs = np.full(size + 1, np.inf)
    previous = np.full(size + 1, -1, dtype=int)
    costs[0] = 0.0
    for end in range(min_size, size + 1):
        for start in range(0, end - min_size + 1):
            if start and not np.isfinite(costs[start]):
                continue
            count = end - start
            total = prefix[end] - prefix[start]
            total_squared = prefix_squared[end] - prefix_squared[start]
            segment_cost = max(total_squared - total**2 / count, 0.0)
            candidate = costs[start] + segment_cost + (penalty if start else 0.0)
            if candidate < costs[end]:
                costs[end] = candidate
                previous[end] = start
    changes = []
    end = size
    while previous[end] > 0:
        end = int(previous[end])
        changes.append(end)
    return sorted(changes)


def analyze_trends(long: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    metrics = []
    break_rows = []
    for station_id, group in long.groupby("station_id"):
        series = group.dropna(subset=["pm10"]).set_index("date")["pm10"].sort_index()
        monthly_series = group.set_index("date")["pm10"].sort_index().asfreq("MS")
        x_years = series.index.year + (series.index.month - 1) / 12
        if len(series) < 24:
            continue
        tau, p_value = kendalltau(x_years, series.to_numpy())
        slope, intercept, low_slope, high_slope = theilslopes(series.to_numpy(), x_years)
        linear = linregress(x_years, series.to_numpy())
        metrics.append({
            "station_id": station_id,
            "station": group["station"].iloc[0],
            "measurements": len(series),
            "start_date": series.index.min(),
            "end_date": series.index.max(),
            "mann_kendall_tau": tau,
            "mann_kendall_p_value": p_value,
            "theil_sen_slope_per_year": slope,
            "theil_sen_slope_ci_low": low_slope,
            "theil_sen_slope_ci_high": high_slope,
            "linear_slope_per_year": linear.slope,
            "linear_p_value": linear.pvalue,
            "rolling_12_month_mean": monthly_series.rolling(12, min_periods=12).mean().iloc[-1],
        })
        for segment in contiguous_observed_segments(series):
            if len(segment) < 48:
                continue
            values = segment.to_numpy(dtype=float)
            breakpoints = detect_mean_change_points(values, min_size=24)
            for breakpoint in breakpoints:
                break_rows.append({
                    "station_id": station_id,
                    "station": group["station"].iloc[0],
                    "break_date": segment.index[breakpoint],
                    "segment_start": segment.index[0],
                    "segment_end": segment.index[-1],
                    "observations_before_break": breakpoint,
                    "observations_after_break": len(segment) - breakpoint,
                    "algorithm": "penalized_mean_shift_dynamic_programming",
                })
    trend_frame = pd.DataFrame(metrics)
    return trend_frame, pd.DataFrame(break_rows)


def analyze_station_relationships(long: pd.DataFrame) -> pd.DataFrame:
    wide = long.pivot(index="date", columns="station_id", values="pm10").asfreq("MS")
    relationships = []
    station_ids = list(wide.columns)
    for index, station_a in enumerate(station_ids):
        for station_b in station_ids[index + 1:]:
            paired = wide[[station_a, station_b]].dropna()
            if len(paired) < 24:
                continue
            pearson = paired[station_a].corr(paired[station_b])
            spearman = spearmanr(paired[station_a], paired[station_b]).statistic
            lag_results = []
            for lag in range(-6, 7):
                shifted = pd.concat(
                    [wide[station_a], wide[station_b].shift(-lag)], axis=1
                ).dropna()
                if len(shifted) >= 24:
                    lag_results.append((lag, shifted.iloc[:, 0].corr(shifted.iloc[:, 1]), len(shifted)))
            best_lag, best_corr, lag_count = max(
                lag_results, key=lambda result: abs(result[1])
            ) if lag_results else (np.nan, np.nan, 0)
            relationships.append({
                "station_a_id": station_a,
                "station_a": DISPLAY_NAMES.get(station_a, station_a),
                "station_b_id": station_b,
                "station_b": DISPLAY_NAMES.get(station_b, station_b),
                "overlapping_months": len(paired),
                "overlap_start": paired.index.min(),
                "overlap_end": paired.index.max(),
                "pearson_correlation": pearson,
                "spearman_correlation": spearman,
                "best_lag_months_station_b_after_a": best_lag,
                "best_lagged_correlation": best_corr,
                "months_at_best_lag": lag_count,
            })
    return pd.DataFrame(relationships).sort_values(
        "pearson_correlation", key=lambda column: column.abs(), ascending=False
    )


def write_outputs(
    metrics: pd.DataFrame,
    forecasts: pd.DataFrame,
    trends: pd.DataFrame,
    breaks: pd.DataFrame,
    relationships: pd.DataFrame,
) -> None:
    for horizon in HORIZONS:
        forecasts.loc[forecasts["horizon_months"] == horizon].to_csv(
            PREDICTIONS_DIR / f"forecast_{horizon}m.csv", index=False
        )

    baseline = metrics.loc[metrics["model"] == "naive_estacional"].rename(
        columns={"mae": "baseline_mae", "rmse": "baseline_rmse", "r2": "baseline_r2"}
    )
    compared = metrics.merge(
        baseline[["station_id", "horizon_months", "baseline_mae", "baseline_rmse"]],
        on=["station_id", "horizon_months"],
        how="left",
    )
    compared["mae_improvement_pct_vs_baseline"] = (
        (compared["baseline_mae"] - compared["mae"]) / compared["baseline_mae"] * 100
    )
    compared["rmse_improvement_pct_vs_baseline"] = (
        (compared["baseline_rmse"] - compared["rmse"]) / compared["baseline_rmse"] * 100
    )
    compared.to_csv(PREDICTIONS_DIR / "model_metrics.csv", index=False)

    trends.to_csv(PROCESSED_DIR / "trend_metrics.csv", index=False)
    breaks.to_csv(PROCESSED_DIR / "structural_breaks.csv", index=False)
    relationships.to_csv(PROCESSED_DIR / "station_relationships.csv", index=False)


def main() -> None:
    for directory in (PROCESSED_DIR, PREDICTIONS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    frame = read_source()
    long = clean_long(frame)
    long.to_csv(PROCESSED_DIR / "pm10_clean.csv", index=False, date_format="%Y-%m-%d")

    quality = quality_report(long)
    quality.to_csv(PROCESSED_DIR / "data_quality_report.csv", index=False, date_format="%Y-%m-%d")

    metrics, forecasts = build_forecasts(long)
    anomalies = detect_anomalies(long)
    anomalies.to_csv(PROCESSED_DIR / "anomaly_events.csv", index=False)
    trends, breaks = analyze_trends(long)
    relationships = analyze_station_relationships(long)
    write_outputs(
        metrics, forecasts, trends, breaks, relationships,
    )

    print(f"Long dataset: {len(long):,} rows")
    print(f"Available measurements: {int(long['pm10'].notna().sum()):,}")
    print(f"Quality report: {len(quality)} stations")
    print(f"Forecast metric rows: {len(metrics)}")
    print(f"Forecast rows: {len(forecasts)}")


if __name__ == "__main__":
    main()
