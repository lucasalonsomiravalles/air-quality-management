# Informe inicial de calidad y modelado PM10

## Resumen

- Periodo: 1995-01 a 2026-11.
- Estaciones: 20.
- Filas de la matriz larga: 7,660.
- Mediciones disponibles: 6,087.
- Mediciones ausentes: 1,573.
- Los ausentes se mantienen como `NaN`; no se han imputado ni sustituido por cero.

## Cobertura dentro del periodo observado

- **Gijón Lauredal**: 100.0% (60 mediciones).
- **Gijón Montevil**: 99.5% (202 mediciones).
- **Gijón Constitución**: 99.5% (381 mediciones).
- **Langreo Merián**: 99.4% (309 mediciones).
- **Castrillón**: 99.3% (142 mediciones).
- **Gijón Argentina**: 99.2% (380 mediciones).
- **Gijón Bárbara**: 98.5% (131 mediciones).
- **Mieres**: 97.9% (279 mediciones).

## Cobertura predictiva

Se generan previsiones para las 20 estaciones disponibles. Gijón Lauredal utiliza el baseline estacional porque su serie aún no alcanza el mínimo requerido para entrenar modelos ML.

La evaluación predictiva actualizada y walk-forward está en `reports/02_model_evaluation_report.md`.

## Archivos generados

- `data/processed/pm10_clean.csv`
- `data/processed/pm10_wide.csv`
- `data/processed/data_quality_report.csv`
- `data/predictions/model_metrics.csv`
- `reports/charts/`