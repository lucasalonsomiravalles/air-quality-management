# Air Quality Management

Air Quality Management is a PM10 air-quality dashboard for Asturias. It combines historical station data, forecasts, anomalies, trends, and station relationships in a static React interface.

## Features

- Two-page dashboard:
  - Interactive PM10 station map with three risk levels
  - Station detail page with history, forecasts, anomalies, trends, and related stations
- Public OpenStreetMap tiles with no map API key
- Responsive dark-blue interface
- Walk-forward PM10 forecasts for 3, 6, and 12 months
- Reproducible Python data pipeline and tests

## Requirements

- Python 3.10 or newer
- Node.js 22 or newer
- npm

Install the Python dependencies:

```powershell
py -m pip install -r requirements.txt
```

Install the frontend dependencies:

```powershell
cd frontend
npm ci
```

## Run the Dashboard Locally

From the project root:

```powershell
npm --prefix frontend run dev
```

Then open:

```text
http://127.0.0.1:5173
```

To enter the frontend directory instead:

```powershell
cd frontend
npm run dev
```

The dashboard reads `frontend/public/data/dashboard.json`. It does not require the FastAPI backend.

## Regenerate the Data

Place the source workbook at:

```text
data/raw/pm10_asturias.xlsx
```

Run the processing pipeline:

```powershell
py src\data_processing\pipeline.py
```

This generates the processed CSV files and forecast CSV files under `data/`.

Export the static dashboard snapshot:

```powershell
py -m scripts.export_static_dashboard
```

The export writes:

```text
frontend/public/data/dashboard.json
```

## Validation

Run the Python tests:

```powershell
py -m unittest discover -s tests -v
```

Run frontend checks:

```powershell
cd frontend
npm run build
npm run lint
```

## Data and Method Notes

- Missing PM10 measurements remain missing; they are not imputed or replaced with zero.
- Forecasts use station-specific Random Forest and HistGradientBoosting models with walk-forward validation.
- A model is selected only when it improves both MAE and RMSE versus the seasonal baseline.
- Gijón Lauredal uses the seasonal baseline because its series is too short for the ML training minimum.
- The map uses approximate reference locations, not verified sensor coordinates.
- Map tiles come from public OpenStreetMap servers and do not require an API key.
- Correlations describe temporal associations and do not imply causation or geographic proximity.

## License

Add your preferred license before publishing the repository.
