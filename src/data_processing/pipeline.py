from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from scipy.stats import kendalltau, linregress, spearmanr, theilslopes


ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data" / "raw" / "pm10_asturias.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
PREDICTIONS_DIR = ROOT / "data" / "predictions"
REPORTS_DIR = ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

DISPLAY_NAMES = {
    "aviles_llano": "Avilés Llano",
    "aviles_llaranes": "Avilés Llaranes",
    "aviles_guitarra": "Avilés Guitarra",
    "cangas": "Cangas",
    "castrillon": "Castrillón",
    "gijon_argentina": "Gijón Argentina",
    "gijon_castilla": "Gijón Castilla",
    "gijon_constitucion": "Gijón Constitución",
    "gijon_lauredal": "Gijón Lauredal",
    "gijon_montevil": "Gijón Montevil",
    "gijon_barbara": "Gijón Bárbara",
    "langreo_merian": "Langreo Merián",
    "langreo_merinian": "Langreo Merián",
    "langreo_sama": "Langreo Sama",
    "mieres": "Mieres",
    "oviedo_deportes": "Oviedo Deportes",
    "oviedo_toros": "Oviedo Toros",
    "oviedo_purificacion": "Oviedo Purificación",
    "oviedo_trubia": "Oviedo Trubia",
    "san_martin": "San Martín",
    "siero": "Siero",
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
        lambda month: "Invierno" if month in (12, 1, 2)
        else "Primavera" if month in (3, 4, 5)
        else "Verano" if month in (6, 7, 8)
        else "Otoño"
    )
    long["pm10"] = pd.to_numeric(long["pm10"], errors="coerce")
    return long.sort_values(["station", "date"], kind="stable").reset_index(drop=True)


def longest_missing_run(series: pd.Series) -> int:
    missing = series.isna().astype(int)
    groups = missing.groupby((missing != missing.shift()).cumsum()).sum()
    longest = groups.where(missing.groupby((missing != missing.shift()).cumsum()).first() == 1).max()
    return int(longest) if pd.notna(longest) else 0


def quality_report(long: pd.DataFrame, wide: pd.DataFrame) -> pd.DataFrame:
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


def make_charts(long: pd.DataFrame, quality: pd.DataFrame) -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="darkgrid")

    monthly = long.dropna(subset=["pm10"]).groupby("date", as_index=False)["pm10"].mean()
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(monthly["date"], monthly["pm10"], color="#2ca25f", linewidth=1.5)
    ax.set(title="Media mensual de PM10 entre todas las estaciones", xlabel="Fecha", ylabel="PM10")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "monthly_evolution.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 8))
    sns.barplot(data=quality, y="station", x="coverage_observed_pct", ax=ax, color="#4c78a8")
    ax.set(title="Cobertura dentro del periodo observado", xlabel="Cobertura (%)", ylabel="")
    ax.set_xlim(0, 105)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "coverage_by_station.png", dpi=150)
    plt.close(fig)

    pivot = long.groupby(["month", "station"], as_index=False)["pm10"].mean().pivot(
        index="month", columns="station", values="pm10"
    )
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.heatmap(pivot, ax=ax, cmap="YlOrRd", cbar_kws={"label": "PM10"})
    ax.set(title="Promedio mensual por estación", xlabel="", ylabel="Mes")
    ax.set_yticklabels([pd.Timestamp(2024, month, 1).strftime("%b") for month in range(1, 13)], rotation=0)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "seasonality_heatmap.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.boxplot(data=long.dropna(subset=["pm10"]), x="station", y="pm10", ax=ax, color="#72b7b2")
    ax.tick_params(axis="x", rotation=60)
    ax.set(title="Distribución de PM10 por estación", xlabel="", ylabel="PM10")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "station_distributions.png", dpi=150)
    plt.close(fig)

    wide = long.pivot(index="date", columns="station", values="pm10")
    fig, ax = plt.subplots(figsize=(12, 10))
    sns.heatmap(wide.corr(min_periods=24), ax=ax, cmap="vlag", center=0, square=True,
                cbar_kws={"label": "Correlación"})
    ax.tick_params(axis="x", rotation=60)
    ax.tick_params(axis="y", rotation=0)
    ax.set(title="Correlación entre estaciones (meses coincidentes)")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "station_correlations.png", dpi=150)
    plt.close(fig)


MODEL_VERSION = "astur-air-1.0.0"
HORIZONS = (1, 3, 6)
MODEL_NAMES = ("linear_regression", "random_forest")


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


def walk_forward_training_rows(frame: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    return frame.loc[
        frame["target"].notna()
        & frame["target_date"].notna()
        & (frame["target_date"] <= origin)
        & (frame.index < origin)
    ]


def build_forecasts(
    long: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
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
            complete = frame.dropna(subset=feature_columns + ["target", "target_date", "seasonal_naive"])
            if len(complete) >= 60:
                test_origins = complete.index[-min(24, len(complete) // 3):]
                for origin in test_origins:
                    train = walk_forward_training_rows(complete, origin)
                    if len(train) < 48:
                        continue
                    test = complete.loc[origin]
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
                        model = (
                            LinearRegression() if model_name == "linear_regression"
                            else RandomForestRegressor(n_estimators=80, random_state=42, n_jobs=-1)
                        )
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
            final_train = complete.loc[
                (complete["target_date"] <= forecast_origin)
            ]
            forecast_models = {
                "naive_estacional": float(last_features["seasonal_naive"]),
            }
            if len(final_train) >= 48:
                for model_name in MODEL_NAMES:
                    model = (
                        LinearRegression() if model_name == "linear_regression"
                        else RandomForestRegressor(n_estimators=80, random_state=42, n_jobs=-1)
                    )
                    model.fit(final_train[feature_columns], final_train["target"])
                    forecast_models[model_name] = float(
                        model.predict(last_features[feature_columns].to_frame().T)[0]
                    )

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
    return pd.DataFrame(metrics), pd.DataFrame(forecast_rows), predictions


def detect_anomalies(long: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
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
    methods = [
        "iqr_global", "zscore_global_flag", "iqr_seasonal",
        "zscore_seasonal_flag", "isolation_forest_flag",
    ]
    summary = scored.groupby(["station_id", "station"], as_index=False).agg(
        measurements=("pm10", "size"),
        flagged_months=("any_anomaly_flag", "sum"),
        **{f"{method}_count": (method, "sum") for method in methods},
    )
    summary["flagged_pct"] = (summary["flagged_months"] / summary["measurements"] * 100).round(2)
    return flagged, summary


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


def analyze_trends(long: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    metrics = []
    break_rows = []
    annual = long.dropna(subset=["pm10"]).groupby(
        ["station_id", "station", "year"], as_index=False
    )["pm10"].agg(mean_pm10="mean", std_pm10="std", measurements="count")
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
    if not annual.empty:
        annual = annual.sort_values(["station_id", "year"])
    return trend_frame, pd.DataFrame(break_rows), annual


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


def write_summary_report(long: pd.DataFrame, quality: pd.DataFrame, metrics: pd.DataFrame) -> None:
    available = int(long["pm10"].notna().sum())
    stations = int(long["station_id"].nunique())
    top_stations = quality.nlargest(8, "coverage_observed_pct")
    lines = [
        "# Informe inicial de calidad y modelado PM10",
        "",
        "## Resumen",
        "",
        f"- Periodo: {long['date'].min():%Y-%m} a {long['date'].max():%Y-%m}.",
        f"- Estaciones: {stations}.",
        f"- Filas de la matriz larga: {len(long):,}.",
        f"- Mediciones disponibles: {available:,}.",
        f"- Mediciones ausentes: {int(long['pm10'].isna().sum()):,}.",
        "- Los ausentes se mantienen como `NaN`; no se han imputado ni sustituido por cero.",
        "",
        "## Cobertura dentro del periodo observado",
        "",
    ]
    for _, row in top_stations.iterrows():
        lines.append(
            f"- **{row['station']}**: {row['coverage_observed_pct']:.1f}% "
            f"({row['measurement_count']} mediciones)."
        )

    lines += ["", "## Cobertura predictiva", "", f"Se generan previsiones para las {stations} estaciones disponibles. Gijón Lauredal utiliza el baseline estacional porque su serie aún no alcanza el mínimo requerido para entrenar modelos ML.", "",
              "La evaluación predictiva actualizada y walk-forward está en `reports/02_model_evaluation_report.md`.", "",
              "## Archivos generados", "",
              "- `data/processed/pm10_clean.csv`",
              "- `data/processed/pm10_wide.csv`",
              "- `data/processed/data_quality_report.csv`",
              "- `data/predictions/model_metrics.csv`",
              "- `reports/charts/`"]
    (REPORTS_DIR / "quality_report.md").write_text("\n".join(lines), encoding="utf-8")


def write_advanced_reports(
    metrics: pd.DataFrame,
    predictions: pd.DataFrame,
    forecasts: pd.DataFrame,
    anomalies: pd.DataFrame,
    anomaly_summary: pd.DataFrame,
    trends: pd.DataFrame,
    breaks: pd.DataFrame,
    annual: pd.DataFrame,
    relationships: pd.DataFrame,
) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    period_metrics = pd.DataFrame()
    if not predictions.empty:
        period_metrics = predictions.assign(
            target_year=pd.to_datetime(predictions["target_date"]).dt.year
        ).groupby(["station_id", "station", "horizon_months", "model", "target_year"]).apply(
            lambda group: pd.Series({
                "test_months": len(group),
                "mae": mean_absolute_error(group["actual_pm10"], group["predicted_pm10"]),
                "rmse": mean_squared_error(group["actual_pm10"], group["predicted_pm10"]) ** 0.5,
                "r2": r2_score(group["actual_pm10"], group["predicted_pm10"])
                if len(group) > 1 else np.nan,
            }),
            include_groups=False,
        ).reset_index()
        period_metrics.to_csv(PREDICTIONS_DIR / "model_metrics_by_period.csv", index=False)
        predictions.to_csv(PREDICTIONS_DIR / "model_predictions_backtest.csv", index=False)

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
    best_by_pair = compared.sort_values("mae").groupby(
        ["station_id", "horizon_months"], as_index=False
    ).first()
    baseline_metrics = compared.loc[compared["model"] == "naive_estacional"]
    improved_pairs = 0
    for _, group in compared.groupby(["station_id", "horizon_months"]):
        baseline_row = group.loc[group["model"] == "naive_estacional"].iloc[0]
        improved_pairs += int(
            ((group["model"] != "naive_estacional")
             & (group["mae"] < baseline_row["mae"])
             & (group["rmse"] < baseline_row["rmse"])).any()
        )
    negative_r2 = int((best_by_pair["r2"] < 0).sum())
    pair_count = len(best_by_pair)
    best_horizon = best_by_pair.groupby("horizon_months", as_index=False).agg(
        mean_mae=("mae", "mean"), mean_rmse=("rmse", "mean")
    )

    lines = [
        "# 02 · Informe de evaluación de modelos",
        "",
        "## Diseño de validación",
        "",
        "- Validación walk-forward expansiva: cada origen se evalúa cronológicamente.",
        "- Horizonte 1, 3 y 6 meses, con hasta 24 orígenes recientes por estación.",
        "- El entrenamiento en cada origen excluye toda muestra cuyo objetivo sea posterior al origen (`target_date <= origin_date`).",
        "- Las variables se construyen únicamente con PM10 observado hasta el mes de origen; huecos no se imputan.",
        "- Baseline: naive estacional alineado al mes objetivo (misma estación del año, 12 meses antes).",
        "- MAE y RMSE son criterios primarios; R² es complementario y puede ser negativo.",
        "",
        "## Conclusión ejecutiva",
        "",
        f"Algún modelo ML supera al baseline simultáneamente en MAE y RMSE en "
        f"{improved_pairs} de {pair_count} combinaciones estación-horizonte. "
        f"Promedio baseline: MAE {baseline_metrics['mae'].mean():.2f}, "
        f"RMSE {baseline_metrics['rmse'].mean():.2f}; promedio de los modelos "
        f"con menor MAE por combinación: MAE {best_by_pair['mae'].mean():.2f}, "
        f"RMSE {best_by_pair['rmse'].mean():.2f}.",
        f"El R² del modelo con menor MAE es negativo en {negative_r2} de "
        f"{pair_count} combinaciones. Por tanto, hay mejora sobre la referencia "
        "estacional, pero la capacidad explicativa sigue siendo limitada y no "
        "debe interpretarse como una predicción precisa en todos los casos.",
        "",
        "## Errores según horizonte y periodo",
        "",
        "| Horizonte | MAE medio del mejor modelo/estación | RMSE medio del mejor modelo/estación |",
        "|---:|---:|---:|",
    ]
    for row in best_horizon.itertuples():
        lines.append(
            f"| {row.horizon_months} m | {row.mean_mae:.2f} | {row.mean_rmse:.2f} |"
        )
    lines += [
        "",
        "En promedio, el error aumenta ligeramente con el horizonte, pero la evolución no es uniforme entre estaciones. Los errores por año calendario están abajo; los años con pocos meses de prueba deben leerse con cautela.",
        "",
        "| Año objetivo | Modelo | MAE medio | RMSE medio | Meses evaluados (suma) |",
        "|---:|---|---:|---:|---:|",
    ]
    if not period_metrics.empty:
        annual_errors = period_metrics.groupby(
            ["target_year", "model"], as_index=False
        ).agg(
            mean_mae=("mae", "mean"),
            mean_rmse=("rmse", "mean"),
            test_months=("test_months", "sum"),
        )
        for row in annual_errors.sort_values(["target_year", "mean_mae"]).itertuples():
            lines.append(
                f"| {row.target_year} | {row.model} | {row.mean_mae:.2f} | "
                f"{row.mean_rmse:.2f} | {row.test_months} |"
            )

    lines += [
        "",
        "## Resultado por estación y horizonte",
        "",
        "| Estación | Horizonte | Mejor MAE | MAE | RMSE | R² | ¿Mejora ambas frente al baseline? |",
        "|---|---:|---|---:|---:|---:|---|",
    ]
    for (station_id, horizon), group in compared.groupby(["station_id", "horizon_months"]):
        best = group.sort_values("mae").iloc[0]
        baseline_row = group.loc[group["model"] == "naive_estacional"].iloc[0]
        improved = (
            best["model"] != "naive_estacional"
            and best["mae"] < baseline_row["mae"]
            and best["rmse"] < baseline_row["rmse"]
        )
        lines.append(
            f"| {best['station']} | {horizon} m | {best['model']} | "
            f"{best['mae']:.2f} | {best['rmse']:.2f} | {best['r2']:.3f} | "
            f"{'Sí' if improved else 'No'} |"
        )
    horizon_summary = compared.groupby(["horizon_months", "model"], as_index=False).agg(
        mean_mae=("mae", "mean"), mean_rmse=("rmse", "mean")
    )
    lines += ["", "## Rendimiento agregado y horizonte", "",
              "| Horizonte | Modelo | MAE medio | RMSE medio |",
              "|---:|---|---:|---:|"]
    for _, row in horizon_summary.sort_values(["horizon_months", "mean_mae"]).iterrows():
        lines.append(
            f"| {row['horizon_months']} m | {row['model']} | "
            f"{row['mean_mae']:.2f} | {row['mean_rmse']:.2f} |"
        )
    lines += ["", "Las medias agregadas por algoritmo se muestran como referencia; la comparación entre horizontes debe considerar también la tabla anterior, que promedia el mejor modelo de cada estación.", "",
              "## Fuga de información y orden temporal", "",
              "El objetivo está fechado en `origin_date + horizonte`; los retardos y medias móviles terminan en el mes de origen. En cada iteración, las etiquetas de entrenamiento deben ser conocidas en el origen, y se excluye la observación de prueba del entrenamiento. Los CSV de predicciones permiten verificar `target_date > origin_date` y la cronología.",
              "",
              "## Selección de modelo para previsiones", "",
              "Por estación y horizonte se selecciona un modelo ML solo si mejora simultáneamente MAE y RMSE del baseline en walk-forward. En otro caso se conserva el baseline. La selección utiliza estos mismos resultados de validación, por lo que son una estimación de selección y no un test independiente para la comparación final.",
              "",
              "Nota: la validación mide capacidad predictiva retrospectiva y no prueba causalidad ni garantiza el comportamiento futuro."]
    (REPORTS_DIR / "02_model_evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")

    flagged_counts = anomaly_summary["flagged_months"].sum() if not anomaly_summary.empty else 0
    top_anomaly_stations = anomaly_summary.sort_values("flagged_months", ascending=False).head(5)
    lines = [
        "# Informe de detección de anomalías",
        "",
        f"Se detectaron {len(anomalies)} meses con al menos un indicador activado "
        f"({int(flagged_counts)} sumando conteos por estación; un mismo mes puede aparecer en varios métodos).",
        "",
        "Métodos: IQR global, z-score global (|z| ≥ 3), IQR por mes del año, z-score por mes del año e Isolation Forest con contaminación configurada al 3%.",
        "Las anomalías son candidatas estadísticas, no confirmación de episodio real ni error instrumental.",
        "",
        "Estaciones con más meses marcados:",
    ]
    lines.extend(f"- {row.station}: {int(row.flagged_months)}" for row in top_anomaly_stations.itertuples())
    lines += ["", "Resultados detallados: `data/processed/anomaly_events.csv` y `data/processed/anomaly_summary.csv`."]
    (REPORTS_DIR / "anomaly_detection_report.md").write_text("\n".join(lines), encoding="utf-8")

    trend_lines = [
        "# Informe de tendencias y cambios estructurales",
        "",
        "Mann–Kendall se usa para evaluar tendencia monotónica y Theil–Sen para la pendiente robusta. La prueba puede ser sensible a autocorrelación; los p-valores son exploratorios.",
        "Un algoritmo de segmentación dinámica con penalización busca cambios de nivel en segmentos de meses consecutivos; los huecos separan segmentos y no se imputan.",
        "",
        "| Estación | Pendiente Theil–Sen/año | IC 95% | Kendall tau | p-valor | Cambios detectados |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    break_counts = breaks.groupby("station_id").size() if not breaks.empty else pd.Series(dtype=int)
    for row in trends.itertuples():
        trend_lines.append(
            f"| {row.station} | {row.theil_sen_slope_per_year:.3f} | "
            f"[{row.theil_sen_slope_ci_low:.3f}, {row.theil_sen_slope_ci_high:.3f}] | "
            f"{row.mann_kendall_tau:.3f} | {row.mann_kendall_p_value:.4g} | "
            f"{int(break_counts.get(row.station_id, 0))} |"
        )
    trend_lines += ["", "La pendiente se expresa en unidades PM10 por año. Un resultado estadístico no atribuye la tendencia a una causa concreta.",
                    "", "Archivos: `data/processed/trend_metrics.csv`, `data/processed/structural_breaks.csv` y `data/processed/annual_station_statistics.csv`."]
    (REPORTS_DIR / "trend_analysis_report.md").write_text("\n".join(trend_lines), encoding="utf-8")

    top_pairs = relationships.head(10) if not relationships.empty else relationships
    relation_lines = [
        "# Informe de relaciones entre estaciones",
        "",
        "Las correlaciones se calculan solo en meses coincidentes (mínimo 24). El desfase positivo indica que la serie B se alinea mejor con valores posteriores respecto a A.",
        "Estas asociaciones no implican causalidad ni proximidad geográfica. El Excel no incluye coordenadas verificadas ni clasificación territorial.",
        "",
        "| Estación A | Estación B | Meses coincidentes | Pearson | Spearman | Desfase seleccionado | Correlación con desfase |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in top_pairs.itertuples():
        relation_lines.append(
            f"| {row.station_a} | {row.station_b} | {row.overlapping_months} | "
            f"{row.pearson_correlation:.3f} | {row.spearman_correlation:.3f} | "
            f"{row.best_lag_months_station_b_after_a} | {row.best_lagged_correlation:.3f} |"
        )
    relation_lines += ["", "Tabla completa: `data/processed/station_relationships.csv`."]
    (REPORTS_DIR / "spatial_analysis_report.md").write_text("\n".join(relation_lines), encoding="utf-8")

    trends.to_csv(PROCESSED_DIR / "trend_metrics.csv", index=False)
    breaks.to_csv(PROCESSED_DIR / "structural_breaks.csv", index=False)
    annual.to_csv(PROCESSED_DIR / "annual_station_statistics.csv", index=False)
    relationships.to_csv(PROCESSED_DIR / "station_relationships.csv", index=False)


def main() -> None:
    for directory in (PROCESSED_DIR, PREDICTIONS_DIR, REPORTS_DIR, CHARTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    frame = read_source()
    station_columns = [column for column in frame.columns if column != "date"]
    wide = frame.set_index("date")[station_columns]
    wide.columns = [normalize_station_name(column) for column in wide.columns]
    wide = wide.sort_index()
    wide.to_csv(PROCESSED_DIR / "pm10_wide.csv")

    long = clean_long(frame)
    long.to_csv(PROCESSED_DIR / "pm10_clean.csv", index=False, date_format="%Y-%m-%d")

    quality = quality_report(long, wide)
    quality.to_csv(PROCESSED_DIR / "data_quality_report.csv", index=False, date_format="%Y-%m-%d")
    make_charts(long, quality)

    metrics, forecasts, backtest_predictions = build_forecasts(long)
    anomalies, anomaly_summary = detect_anomalies(long)
    anomalies.to_csv(PROCESSED_DIR / "anomaly_events.csv", index=False)
    anomaly_summary.to_csv(PROCESSED_DIR / "anomaly_summary.csv", index=False)
    trends, breaks, annual = analyze_trends(long)
    relationships = analyze_station_relationships(long)
    write_advanced_reports(
        metrics, backtest_predictions, forecasts, anomalies, anomaly_summary,
        trends, breaks, annual, relationships,
    )
    write_summary_report(long, quality, metrics)

    quality.to_csv(REPORTS_DIR / "station_quality.csv", index=False)
    print(f"Long dataset: {len(long):,} rows")
    print(f"Available measurements: {int(long['pm10'].notna().sum()):,}")
    print(f"Quality report: {len(quality)} stations")
    print(f"Forecast metric rows: {len(metrics)}")
    print(f"Backtest prediction rows: {len(backtest_predictions)}")
    print(f"Forecast rows: {len(forecasts)}")


if __name__ == "__main__":
    main()
