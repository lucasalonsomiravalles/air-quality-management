import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.data_processing.config import DISPLAY_NAMES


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
                    [wide[station_a], wide[station_b].shift(-lag)],
                    axis=1,
                ).dropna()
                if len(shifted) >= 24:
                    lag_results.append((
                        lag,
                        shifted.iloc[:, 0].corr(shifted.iloc[:, 1]),
                        len(shifted),
                    ))
            best_lag, best_corr, lag_count = max(
                lag_results,
                key=lambda result: abs(result[1]),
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
        "pearson_correlation",
        key=lambda column: column.abs(),
        ascending=False,
    )
