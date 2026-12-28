from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from backend.tools import analytics


OUTPUT = ROOT / "frontend" / "public" / "data" / "dashboard.json"


def export_dashboard() -> Path:
    stations = analytics.list_stations()
    forecasts = analytics.load_forecasts()
    station_data = {}
    for station in stations:
        station_id = station["station_id"]
        trend_data = analytics.analyze_trends(station_id)
        station_forecasts = forecasts.loc[
            forecasts["station_id"] == station_id
        ].sort_values("horizon_months")
        station_data[station_id] = {
            "history": analytics.station_history(station_id)["records"],
            "forecasts": analytics.clean_data(
                station_forecasts.to_dict(orient="records")
            ),
            "metrics": analytics.model_metrics(station_id),
            "anomalies": analytics.anomaly_events(station_id, limit=30),
            "trends": [trend_data["trend"]],
            "relationships": analytics.station_relationships(station_id, limit=10),
        }

    payload = {
        "schema_version": 1,
        "overview": analytics.overview(),
        "stations": stations,
        "station_data": station_data,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = OUTPUT.with_suffix(".json.tmp")
    temporary_output.write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        encoding="utf-8",
    )
    temporary_output.replace(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    output_path = export_dashboard()
    print(f"Dashboard data exported: {output_path} ({output_path.stat().st_size:,} bytes)")
