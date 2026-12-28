# Informe de detección de anomalías

Se detectaron 302 meses con al menos un indicador activado (302 sumando conteos por estación; un mismo mes puede aparecer en varios métodos).

Métodos: IQR global, z-score global (|z| ≥ 3), IQR por mes del año, z-score por mes del año e Isolation Forest con contaminación configurada al 3%.
Las anomalías son candidatas estadísticas, no confirmación de episodio real ni error instrumental.

Estaciones con más meses marcados:
- Oviedo Purificación: 42
- Avilés Llano: 23
- Oviedo Toros: 20
- Gijón Argentina: 19
- Gijón Castilla: 19

Resultados detallados: `data/processed/anomaly_events.csv` y `data/processed/anomaly_summary.csv`.