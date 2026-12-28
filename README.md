# ASTUR-AIR Intelligence

Primera implementación reproducible del proyecto de análisis de PM10 en Asturias.

## Contenido generado

- `data/processed/pm10_clean.csv`: serie mensual larga, una fila por estación y mes.
- `data/processed/pm10_wide.csv`: matriz mensual por estación.
- `data/processed/data_quality_report.csv`: cobertura, estadísticas y huecos por estación.
- `data/predictions/model_metrics.csv`: métricas de walk-forward por estación/modelo/horizonte, baseline comparativo.
- `data/predictions/forecast_1m.csv`, `forecast_3m.csv`, `forecast_6m.csv`: previsiones por estación.
- `data/predictions/model_predictions_backtest.csv`: predicciones históricas fuera de muestra.
- `reports/02_model_evaluation_report.md`: auditoría de modelos, baseline, fuga de información y validación temporal.
- `reports/anomaly_detection_report.md`: anomalías mediante IQR, z-score estacional y Isolation Forest.
- `reports/trend_analysis_report.md`: Mann–Kendall, Theil–Sen y detección penalizada de cambios estructurales.
- `reports/spatial_analysis_report.md`: correlaciones y asociaciones con desfases en meses coincidentes.
- `reports/charts/`: gráficos de evolución, cobertura, estacionalidad, distribuciones y correlaciones.

Los valores originales se conservan. Las mediciones ausentes se mantienen como `NaN`; no se sustituyen por cero ni se imputan.

## Requisitos

```powershell
py -m pip install -r requirements.txt
```

## Ejecutar el pipeline

Coloque `pm10_asturias.xlsx` en `data/raw/` y ejecute:

```powershell
py src\data_processing\pipeline.py
```

Antes de publicar el dashboard, exporta el snapshot que consume el sitio estático:

```powershell
py -m scripts.export_static_dashboard
```

Ejecutar las pruebas focalizadas de la validación temporal y cambios estructurales:

```powershell
py -m unittest discover -s tests -v
```

## Evaluación y analítica avanzada

La evaluación predictiva usa validación walk-forward expansiva, purga del entrenamiento para que sus etiquetas estén disponibles en cada origen, y hasta 24 orígenes temporales por estación. El naive estacional está alineado al mes objetivo. Solo se elige un modelo ML para las previsiones finales si mejora tanto MAE como RMSE frente al baseline; en otro caso se conserva el baseline.

Las previsiones incluyen fecha de generación UTC, horizonte e identificador de versión. Los faltantes nunca se imputan y una fila con retardos incompletos se excluye.

Los informes espaciales se limitan a asociaciones temporales. El mapa usa puntos orientativos de las localidades/barrios indicados, no coordenadas verificadas de los sensores.

Para probar el sitio completo en local:

```powershell
Set-Location frontend
npm ci
npm run dev
```

La URL local de Vite sirve también el snapshot estático; no hace falta iniciar la API.

El mapa usa teselas públicas de OpenStreetMap y muestra la atribución requerida. No necesita API key ni configuración de credenciales; solo requiere conexión a Internet para cargar los mapas base. El tema oscuro se aplica mediante CSS al mapa.
