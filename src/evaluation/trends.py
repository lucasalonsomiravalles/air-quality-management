import numpy as np
import pandas as pd
from scipy.stats import kendalltau, linregress, theilslopes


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
        slope, _, low_slope, high_slope = theilslopes(series.to_numpy(), x_years)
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
            "rolling_12_month_mean": monthly_series.rolling(
                12, min_periods=12
            ).mean().iloc[-1],
        })
        for segment in _contiguous_observed_segments(series):
            if len(segment) < 48:
                continue
            for breakpoint in detect_mean_change_points(segment.to_numpy(dtype=float)):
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
    return pd.DataFrame(metrics), pd.DataFrame(break_rows)


def _contiguous_observed_segments(series: pd.Series) -> list[pd.Series]:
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
