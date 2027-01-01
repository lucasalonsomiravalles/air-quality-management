import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  ChevronDown,
  CircleHelp,
  LoaderCircle,
  Map,
  MapPin,
  Pause,
  Play,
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

const modelLabel = (model: string) => {
  if (model === 'naive_estacional') return 'Seasonal baseline'
  if (model === 'random_forest') return 'Random Forest'
  if (model === 'hist_gradient_boosting') return 'HistGradientBoosting'
  return model
}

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
  const [selectedMapYear, setSelectedMapYear] = useState('')
  const [mapPlaying, setMapPlaying] = useState(false)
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
          [...stationData.history].reverse().find(
            (record): record is HistoryRecord & { pm10: number } => record.pm10 != null,
          ) ?? null,
        ]),
      ),
    [dashboardData],
  )
  const mapYears = useMemo(
    () =>
      [...new Set(
        Object.values(dashboardData?.station_data ?? {}).flatMap(({ history: records }) =>
          records
            .filter((record) => record.pm10 != null)
            .map((record) => record.date.slice(0, 4)),
        ),
      )].sort(),
    [dashboardData],
  )
  const latestMapYear = mapYears.at(-1) ?? ''
  const mapYear = selectedMapYear || latestMapYear
  const mapYearIndex = Math.max(0, mapYears.indexOf(mapYear))
  const mapPeriodLabel = `${mapYear} annual mean`
  const periodPm10 = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(dashboardData?.station_data ?? {}).map(([stationId, stationData]) => {
          const values = stationData.history
            .filter((record) =>
              record.pm10 != null
              && record.date.slice(0, 4) === mapYear,
            )
            .map((record) => record.pm10)
            .filter((value): value is number => value != null)
          return [
            stationId,
            values.length ? values.reduce((total, value) => total + value, 0) / values.length : null,
          ]
        }),
      ),
    [dashboardData, mapYear],
  )
  const reportingStations = Object.values(periodPm10).filter((value) => value != null).length

  useEffect(() => {
    if (!mapPlaying || !mapYears.length) return
    const timer = window.setInterval(() => {
      const currentIndex = mapYears.indexOf(mapYear)
      if (currentIndex >= mapYears.length - 1) {
        setMapPlaying(false)
        return
      }
      setSelectedMapYear(mapYears[currentIndex + 1])
    }, 300)
    return () => window.clearInterval(timer)
  }, [mapPlaying, mapYear, mapYears])

  const openStation = useCallback((stationId: string) => {
    setMapPlaying(false)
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

        {activePage === 'map' && (
          <section className="sidebar-map-intro" aria-label="Map overview">
            <h1>Explore the <span>PM10 monitoring stations in Asturias.</span></h1>
            <p>Discover how 20 active stations track data across the region through the last decades.</p>
          </section>
        )}

        <div className="nav-caption">PAGES</div>
        <nav className="main-nav" aria-label="Primary navigation">
          <button className={`nav-item ${activePage === 'map' ? 'active' : ''}`} type="button" onClick={() => setActivePage('map')}>
            <Map size={17} /> Map
          </button>
          <button className={`nav-item ${activePage === 'station' ? 'active' : ''}`} type="button" onClick={() => {
            setMapPlaying(false)
            setActivePage('station')
          }}>
            <Activity size={17} /> Details
          </button>
        </nav>
      </aside>

      <main className="main-content">

        <div className={`page-content ${activePage === 'map' ? 'map-page-content' : ''}`}>
          {activePage === 'map' ? (
            <>
              <div className="map-viewport">
                <Suspense fallback={<div className="chart-empty"><LoaderCircle className="spin" /></div>}>
                  <StationMap
                    stations={stations}
                    selectedStation={selectedStation}
                    periodPm10={periodPm10}
                    periodLabel={mapPeriodLabel}
                    latestPm10={latestPm10}
                    onSelectStation={openStation}
                  />
                </Suspense>
                <div className="map-timeline" role="group" aria-label="Annual map timeline">
                  <button
                    className="map-play-button"
                    type="button"
                    disabled={!mapYears.length}
                    onClick={() => {
                      if (mapPlaying) {
                        setMapPlaying(false)
                      } else if (mapYears.length) {
                        setSelectedMapYear(mapYears[0])
                        setMapPlaying(true)
                      }
                    }}
                    aria-label={mapPlaying ? 'Pause map timeline' : 'Play map timeline from the first year'}
                    title={mapPlaying ? 'Pause timeline' : 'Play from first year'}
                  >
                    {mapPlaying ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
                  </button>
                  <div className="map-timeline-content">
                    <div className="map-timeline-heading">
                      <strong>{mapYear}</strong>
                      <span>{reportingStations} of {stations.length} stations reporting</span>
                    </div>
                    <input
                      className="map-timeline-slider"
                      type="range"
                      min={0}
                      max={Math.max(0, mapYears.length - 1)}
                      step={1}
                      value={mapYearIndex}
                      disabled={!mapYears.length}
                      aria-label="Select map year"
                      aria-valuetext={mapYear}
                      onChange={(event) => {
                        setMapPlaying(false)
                        setSelectedMapYear(mapYears[Number(event.target.value)] ?? latestMapYear)
                      }}
                    />
                    <div className="map-timeline-years" aria-hidden="true">
                      <span>{mapYears[0] ?? '—'}</span>
                      <span>{latestMapYear || '—'}</span>
                    </div>
                  </div>
                </div>
                <div className="map-legend" role="note" aria-label="PM10 concentration in micrograms per cubic meter">
                  <div className="map-legend-heading">
                    <strong>PM10 concentration</strong>
                    <span>µg/m³</span>
                  </div>
                  <div className="map-legend-range">
                    <i className="legend-low" /><span>Low</span><strong>≤ 20</strong>
                  </div>
                  <div className="map-legend-range">
                    <i className="legend-moderate" /><span>Moderate</span><strong>21–35</strong>
                  </div>
                  <div className="map-legend-range">
                    <i className="legend-high" /><span>High</span><strong>&gt; 35</strong>
                  </div>
                  <div className="map-legend-range">
                    <i className="legend-missing" /><span>No measurement</span><strong>—</strong>
                  </div>
                </div>
              </div>
            </>
          ) : (
          <>
          <section className="page-heading" id="overview">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> AIR QUALITY STATION'S DETAILS</div>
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
              <div className="kpi-top"><span>COVERAGE · {selectedName.toUpperCase()}</span></div>
              <div className="kpi-value">{percent(stations.find((station) => station.station_id === selectedStation)?.coverage_observed_pct)}</div>
              <div className="kpi-foot">Percentage of valid values within the station's observed period</div>
            </article>
          </section>

          <section className="content-grid" id="stations">
            <article className="panel history-panel">
              <div className="panel-heading">
                <div>
                  <div className="panel-kicker">HISTORICAL SERIES</div>
                </div>
              </div>
              <div className="history-summary">
                <span className="history-current">{number(observedHistory.at(-1)?.pm10)} <small>µg/m³</small></span>
                <span className="history-latest">Latest recorded value · {observedHistory.at(-1)?.date ? month(observedHistory.at(-1)!.date) : '—'}</span>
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
              <div className="chart-legend"><span className="legend-line" /> Observed PM10 <span className="legend-note">Missing periods are caused by no operating months, and are not interpolated</span></div>
            </article>

            <article className="panel station-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">STATION SUMMARY</div>
                </div>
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
                <div className="panel-kicker">FORECASTS</div>
                <p className="panel-description">Station-specific model · Walk-forward temporal validation</p>
              </div>
            </div>
            <div className="forecast-grid">
              {[3, 6, 12].map((horizon) => {
                const forecast = forecasts.find((item) => item.horizon_months === horizon)
                const metric = metrics.find(
                  (item) => item.model === forecast?.selected_model && item.horizon_months === horizon,
                )
                return (
                  <article className="forecast-card" key={horizon}>
                    <div className="forecast-card-head">
                      <span className="forecast-horizon">+{horizon} <small>MONTHS</small></span>
                      {forecast && <span className="model-tag">{modelLabel(forecast.selected_model)}</span>}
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
          </section>
          )}

          <section className="analytics-grid" id="analytics">
            <article className="panel anomalies-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">DETECTED ANOMALIES</div>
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
            </article>

            <article className="panel trend-panel">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">LONG-TERM TREND · {currentTrend ? (currentTrend.theil_sen_slope_per_year < 0 ? 'DOWNWARD TREND' : 'UPWARD TREND') : 'Trend'}</div>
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
            </article>

            <article className="panel station-relations">
              <div className="panel-heading compact">
                <div>
                  <div className="panel-kicker">CORRELATIONS</div>
                  <p className="panel-description">Top most related stations</p>
                </div>
                <span className="panel-icon green"><Activity size={17} /></span>
              </div>
              <div className="relation-list">
                {relationships.slice(0, 7).map((relation) => {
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
