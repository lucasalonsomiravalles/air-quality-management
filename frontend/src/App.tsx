import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  ChevronDown,
  CircleHelp,
  Gauge,
  LoaderCircle,
  Map,
  MapPin,
  Sparkles,
  Wind,
} from 'lucide-react'
import './App.css'
import { formatMonth, formatNumber } from './format'
import type {
  AnomalyEvent,
  DashboardData,
  Forecast,
  HistoryRecord,
  Metric,
  Relationship,
  Station,
  StationData,
  Trend,
} from './dashboardTypes'

const HistoryChart = lazy(() => import('./HistoryChart'))
const StationMap = lazy(() => import('./StationMap'))
const DEFAULT_STATION = 'gijon_argentina'

const number = formatNumber
const month = formatMonth

const percent = (value: number | null | undefined) =>
  value == null || !Number.isFinite(value) ? '—' : `${number(value)}%`

const pValue = (value: number | null | undefined) =>
  value == null || !Number.isFinite(value)
    ? '—'
    : value < 0.0001
      ? '<0.0001'
      : number(value, 4)

const errorText = (error: unknown) =>
  error instanceof Error ? error.message : 'The request could not be completed.'

type Page = 'map' | 'station'

function App() {
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null)
  const [stations, setStations] = useState<Station[]>([])
  const [selectedStation, setSelectedStation] = useState(DEFAULT_STATION)
  const [activePage, setActivePage] = useState<Page>('map')
  const [history, setHistory] = useState<HistoryRecord[]>([])
  const [forecasts, setForecasts] = useState<Forecast[]>([])
  const [metrics, setMetrics] = useState<Metric[]>([])
  const [anomalies, setAnomalies] = useState<StationData['anomalies'] | null>(null)
  const [trends, setTrends] = useState<Trend[]>([])
  const [relationships, setRelationships] = useState<Relationship[]>([])
  const [dataError, setDataError] = useState('')
  const [loadedStation, setLoadedStation] = useState('')
  const stationLoading = selectedStation !== loadedStation

  const selectedName =
    stations.find((station) => station.station_id === selectedStation)?.station
    ?? 'Gijón Argentina'

  const applyStationData = useCallback((data: StationData) => {
    setHistory(data.history)
    setForecasts(data.forecasts)
    setMetrics(data.metrics)
    setAnomalies(data.anomalies)
    setTrends(data.trends)
    setRelationships(data.relationships)
  }, [])

  const loadStation = useCallback((stationId: string) => {
    const stationData = dashboardData?.station_data[stationId]
    if (!stationData) {
      setDataError(`No published data is available for station ${stationId}.`)
      return
    }
    applyStationData(stationData)
    setDataError('')
    setLoadedStation(stationId)
  }, [applyStationData, dashboardData])

  useEffect(() => {
    let active = true
    const loadDashboard = async () => {
      try {
        const response = await fetch(`${import.meta.env.BASE_URL}data/dashboard.json`)
        if (!response.ok) {
          throw new Error(`Static dashboard data could not be loaded (HTTP ${response.status}).`)
        }
        const data = await response.json() as DashboardData
        if (data.schema_version !== 1 || !data.station_data[DEFAULT_STATION]) {
          throw new Error('The dashboard data file has an incompatible format.')
        }
        if (!active) return
        setDashboardData(data)
        setStations(data.stations)
        applyStationData(data.station_data[DEFAULT_STATION])
        setLoadedStation(DEFAULT_STATION)
      } catch (error) {
        if (active) {
          setDataError(errorText(error))
          setLoadedStation(DEFAULT_STATION)
        }
      }
    }
    void loadDashboard()
    return () => {
      active = false
    }
  }, [applyStationData])

  const observedHistory = useMemo(
    () => history.filter((record) => record.pm10 != null),
    [history],
  )
  const currentTrend = trends[0]
  const forecastUnavailable = !stationLoading && forecasts.length === 0
  const latestPm10 = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(dashboardData?.station_data ?? {}).map(([stationId, stationData]) => [
          stationId,
          [...stationData.history].reverse().find((record) => record.pm10 != null)?.pm10 ?? null,
        ]),
      ),
    [dashboardData],
  )
  const openStation = useCallback((stationId: string) => {
    setSelectedStation(stationId)
    loadStation(stationId)
    setActivePage('station')
  }, [loadStation])
  const anomalyMethods = (event: AnomalyEvent) =>
    [
      event.iqr_global && 'IQR',
      event.zscore_global_flag && 'Z-score',
      event.iqr_seasonal && 'Seasonal IQR',
      event.zscore_seasonal_flag && 'Seasonal Z-score',
      event.isolation_forest_flag && 'Isolation Forest',
    ].filter(Boolean)

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand brand-button" type="button" onClick={() => setActivePage('map')} aria-label="ASTUR-AIR map">
          <span className="brand-symbol"><Wind size={21} strokeWidth={2.4} /></span>
          <span>
            <strong>AIR<span>QUALITY</span></strong>
            <small>MANAGEMENT</small>
          </span>
        </button>

        <div className="nav-caption">DASHBOARD</div>
        <nav className="main-nav" aria-label="Primary navigation">
          <button className={`nav-item ${activePage === 'map' ? 'active' : ''}`} type="button" onClick={() => setActivePage('map')}>
            <Map size={17} /> Map
          </button>
          <button className={`nav-item ${activePage === 'station' ? 'active' : ''}`} type="button" onClick={() => setActivePage('station')}>
            <Activity size={17} /> Details
          </button>
        </nav>
      </aside>

      <main className="main-content">

        <div className="page-content">
          {activePage === 'map' ? (
            <>
              <section className="page-heading map-page-heading">
                <div>
                  <div className="eyebrow"><span className="eyebrow-line" /> AIR QUALITY STATIONS MAP</div>
                  <h1>Explore the <span className="heading-period">PM10 monitoring stations in Asturias.</span></h1>
                  <p className="page-subtitle">Select a station to open its history, forecasts, anomalies and trends.</p>
                </div>
              </section>

              <div className="map-viewport">
                <Suspense fallback={<div className="chart-empty"><LoaderCircle className="spin" /></div>}>
                  <StationMap
                    stations={stations}
                    selectedStation={selectedStation}
                    latestPm10={latestPm10}
                    onSelectStation={openStation}
                  />
                </Suspense>
                <div className="map-legend" role="note" aria-label="Indicative PM10 risk levels">
                  <strong>PM10 risk levels</strong>
                  <span><i className="legend-low" /> Low risk · ≤ 20 µg/m³</span>
                  <span><i className="legend-moderate" /> Moderate risk · 21–35 µg/m³</span>
                  <span><i className="legend-high" /> High risk · &gt; 35 µg/m³</span>
                </div>
              </div>
            </>
          ) : (
          <>
          <section className="page-heading" id="overview">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> STATION INTELLIGENCE · ASTURIAS</div>
              <h1>Station <span className="heading-period">details.</span></h1>
              <p className="page-subtitle">Historical PM10, forecasts, anomalies and long-term trends.</p>
            </div>
            <label className="station-select-wrap" htmlFor="station-select">
              <span>ACTIVE STATION</span>
              <div className="station-select-control">
                <MapPin size={16} />
                <select
                  id="station-select"
                  value={selectedStation}
                  onChange={(event) => {
                    const stationId = event.target.value
                    setSelectedStation(stationId)
                    void loadStation(stationId)
                  }}
                >
                  {stations.map((station) => (
                    <option value={station.station_id} key={station.station_id}>{station.station}</option>
                  ))}
                </select>
                <ChevronDown size={15} />
              </div>
            </label>
          </section>

          {dataError && (
            <div className="error-banner" role="alert">
              <AlertTriangle size={18} />
              <div><strong>Dashboard data could not be loaded</strong><span>{dataError}</span></div>
            </div>
          )}

          <section className="kpi-grid station-kpi-grid" aria-label="Station indicators">
            <article className="kpi-card">
              <div className="kpi-top"><span>COVERAGE · {selectedName.toUpperCase()}</span><span className="kpi-icon"><Gauge size={17} /></span></div>
              <div className="kpi-value">{percent(stations.find((station) => station.station_id === selectedStation)?.coverage_observed_pct)}</div>
              <div className="kpi-foot">Within the station's observed period</div>
            </article>
          </section>

          <section className="content-grid" id="stations">
            <article className="panel history-panel">
              <div className="panel-heading">
                <div>
                  <div className="panel-kicker"><span className="live-dot" /> HISTORICAL SERIES</div>
                  <h2>PM10 evolution</h2>
                  <p className="panel-description">{selectedName} · observed monthly values</p>
                </div>
                <span className="panel-period">1995 — 2026</span>
              </div>
              <div className="history-summary">
                <span className="history-current">{number(observedHistory.at(-1)?.pm10)} <small>µg/m³</small></span>
                <span className="history-latest">Latest reading · {observedHistory.at(-1)?.date ? month(observedHistory.at(-1)!.date) : '—'}</span>
              </div>
              <div className="chart-wrap">
                {history.length ? (
                  <Suspense fallback={<div className="chart-empty"><LoaderCircle className="spin" /></div>}>
                    <HistoryChart data={history} />
                  </Suspense>
                ) : (
                  <div className="chart-empty">{stationLoading ? <LoaderCircle className="spin" /> : 'No data to display'}</div>
                )}
              </div>
              <div className="chart-legend"><span className="legend-line" /> Observed PM10 <span className="legend-note">Missing periods are not interpolated</span></div>
            </article>

            <article className="panel station-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">STATION SUMMARY</div>
                  <h2>{selectedName}</h2>
                </div>
                <span className="station-badge"><Activity size={14} /> Monthly</span>
              </div>
              <div className="station-stats">
                <div className="station-stat"><span>Historical mean</span><strong>{number(stations.find((station) => station.station_id === selectedStation)?.mean_pm10)} <small>µg/m³</small></strong></div>
                <div className="station-stat"><span>Standard deviation</span><strong>{number(stations.find((station) => station.station_id === selectedStation)?.std_pm10)} <small>µg/m³</small></strong></div>
                <div className="station-stat"><span>Valid measurements</span><strong>{number(stations.find((station) => station.station_id === selectedStation)?.measurement_count, 0)}</strong></div>
                <div className="station-stat"><span>Available period</span><strong className="date-range">{stations.find((station) => station.station_id === selectedStation)?.first_measurement ? `${month(stations.find((station) => station.station_id === selectedStation)!.first_measurement)} — ${month(stations.find((station) => station.station_id === selectedStation)!.last_measurement)}` : '—'}</strong></div>
              </div>
              {forecastUnavailable && (
                <div className="station-callout forecast-warning" role="note">
                  <div className="callout-icon"><AlertTriangle size={17} /></div>
                  <p>This station has too few observations to generate reliable forecasts.</p>
                </div>
              )}
              <div className="station-callout">
                <div className="callout-icon"><CircleHelp size={17} /></div>
                <p>Coverage is calculated between the first and last observed month; it does not represent the official operating period.</p>
              </div>
            </article>
          </section>

          {!stationLoading && forecasts.length > 0 && (
          <section className="panel forecast-panel" id="predictions">
            <div className="panel-heading">
              <div>
                <div className="panel-kicker"><span className="forecast-mark"><Sparkles size={13} /></span> MACHINE LEARNING</div>
                <h2>Forecasts for {selectedName}</h2>
                <p className="panel-description">Station-specific model · walk-forward temporal validation</p>
              </div>
            </div>
            <div className="forecast-grid">
              {[1, 3, 6].map((horizon) => {
                const forecast = forecasts.find((item) => item.horizon_months === horizon)
                const metric = metrics.find(
                  (item) => item.model === forecast?.selected_model && item.horizon_months === horizon,
                )
                return (
                  <article className="forecast-card" key={horizon}>
                    <div className="forecast-card-head">
                      <span className="forecast-horizon">+{horizon} <small>{horizon === 1 ? 'MONTH' : 'MONTHS'}</small></span>
                      {forecast && <span className="model-tag">{forecast.selected_model === 'naive_estacional' ? 'Baseline' : forecast.selected_model === 'linear_regression' ? 'Linear regression' : 'Random Forest'}</span>}
                    </div>
                    <div className="forecast-value">{number(forecast?.predicted_pm10)} <small>µg/m³</small></div>
                    <div className="forecast-target">Target · {forecast?.target_date ? month(forecast.target_date) : '—'}</div>
                    <div className="forecast-divider" />
                    <div className="forecast-meta"><span>Validation MAE</span><strong>{number(metric?.mae)} µg/m³</strong></div>
                    <div className="forecast-meta"><span>Validation RMSE</span><strong>{number(metric?.rmse)} µg/m³</strong></div>
                  </article>
                )
              })}
            </div>
            <div className="forecast-disclaimer"><AlertTriangle size={14} /> Retrospective estimates; not observations or a health alert. Generated from the available CSV files.</div>
          </section>
          )}

          <section className="analytics-grid" id="analytics">
            <article className="panel anomalies-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker"><span className="anomaly-mark" /> STATISTICAL CONTROL</div>
                  <h2>Detected anomalies</h2>
                  <p className="panel-description">{selectedName} · {anomalies?.flagged_station_months ?? '—'} flagged months</p>
                </div>
                <span className="panel-icon amber"><AlertTriangle size={17} /></span>
              </div>
              <div className="anomaly-list">
                {anomalies?.events.slice(0, 5).map((event) => (
                  <div className="anomaly-row" key={`${event.date}-${event.pm10}`}>
                    <span className="anomaly-date">{month(event.date)}</span>
                    <strong>{number(event.pm10)} <small>µg/m³</small></strong>
                    <span className="anomaly-methods">{anomalyMethods(event).slice(0, 2).join(' · ') || 'Statistical indicator'}</span>
                  </div>
                ))}
                {!anomalies?.events.length && <div className="empty-inline">No anomalies were flagged in this period.</div>}
              </div>
              <p className="micro-disclaimer">A statistical flag does not by itself confirm a real-world event.</p>
            </article>

            <article className="panel trend-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">LONG-TERM TREND</div>
                  <h2>{currentTrend ? (currentTrend.theil_sen_slope_per_year < 0 ? 'Downward trend' : 'Upward trend') : 'Trend'}</h2>
                  <p className="panel-description">Robust Theil–Sen estimate</p>
                </div>
                <span className={`trend-icon ${currentTrend && currentTrend.theil_sen_slope_per_year < 0 ? 'down' : ''}`}>
                  {currentTrend && currentTrend.theil_sen_slope_per_year < 0 ? <ArrowDownRight size={20} /> : <ArrowUpRight size={20} />}
                </span>
              </div>
              <div className="trend-slope">{number(currentTrend?.theil_sen_slope_per_year, 2)} <small>µg/m³ per year</small></div>
              <div className="trend-range">95% CI · [{number(currentTrend?.theil_sen_slope_ci_low, 2)}, {number(currentTrend?.theil_sen_slope_ci_high, 2)}]</div>
              <div className="trend-foot">
                <span>Mann–Kendall · τ {number(currentTrend?.mann_kendall_tau, 2)}</span>
                <span>p {pValue(currentTrend?.mann_kendall_p_value)}</span>
              </div>
              <p className="micro-disclaimer">Temporal association; not causal attribution. Autocorrelation may affect the p-value.</p>
            </article>

            <article className="panel station-relations">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">SHARED PATTERNS</div>
                  <h2>Related stations</h2>
                  <p className="panel-description">Correlation in coincident months</p>
                </div>
                <span className="panel-icon green"><Activity size={17} /></span>
              </div>
              <div className="relation-list">
                {relationships.slice(0, 4).map((relation) => {
                  const other = relation.station_a_id === selectedStation ? relation.station_b : relation.station_a
                  return (
                    <div className="relation-row" key={`${relation.station_a_id}-${relation.station_b_id}`}>
                      <span className="relation-name">{other}</span>
                      <span className="relation-bar"><span style={{ width: `${Math.min(Math.abs(relation.pearson_correlation) * 100, 100)}%` }} /></span>
                      <strong>{number(relation.pearson_correlation, 2)}</strong>
                    </div>
                  )
                })}
                {!relationships.length && <div className="empty-inline">No pairs have enough coincident months.</div>}
              </div>
              <p className="micro-disclaimer">Correlation does not imply causation or geographic proximity.</p>
            </article>
          </section>
          </>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
