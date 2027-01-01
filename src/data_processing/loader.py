import pandas as pd

from src.data_processing.config import DISPLAY_NAMES, RAW_PATH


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
    long = frame.melt(
        id_vars="date",
        value_vars=station_columns,
        var_name="station_id",
        value_name="pm10",
    )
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


def quality_report(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for station_id, group in long.groupby("station_id"):
        available = group["pm10"].notna()
        count = int(available.sum())
        first = group.loc[available, "date"].min() if count else pd.NaT
        last = group.loc[available, "date"].max() if count else pd.NaT
        observed_months = (
            (last.year - first.year) * 12 + last.month - first.month + 1
            if count else 0
        )
        coverage = count / observed_months * 100 if observed_months else 0.0
        q1 = group["pm10"].quantile(0.25)
        q3 = group["pm10"].quantile(0.75)
        iqr = q3 - q1
        upper = q3 + 1.5 * iqr
        outliers = int(
            ((group["pm10"] > upper) | (group["pm10"] < (q1 - 1.5 * iqr))).sum()
        )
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
            "max_consecutive_missing": _longest_missing_run(
                group.set_index("date").sort_index().loc[first:last, "pm10"]
            ) if count else 0,
        })
    return pd.DataFrame(rows).sort_values("coverage_observed_pct", ascending=False)


def _longest_missing_run(series: pd.Series) -> int:
    missing = series.isna().astype(int)
    groups = missing.groupby((missing != missing.shift()).cumsum()).sum()
    longest = groups.where(
        missing.groupby((missing != missing.shift()).cumsum()).first() == 1
    ).max()
    return int(longest) if pd.notna(longest) else 0
