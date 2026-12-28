from __future__ import annotations

import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
PREDICTIONS_DIR = ROOT / "data" / "predictions"


class AnalyticsInputError(ValueError):
    pass


def clean_data(value: Any) -> Any:
    if value is None or value is pd.NaT:
        return None
    if isinstance(value, dict):
        return {str(key): clean_data(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean_data(item) for item in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if pd.isna(value):
        return None
    return value


@lru_cache(maxsize=1)
def load_long_data() -> pd.DataFrame:
    path = PROCESSED_DIR / "pm10_clean.csv"
    frame = pd.read_csv(path, parse_dates=["date"])
    required = {"date", "station_id", "station", "pm10"}
    if not required.issubset(frame.columns):
        raise AnalyticsInputError(f"{path} no contiene las columnas requeridas: {sorted(required)}")
    return frame


@lru_cache(maxsize=1)
def load_quality() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "data_quality_report.csv", parse_dates=[
        "first_measurement", "last_measurement"
    ])


@lru_cache(maxsize=1)
def load_metrics() -> pd.DataFrame:
    return pd.read_csv(PREDICTIONS_DIR / "model_metrics.csv")


@lru_cache(maxsize=1)
def load_forecasts() -> pd.DataFrame:
    frames = [
        pd.read_csv(
            PREDICTIONS_DIR / f"forecast_{horizon}m.csv",
            parse_dates=["origin_date", "target_date"],
        )
        for horizon in (1, 3, 6)
    ]
    return pd.concat(frames, ignore_index=True)


@lru_cache(maxsize=1)
def load_anomalies() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "anomaly_events.csv", parse_dates=["date"])


@lru_cache(maxsize=1)
def load_anomaly_summary() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "anomaly_summary.csv")


@lru_cache(maxsize=1)
def load_trends() -> pd.DataFrame:
    return pd.read_csv(
        PROCESSED_DIR / "trend_metrics.csv",
        parse_dates=["start_date", "end_date"],
    )


@lru_cache(maxsize=1)
def load_breaks() -> pd.DataFrame:
    return pd.read_csv(
        PROCESSED_DIR / "structural_breaks.csv",
        parse_dates=["break_date", "segment_start", "segment_end"],
    )


@lru_cache(maxsize=1)
def load_relationships() -> pd.DataFrame:
    return pd.read_csv(
        PROCESSED_DIR / "station_relationships.csv",
        parse_dates=["overlap_start", "overlap_end"],
    )


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def resolve_station(station: str) -> tuple[str, str]:
    stations = load_long_data()[["station_id", "station"]].drop_duplicates()
    query = _normalize(station).replace("_", " ")
    matches = stations.loc[
        stations.apply(
            lambda row: query in {
                _normalize(str(row["station_id"])).replace("_", " "),
                _normalize(str(row["station"])),
            },
            axis=1,
        )
    ]
    if len(matches) != 1:
        options = ", ".join(stations["station"].tolist())
        raise AnalyticsInputError(f"Estación no reconocida: {station}. Estaciones válidas: {options}")
    row = matches.iloc[0]
    return str(row["station_id"]), str(row["station"])


def _select_period(
    frame: pd.DataFrame,
    start_date: str | None,
    end_date: str | None,
    period_years: int | None,
    default_start: pd.Timestamp | None = None,
    default_end: pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, pd.Timestamp, pd.Timestamp]:
    if period_years is not None and not 1 <= period_years <= 32:
        raise AnalyticsInputError("period_years debe estar entre 1 y 32.")
    available_dates = frame["date"].dropna()
    fallback_start = default_start or (
        available_dates.min() if not available_dates.empty
        else load_long_data()["date"].min()
    )
    fallback_end = default_end or (
        available_dates.max() if not available_dates.empty
        else load_long_data()["date"].max()
    )
    try:
        end = pd.Timestamp(end_date) if end_date else pd.Timestamp(fallback_end)
        start = (
            end - pd.DateOffset(years=period_years) + pd.DateOffset(months=1)
            if period_years is not None
            else pd.Timestamp(start_date) if start_date
            else pd.Timestamp(fallback_start)
        )
    except (TypeError, ValueError) as error:
        raise AnalyticsInputError("Las fechas deben usar un formato válido, por ejemplo YYYY-MM-DD.") from error
    if start > end:
        raise AnalyticsInputError("start_date debe ser anterior o igual a end_date.")
    return frame.loc[frame["date"].between(start, end)], start, end


def station_analysis(
    station: str,
    start_date: str | None = None,
    end_date: str | None = None,
    period_years: int | None = None,
) -> dict[str, Any]:
    station_id, station_name = resolve_station(station)
    station_data = load_long_data().loc[lambda frame: frame["station_id"] == station_id]
    valid = station_data.dropna(subset=["pm10"])
    if valid.empty:
        raise AnalyticsInputError(f"No hay mediciones válidas para {station_name}.")
    data, start, end = _select_period(
        station_data,
        start_date,
        end_date,
        period_years,
        valid["date"].min(),
        valid["date"].max(),
    )
    observed = data.dropna(subset=["pm10"]).sort_values("date")
    months = max((end.year - start.year) * 12 + end.month - start.month + 1, 1)
    if observed.empty:
        raise AnalyticsInputError(f"No hay mediciones válidas de {station_name} en el periodo solicitado.")
    return clean_data({
        "station_id": station_id,
        "station": station_name,
        "period_start": start,
        "period_end": end,
        "measurements": len(observed),
        "calendar_months": months,
        "coverage_pct": len(observed) / months * 100,
        "mean_pm10": observed["pm10"].mean(),
        "median_pm10": observed["pm10"].median(),
        "std_pm10": observed["pm10"].std(),
        "min_pm10": observed["pm10"].min(),
        "max_pm10": observed["pm10"].max(),
        "latest_measurement_date": observed["date"].max(),
        "latest_pm10": observed.iloc[-1]["pm10"],
    })


def compare_stations(
    stations: list[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    period_years: int | None = None,
) -> dict[str, Any]:
    full = load_long_data()
    available = full[["station_id", "station"]].drop_duplicates()
    chosen = (
        [(str(row.station_id), str(row.station)) for row in available.itertuples()]
        if stations is None else [resolve_station(station) for station in stations]
    )
    if not chosen:
        raise AnalyticsInputError("Indica al menos una estación para comparar.")
    station_ids = list(dict.fromkeys(item[0] for item in chosen))
    data, start, end = _select_period(
        full.loc[full["station_id"].isin(station_ids)],
        start_date,
        end_date,
        period_years,
    )
    observed = data.dropna(subset=["pm10"])
    summaries = observed.groupby(["station_id", "station"], as_index=False).agg(
        measurements=("pm10", "count"),
        mean_pm10=("pm10", "mean"),
        median_pm10=("pm10", "median"),
        std_pm10=("pm10", "std"),
    )
    pivot = observed.pivot(index="date", columns="station_id", values="pm10")
    pairs = []
    for index, station_a in enumerate(station_ids):
        for station_b in station_ids[index + 1:]:
            if station_a not in pivot or station_b not in pivot:
                continue
            common = pivot[[station_a, station_b]].dropna()
            if len(common) < 2:
                continue
            pairs.append({
                "station_a_id": station_a,
                "station_a": resolve_station(station_a)[1],
                "station_b_id": station_b,
                "station_b": resolve_station(station_b)[1],
                "common_months": len(common),
                "pearson_correlation": common[station_a].corr(common[station_b]),
            })
    pairs.sort(key=lambda row: abs(row["pearson_correlation"]), reverse=True)
    return clean_data({
        "period_start": start,
        "period_end": end,
        "station_count": len(station_ids),
        "stations": summaries.to_dict(orient="records"),
        "total_station_pairs": len(pairs),
        "pairwise_correlations": pairs[:20],
        "interpretation": "Correlación temporal en meses coincidentes; no implica causalidad ni cercanía geográfica.",
    })


def forecast_pm10(station: str, horizon_months: int | None = None) -> list[dict[str, Any]]:
    station_id, _ = resolve_station(station)
    if horizon_months is not None and horizon_months not in (1, 3, 6):
        raise AnalyticsInputError("horizon_months debe ser 1, 3 o 6.")
    forecasts = load_forecasts()
    selected = forecasts.loc[forecasts["station_id"] == station_id]
    if horizon_months is not None:
        selected = selected.loc[selected["horizon_months"] == horizon_months]
    if selected.empty:
        raise AnalyticsInputError(f"No hay previsiones disponibles para {station}.")
    return clean_data(selected.sort_values("horizon_months").to_dict(orient="records"))


def anomaly_events(
    station: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    if not 1 <= limit <= 100:
        raise AnalyticsInputError("limit debe estar entre 1 y 100.")
    frame = load_anomalies()
    station_id = station_name = None
    if station is not None:
        station_id, station_name = resolve_station(station)
        frame = frame.loc[frame["station_id"] == station_id]
    selected, start, end = _select_period(frame, start_date, end_date, None)
    selected = selected.sort_values("date", ascending=False)
    result = {
        "period_start": start,
        "period_end": end,
        "flagged_station_months": len(selected),
        "returned_events": min(limit, len(selected)),
        "events": selected.head(limit).to_dict(orient="records"),
        "warning": "Una marca estadística no confirma por sí sola un episodio real ni un error instrumental.",
    }
    if station_id is not None:
        result.update({"station_id": station_id, "station": station_name})
    return clean_data(result)


def analyze_trends(station: str) -> dict[str, Any]:
    station_id, station_name = resolve_station(station)
    trend = load_trends().loc[lambda frame: frame["station_id"] == station_id]
    if trend.empty:
        raise AnalyticsInputError(f"No hay análisis de tendencia para {station_name}.")
    breaks = load_breaks().loc[lambda frame: frame["station_id"] == station_id]
    return clean_data({
        "trend": trend.iloc[0].to_dict(),
        "structural_breaks": breaks.to_dict(orient="records"),
        "caveat": "Mann-Kendall puede ser sensible a autocorrelación; los cambios de nivel son exploratorios.",
    })


def generate_report(station: str | None = None) -> dict[str, Any]:
    if station:
        station_id, station_name = resolve_station(station)
        anomaly_summary = load_anomaly_summary().loc[
            lambda frame: frame["station_id"] == station_id
        ]
        return clean_data({
            "station": station_analysis(station_name, period_years=5),
            "forecast": forecast_pm10(station_name),
            "anomalies": anomaly_summary.to_dict(orient="records"),
            "trends": analyze_trends(station_name),
        })

    quality = load_quality()
    data = load_long_data()
    latest_date = data.loc[data["pm10"].notna(), "date"].max()
    latest_values = data.loc[
        lambda frame: (frame["date"] == latest_date) & frame["pm10"].notna()
    ]
    return clean_data({
        "period_end": latest_date,
        "station_count": len(quality),
        "latest_station_measurements": len(latest_values),
        "latest_mean_pm10": latest_values["pm10"].mean(),
        "highest_historical_variability": quality.nlargest(5, "std_pm10")[
            ["station_id", "station", "std_pm10"]
        ].to_dict(orient="records"),
        "forecast_count": len(load_forecasts()),
        "model_metrics": load_metrics().to_dict(orient="records"),
        "caveat": "La variabilidad histórica no implica riesgo actual; compruebe fechas y cobertura.",
    })


def list_stations() -> list[dict[str, Any]]:
    return clean_data(load_quality().sort_values("station").to_dict(orient="records"))


def overview() -> dict[str, Any]:
    data = load_long_data()
    valid = data.dropna(subset=["pm10"])
    latest_date = valid["date"].max()
    latest = valid.loc[valid["date"] == latest_date]
    monthly = valid.groupby("date", as_index=False)["pm10"].mean().tail(60)
    return clean_data({
        "period_start": valid["date"].min(),
        "period_end": latest_date,
        "station_count": data["station_id"].nunique(),
        "measurements_available": len(valid),
        "missing_measurements": int(data["pm10"].isna().sum()),
        "latest_month_mean_pm10": latest["pm10"].mean(),
        "stations_reporting_latest_month": latest["station_id"].nunique(),
        "monthly_mean": monthly.to_dict(orient="records"),
    })


def station_history(
    station: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    station_id, station_name = resolve_station(station)
    data = load_long_data().loc[lambda frame: frame["station_id"] == station_id]
    selected, start, end = _select_period(data, start_date, end_date, None)
    return clean_data({
        "station_id": station_id,
        "station": station_name,
        "period_start": start,
        "period_end": end,
        "records": selected.sort_values("date")[["date", "pm10"]].to_dict(orient="records"),
    })


def model_metrics(station: str | None = None, horizon_months: int | None = None) -> list[dict[str, Any]]:
    metrics = load_metrics()
    if station is not None:
        station_id, _ = resolve_station(station)
        metrics = metrics.loc[metrics["station_id"] == station_id]
    if horizon_months is not None:
        if horizon_months not in (1, 3, 6):
            raise AnalyticsInputError("horizon_months debe ser 1, 3 o 6.")
        metrics = metrics.loc[metrics["horizon_months"] == horizon_months]
    return clean_data(
        metrics.sort_values(["station", "horizon_months", "mae"]).to_dict(orient="records")
    )


def station_relationships(station: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    if not 1 <= limit <= 200:
        raise AnalyticsInputError("limit debe estar entre 1 y 200.")
    relationships = load_relationships()
    if station is not None:
        station_id, _ = resolve_station(station)
        relationships = relationships.loc[
            (relationships["station_a_id"] == station_id)
            | (relationships["station_b_id"] == station_id)
        ]
    return clean_data(relationships.head(limit).to_dict(orient="records"))
