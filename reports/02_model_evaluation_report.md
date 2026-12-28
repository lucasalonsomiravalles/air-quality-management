# 02 · Informe de evaluación de modelos

## Diseño de validación

- Validación walk-forward expansiva: cada origen se evalúa cronológicamente.
- Horizonte 1, 3 y 6 meses, con hasta 24 orígenes recientes por estación.
- El entrenamiento en cada origen excluye toda muestra cuyo objetivo sea posterior al origen (`target_date <= origin_date`).
- Las variables se construyen únicamente con PM10 observado hasta el mes de origen; huecos no se imputan.
- Baseline: naive estacional alineado al mes objetivo (misma estación del año, 12 meses antes).
- MAE y RMSE son criterios primarios; R² es complementario y puede ser negativo.

## Conclusión ejecutiva

Algún modelo ML supera al baseline simultáneamente en MAE y RMSE en 54 de 57 combinaciones estación-horizonte. Promedio baseline: MAE 3.86, RMSE 4.98; promedio de los modelos con menor MAE por combinación: MAE 2.87, RMSE 3.57.
El R² del modelo con menor MAE es negativo en 50 de 57 combinaciones. Por tanto, hay mejora sobre la referencia estacional, pero la capacidad explicativa sigue siendo limitada y no debe interpretarse como una predicción precisa en todos los casos.

## Errores según horizonte y periodo

| Horizonte | MAE medio del mejor modelo/estación | RMSE medio del mejor modelo/estación |
|---:|---:|---:|
| 1 m | 2.76 | 3.40 |
| 3 m | 2.94 | 3.68 |
| 6 m | 2.92 | 3.64 |

En promedio, el error aumenta ligeramente con el horizonte, pero la evolución no es uniforme entre estaciones. Los errores por año calendario están abajo; los años con pocos meses de prueba deben leerse con cautela.

| Año objetivo | Modelo | MAE medio | RMSE medio | Meses evaluados (suma) |
|---:|---|---:|---:|---:|
| 2021 | random_forest | 1.62 | 2.11 | 23.0 |
| 2021 | linear_regression | 1.84 | 2.35 | 23.0 |
| 2021 | naive_estacional | 2.92 | 3.79 | 23.0 |
| 2022 | linear_regression | 3.10 | 3.89 | 6.0 |
| 2022 | random_forest | 5.24 | 5.64 | 6.0 |
| 2022 | naive_estacional | 6.00 | 7.21 | 6.0 |
| 2024 | naive_estacional | 3.50 | 3.58 | 83.0 |
| 2024 | random_forest | 3.63 | 3.70 | 83.0 |
| 2024 | linear_regression | 4.60 | 4.63 | 83.0 |
| 2025 | linear_regression | 3.59 | 4.25 | 662.0 |
| 2025 | random_forest | 3.93 | 4.70 | 662.0 |
| 2025 | naive_estacional | 4.46 | 5.68 | 662.0 |
| 2026 | linear_regression | 2.99 | 3.56 | 594.0 |
| 2026 | random_forest | 3.00 | 3.60 | 594.0 |
| 2026 | naive_estacional | 3.26 | 3.94 | 594.0 |

## Resultado por estación y horizonte

| Estación | Horizonte | Mejor MAE | MAE | RMSE | R² | ¿Mejora ambas frente al baseline? |
|---|---:|---|---:|---:|---:|---|
| Avilés Guitarra | 1 m | linear_regression | 2.07 | 2.46 | -0.123 | Sí |
| Avilés Guitarra | 3 m | linear_regression | 2.23 | 2.80 | -0.459 | Sí |
| Avilés Guitarra | 6 m | linear_regression | 2.76 | 3.39 | -1.136 | Sí |
| Avilés Llano | 1 m | random_forest | 2.21 | 2.54 | -0.222 | Sí |
| Avilés Llano | 3 m | random_forest | 2.56 | 2.97 | -0.667 | Sí |
| Avilés Llano | 6 m | random_forest | 2.54 | 3.04 | -0.743 | Sí |
| Avilés Llaranes | 1 m | linear_regression | 2.88 | 3.38 | -0.838 | Sí |
| Avilés Llaranes | 3 m | linear_regression | 3.24 | 3.69 | -1.200 | Sí |
| Avilés Llaranes | 6 m | naive_estacional | 4.71 | 6.33 | -5.465 | No |
| Cangas | 1 m | linear_regression | 2.67 | 3.05 | 0.110 | Sí |
| Cangas | 3 m | linear_regression | 3.05 | 3.60 | -0.240 | Sí |
| Cangas | 6 m | linear_regression | 3.01 | 3.37 | -0.085 | Sí |
| Castrillón | 1 m | linear_regression | 2.53 | 3.45 | -0.303 | Sí |
| Castrillón | 3 m | random_forest | 2.60 | 3.77 | -0.554 | Sí |
| Castrillón | 6 m | linear_regression | 2.48 | 3.30 | -0.191 | Sí |
| Gijón Argentina | 1 m | random_forest | 4.27 | 5.12 | -0.537 | Sí |
| Gijón Argentina | 3 m | linear_regression | 3.71 | 4.86 | -0.385 | Sí |
| Gijón Argentina | 6 m | linear_regression | 3.16 | 4.08 | 0.026 | Sí |
| Gijón Bárbara | 1 m | linear_regression | 2.63 | 3.11 | -0.096 | Sí |
| Gijón Bárbara | 3 m | random_forest | 2.64 | 3.34 | -0.262 | Sí |
| Gijón Bárbara | 6 m | linear_regression | 2.43 | 3.18 | -0.143 | Sí |
| Gijón Castilla | 1 m | linear_regression | 2.93 | 3.33 | -0.155 | Sí |
| Gijón Castilla | 3 m | linear_regression | 3.06 | 3.57 | -0.328 | Sí |
| Gijón Castilla | 6 m | linear_regression | 2.25 | 2.89 | 0.129 | Sí |
| Gijón Constitución | 1 m | random_forest | 2.71 | 3.36 | -1.225 | Sí |
| Gijón Constitución | 3 m | linear_regression | 2.67 | 3.24 | -1.067 | Sí |
| Gijón Constitución | 6 m | linear_regression | 2.92 | 3.51 | -1.424 | Sí |
| Gijón Montevil | 1 m | random_forest | 3.10 | 3.89 | -0.364 | Sí |
| Gijón Montevil | 3 m | random_forest | 3.16 | 3.82 | -0.317 | Sí |
| Gijón Montevil | 6 m | random_forest | 3.05 | 3.76 | -0.278 | Sí |
| Langreo Merián | 1 m | linear_regression | 2.02 | 2.44 | -0.418 | Sí |
| Langreo Merián | 3 m | linear_regression | 2.07 | 2.63 | -0.646 | Sí |
| Langreo Merián | 6 m | linear_regression | 1.79 | 2.22 | -0.168 | Sí |
| Langreo Sama | 1 m | random_forest | 2.40 | 2.80 | -0.740 | Sí |
| Langreo Sama | 3 m | random_forest | 2.30 | 2.83 | -0.781 | Sí |
| Langreo Sama | 6 m | random_forest | 2.04 | 2.68 | -0.590 | Sí |
| Mieres | 1 m | random_forest | 2.78 | 3.23 | -0.289 | Sí |
| Mieres | 3 m | random_forest | 2.87 | 3.32 | -0.364 | Sí |
| Mieres | 6 m | random_forest | 2.85 | 3.29 | -0.340 | Sí |
| Oviedo Deportes | 1 m | linear_regression | 3.16 | 4.17 | 0.255 | Sí |
| Oviedo Deportes | 3 m | linear_regression | 3.46 | 4.67 | 0.067 | Sí |
| Oviedo Deportes | 6 m | linear_regression | 4.27 | 5.33 | -0.215 | Sí |
| Oviedo Purificación | 1 m | linear_regression | 3.38 | 4.25 | 0.063 | Sí |
| Oviedo Purificación | 3 m | naive_estacional | 4.00 | 5.30 | -0.418 | No |
| Oviedo Purificación | 6 m | naive_estacional | 3.75 | 4.90 | 0.100 | No |
| Oviedo Toros | 1 m | linear_regression | 3.40 | 4.44 | -0.850 | Sí |
| Oviedo Toros | 3 m | linear_regression | 3.90 | 4.83 | -1.193 | Sí |
| Oviedo Toros | 6 m | linear_regression | 3.91 | 4.65 | -1.029 | Sí |
| Oviedo Trubia | 1 m | random_forest | 2.52 | 3.14 | -1.040 | Sí |
| Oviedo Trubia | 3 m | random_forest | 2.55 | 2.94 | -0.790 | Sí |
| Oviedo Trubia | 6 m | linear_regression | 2.57 | 3.05 | -0.928 | Sí |
| San Martín | 1 m | random_forest | 1.99 | 2.65 | -0.505 | Sí |
| San Martín | 3 m | random_forest | 2.35 | 3.03 | -0.965 | Sí |
| San Martín | 6 m | random_forest | 2.03 | 2.51 | -0.355 | Sí |
| Siero | 1 m | random_forest | 2.86 | 3.72 | -0.343 | Sí |
| Siero | 3 m | random_forest | 3.43 | 4.73 | -1.171 | Sí |
| Siero | 6 m | random_forest | 2.94 | 3.73 | -0.350 | Sí |

## Rendimiento agregado y horizonte

| Horizonte | Modelo | MAE medio | RMSE medio |
|---:|---|---:|---:|
| 1 m | linear_regression | 2.94 | 3.58 |
| 1 m | random_forest | 3.05 | 3.82 |
| 1 m | naive_estacional | 3.87 | 4.99 |
| 3 m | linear_regression | 3.46 | 4.21 |
| 3 m | random_forest | 3.51 | 4.36 |
| 3 m | naive_estacional | 3.86 | 4.99 |
| 6 m | linear_regression | 3.52 | 4.25 |
| 6 m | random_forest | 3.62 | 4.47 |
| 6 m | naive_estacional | 3.85 | 4.96 |

Las medias agregadas por algoritmo se muestran como referencia; la comparación entre horizontes debe considerar también la tabla anterior, que promedia el mejor modelo de cada estación.

## Fuga de información y orden temporal

El objetivo está fechado en `origin_date + horizonte`; los retardos y medias móviles terminan en el mes de origen. En cada iteración, las etiquetas de entrenamiento deben ser conocidas en el origen, y se excluye la observación de prueba del entrenamiento. Los CSV de predicciones permiten verificar `target_date > origin_date` y la cronología.

## Selección de modelo para previsiones

Por estación y horizonte se selecciona un modelo ML solo si mejora simultáneamente MAE y RMSE del baseline en walk-forward. En otro caso se conserva el baseline. La selección utiliza estos mismos resultados de validación, por lo que son una estimación de selección y no un test independiente para la comparación final.

Nota: la validación mide capacidad predictiva retrospectiva y no prueba causalidad ni garantiza el comportamiento futuro.