import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from src.anomalies.detection import detect_anomalies
from src.data_processing.config import HORIZONS, PREDICTIONS_DIR, PROCESSED_DIR
from src.data_processing.loader import clean_long, quality_report, read_source
from src.evaluation.metrics import calculate_model_metrics
from src.evaluation.trends import analyze_trends, detect_mean_change_points
from src.features.supervised import make_supervised_frame, walk_forward_training_rows
from src.models.forecast_models import build_model
from src.models.forecasting import build_forecasts as generate_forecasts
from src.spatial.relationships import analyze_station_relationships


def build_forecasts(long):
    predictions, forecasts = generate_forecasts(long)
    metrics = pd.DataFrame(calculate_model_metrics(predictions))
    return metrics, forecasts


def write_outputs(
    metrics,
    forecasts,
    trends,
    breaks,
    relationships,
) -> None:
    for horizon in HORIZONS:
        forecasts.loc[forecasts["horizon_months"] == horizon].to_csv(
            PREDICTIONS_DIR / f"forecast_{horizon}m.csv",
            index=False,
        )

    baseline = metrics.loc[metrics["model"] == "naive_estacional"].rename(
        columns={
            "mae": "baseline_mae",
            "rmse": "baseline_rmse",
            "r2": "baseline_r2",
        }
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
    long.to_csv(
        PROCESSED_DIR / "pm10_clean.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    quality = quality_report(long)
    quality.to_csv(
        PROCESSED_DIR / "data_quality_report.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    metrics, forecasts = build_forecasts(long)
    anomalies = detect_anomalies(long)
    anomalies.to_csv(PROCESSED_DIR / "anomaly_events.csv", index=False)
    trends, breaks = analyze_trends(long)
    relationships = analyze_station_relationships(long)
    write_outputs(metrics, forecasts, trends, breaks, relationships)

    print(f"Long dataset: {len(long):,} rows")
    print(f"Available measurements: {int(long['pm10'].notna().sum()):,}")
    print(f"Quality report: {len(quality)} stations")
    print(f"Forecast metric rows: {len(metrics)}")
    print(f"Forecast rows: {len(forecasts)}")


if __name__ == "__main__":
    main()
