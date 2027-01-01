import { useEffect, useState } from 'react'
import { MapContainer, Polygon, Popup, TileLayer, useMap } from 'react-leaflet'
import municipalityBoundariesUrl from './data/asturias_station_municipalities.geojson?url'
import { formatMonth } from './format'
import { stationLocations } from './stationLocations'
import { createStationRegions } from './stationRegions'
import type { MunicipalityCollection, StationRegion } from './stationRegions'
import type { HistoryRecord, Station } from './dashboardTypes'

type Props = {
  stations: Station[]
  selectedStation: string
  periodPm10: Record<string, number | null>
  periodLabel: string
  latestPm10: Record<string, (HistoryRecord & { pm10: number }) | null>
  onSelectStation: (stationId: string) => void
}

const pm10Color = (value: number | null) => {
  if (value == null) return '#94a3b8'
  if (value <= 20) return '#34d399'
  if (value <= 35) return '#fbbf24'
  return '#fb7185'
}

function FitStationBounds({ regions }: { regions: StationRegion[] }) {
  const map = useMap()

  useEffect(() => {
    if (!regions.length) return
    const coordinates = regions.flatMap(({ positions }) => positions.flat(2))
    const bounds = coordinates.reduce(
      (current, [latitude, longitude]) => ({
        south: Math.min(current.south, latitude),
        west: Math.min(current.west, longitude),
        north: Math.max(current.north, latitude),
        east: Math.max(current.east, longitude),
      }),
      {
        south: Number.POSITIVE_INFINITY,
        west: Number.POSITIVE_INFINITY,
        north: Number.NEGATIVE_INFINITY,
        east: Number.NEGATIVE_INFINITY,
      },
    )
    map.fitBounds(
      [[bounds.south, bounds.west], [bounds.north, bounds.east]],
      { paddingTopLeft: [48, 48], paddingBottomRight: [300, 48] },
    )
  }, [map, regions])

  return null
}

function StationMap({
  stations,
  selectedStation,
  periodPm10,
  periodLabel,
  latestPm10,
  onSelectStation,
}: Props) {
  const [regions, setRegions] = useState<StationRegion[]>([])
  const [regionsLoading, setRegionsLoading] = useState(true)
  const [regionsError, setRegionsError] = useState('')

  useEffect(() => {
    let active = true
    const loadRegions = async () => {
      try {
        const response = await fetch(municipalityBoundariesUrl)
        if (!response.ok) {
          throw new Error(`Concejo boundaries could not be loaded (HTTP ${response.status}).`)
        }
        const municipalities = await response.json() as MunicipalityCollection
        const stationRegions = createStationRegions(stationLocations, municipalities)
        if (active) setRegions(stationRegions)
      } catch (error) {
        if (active) {
          setRegionsError(
            error instanceof Error ? error.message : 'The geographic data could not be processed.',
          )
        }
      } finally {
        if (active) setRegionsLoading(false)
      }
    }

    void loadRegions()
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="station-map-frame">
      <MapContainer scrollWheelZoom={false} className="station-map">
        <FitStationBounds regions={regions} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · Boundaries: <a href="https://sig.asturias.es/servicios/rest/services/Visor/CartografiaBase/MapServer/17">Asturias GIS / IGN</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {regions.map(({ station: location, positions }) => {
          const station = stations.find((item) => item.station_id === location.station_id)
          if (!station) return null
          const selected = location.station_id === selectedStation
          const value = periodPm10[location.station_id] ?? null
          const latest = latestPm10[location.station_id]

          return (
            <Polygon
              key={location.station_id}
              positions={positions}
              pathOptions={{
                color: selected ? '#ffffff' : '#dbeafe',
                fillColor: pm10Color(value),
                fillOpacity: value == null ? 0.32 : 0.62,
                opacity: selected ? 1 : 0.76,
                weight: selected ? 2.5 : 1,
              }}
            >
              <Popup>
                <div className="map-popup">
                  <strong>{location.label}</strong>
                  <span>{location.municipality} · {station.station} · {station.measurement_count} measurements</span>
                  <small>{periodLabel}: {value == null ? 'No measurement' : `${value.toFixed(1)} µg/m³`}</small>
                  <small>
                    Latest recorded: {latest ? `${latest.pm10.toFixed(1)} µg/m³ · ${formatMonth(latest.date)}` : '—'}
                  </small>
                  <small>Approximate coordinates: {location.latitude.toFixed(4)}, {location.longitude.toFixed(4)}</small>
                  <button type="button" onClick={() => onSelectStation(location.station_id)}>
                    View station details
                  </button>
                </div>
              </Popup>
            </Polygon>
          )
        })}
      </MapContainer>
      {(regionsLoading || regionsError) && (
        <div
          className={`map-region-status ${regionsError ? 'error' : ''}`}
          role={regionsError ? 'alert' : 'status'}
        >
          {regionsError || 'Loading official concejo boundaries…'}
        </div>
      )}
    </div>
  )
}

export default StationMap
