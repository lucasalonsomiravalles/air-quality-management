export type Station = {
  station_id: string
  station: string
  measurement_count: number
  coverage_observed_pct: number
  mean_pm10: number | null
  std_pm10: number | null
  first_measurement: string
  last_measurement: string
}

export type Overview = {
  period_start: string
  period_end: string
  station_count: number
  measurements_available: number
  missing_measurements: number
  latest_month_mean_pm10: number | null
  stations_reporting_latest_month: number
  monthly_mean: Array<{ date: string; pm10: number }>
}

export type HistoryRecord = { date: string; pm10: number | null }

export type Forecast = {
  station_id: string
  station: string
  origin_date: string
  target_date: string
  horizon_months: number
  predicted_pm10: number
  selected_model: string
  model_version: string
  generated_at_utc: string
}

export type Metric = {
  station_id: string
  station: string
  horizon_months: number
  model: string
  mae: number
  rmse: number
  r2: number | null
  baseline_mae: number
  baseline_rmse: number
}

export type AnomalyEvent = {
  date: string
  station_id: string
  station: string
  pm10: number
  iqr_global: boolean
  zscore_global_flag: boolean
  iqr_seasonal: boolean
  zscore_seasonal_flag: boolean
  isolation_forest_flag: boolean
}

export type AnomalyResponse = {
  flagged_station_months: number
  events: AnomalyEvent[]
}

export type Trend = {
  station_id: string
  station: string
  measurements: number
  start_date: string
  end_date: string
  mann_kendall_tau: number
  mann_kendall_p_value: number
  theil_sen_slope_per_year: number
  theil_sen_slope_ci_low: number
  theil_sen_slope_ci_high: number
  rolling_12_month_mean: number | null
}

export type Relationship = {
  station_a_id: string
  station_a: string
  station_b_id: string
  station_b: string
  overlapping_months: number
  pearson_correlation: number
  best_lag_months_station_b_after_a: number
  best_lagged_correlation: number
}

export type StationData = {
  history: HistoryRecord[]
  forecasts: Forecast[]
  metrics: Metric[]
  anomalies: AnomalyResponse
  trends: Trend[]
  relationships: Relationship[]
}

export type DashboardData = {
  schema_version: number
  overview: Overview
  stations: Station[]
  station_data: Record<string, StationData>
}

