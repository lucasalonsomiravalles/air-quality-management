# Informe de tendencias y cambios estructurales

Mann–Kendall se usa para evaluar tendencia monotónica y Theil–Sen para la pendiente robusta. La prueba puede ser sensible a autocorrelación; los p-valores son exploratorios.
Un algoritmo de segmentación dinámica con penalización busca cambios de nivel en segmentos de meses consecutivos; los huecos separan segmentos y no se imputan.

| Estación | Pendiente Theil–Sen/año | IC 95% | Kendall tau | p-valor | Cambios detectados |
|---|---:|---:|---:|---:|---:|
| Avilés Guitarra | -1.796 | [-1.927, -1.674] | -0.696 | 2.956e-86 | 4 |
| Avilés Llano | -1.837 | [-1.975, -1.714] | -0.723 | 1.382e-91 | 5 |
| Avilés Llaranes | -1.479 | [-1.568, -1.389] | -0.718 | 2.165e-91 | 3 |
| Cangas | -0.917 | [-1.012, -0.828] | -0.626 | 5.631e-59 | 3 |
| Castrillón | -0.282 | [-0.476, -0.000] | -0.176 | 0.002574 | 2 |
| Gijón Argentina | -1.500 | [-1.636, -1.364] | -0.602 | 2.001e-67 | 6 |
| Gijón Bárbara | -0.000 | [-0.321, 0.120] | -0.042 | 0.4885 | 1 |
| Gijón Castilla | -1.263 | [-1.398, -1.125] | -0.614 | 2.307e-59 | 3 |
| Gijón Constitución | -1.263 | [-1.373, -1.152] | -0.612 | 1.886e-69 | 5 |
| Gijón Lauredal | -0.787 | [-2.182, 0.706] | -0.082 | 0.361 | 0 |
| Gijón Montevil | -0.561 | [-0.686, -0.440] | -0.396 | 4.188e-16 | 2 |
| Langreo Merián | -1.091 | [-1.208, -0.965] | -0.539 | 5.871e-44 | 4 |
| Langreo Sama | -1.714 | [-1.854, -1.585] | -0.694 | 1.465e-85 | 3 |
| Mieres | -0.889 | [-1.000, -0.771] | -0.498 | 3.134e-34 | 4 |
| Oviedo Deportes | -2.328 | [-2.488, -2.154] | -0.711 | 2.224e-91 | 4 |
| Oviedo Purificación | -1.052 | [-1.232, -0.893] | -0.578 | 1.787e-49 | 2 |
| Oviedo Toros | -1.695 | [-1.818, -1.565] | -0.735 | 2.326e-97 | 5 |
| Oviedo Trubia | -0.980 | [-1.108, -0.848] | -0.459 | 6.216e-37 | 4 |
| San Martín | -1.732 | [-1.840, -1.625] | -0.775 | 2.29e-100 | 2 |
| Siero | -1.978 | [-2.118, -1.826] | -0.671 | 1.117e-80 | 4 |

La pendiente se expresa en unidades PM10 por año. Un resultado estadístico no atribuye la tendencia a una causa concreta.

Archivos: `data/processed/trend_metrics.csv`, `data/processed/structural_breaks.csv` y `data/processed/annual_station_statistics.csv`.