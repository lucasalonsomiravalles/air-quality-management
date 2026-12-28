import { CircleMarker, MapContainer, Popup, TileLayer } from 'react-leaflet'
import { stationLocations } from './stationLocations'
import type { Station } from './dashboardTypes'

type Props = {
  stations: Station[]
  selectedStation: string
  latestPm10: Record<string, number | null>
  onSelectStation: (stationId: string) => void
}

const pm10Color = (value: number | null) => {
  if (value == null) return '#94a3b8'
  if (value <= 20) return '#dbeafe'
  if (value <= 35) return '#60a5fa'
  return '#1d4ed8'
}

const displayCenter = (
  location: (typeof stationLocations)[number],
  locations: typeof stationLocations,
) => {
  const nearby = locations.filter(
    (item) =>
      Math.hypot(item.latitude - location.latitude, item.longitude - location.longitude) < 0.018,
  )
  if (nearby.length === 1) return [location.latitude, location.longitude] as [number, number]

  const index = nearby.findIndex((item) => item.station_id === location.station_id)
  const angle = (index / nearby.length) * Math.PI * 2 - Math.PI / 2
  const radius = nearby.length > 4 ? 0.009 : 0.007
  return [
    location.latitude + Math.cos(angle) * radius,
    location.longitude + Math.sin(angle) * radius,
  ] as [number, number]
}

function StationMap({ stations, selectedStation, latestPm10, onSelectStation }: Props) {
  const bounds = stationLocations.map(
    ({ latitude, longitude }) => [latitude, longitude] as [number, number],
  )

  return (
    <MapContainer
      bounds={bounds}
      boundsOptions={{ padding: [28, 28] }}
      scrollWheelZoom={false}
      className="station-map"
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {stationLocations.map((location) => {
        const station = stations.find((item) => item.station_id === location.station_id)
        if (!station) return null
        const selected = location.station_id === selectedStation
        const latest = latestPm10[location.station_id] ?? null
        const center = displayCenter(location, stationLocations)

        return (
          <CircleMarker
            key={location.station_id}
            center={center}
            radius={selected ? 11 : 8}
            pathOptions={{
              color: '#ffffff',
              fillColor: pm10Color(latest),
              fillOpacity: 0.88,
              weight: selected ? 3 : 2,
            }}
            eventHandlers={{ click: () => onSelectStation(location.station_id) }}
          >
            <Popup>
              <div className="map-popup">
                <strong>{location.label}</strong>
                <span>{station.station} · {station.measurement_count} measurements</span>
                <small>Latest PM10: {latest == null ? '—' : latest.toFixed(1)} µg/m³</small>
                <small>Approximate coordinates: {location.latitude.toFixed(4)}, {location.longitude.toFixed(4)}</small>
                <button type="button" onClick={() => onSelectStation(location.station_id)}>
                  View station details
                </button>
              </div>
            </Popup>
          </CircleMarker>
        )
      })}
    </MapContainer>
  )
}

export default StationMap
