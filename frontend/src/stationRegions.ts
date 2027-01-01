import polygonClipping from 'polygon-clipping'
import type { MultiPolygon, Pair, Polygon } from 'polygon-clipping'
import type { StationLocation } from './stationLocations'

type Point = { x: number; y: number }
type Position = Pair
type PolygonCoordinates = Polygon
type MultiPolygonCoordinates = MultiPolygon

type MunicipalityFeature = {
  type: 'Feature'
  properties: {
    codigo_ine: number
    concejo: string
  }
  geometry:
    | { type: 'Polygon'; coordinates: PolygonCoordinates }
    | { type: 'MultiPolygon'; coordinates: MultiPolygonCoordinates }
}

export type MunicipalityCollection = {
  type: 'FeatureCollection'
  features: MunicipalityFeature[]
}

export type StationRegion = {
  station: StationLocation
  positions: [number, number][][][]
}

const clipToHalfPlane = (polygon: Point[], a: number, b: number, c: number) => {
  if (!polygon.length) return polygon
  const result: Point[] = []
  let previous = polygon.at(-1)!
  let previousDistance = a * previous.x + b * previous.y - c

  for (const current of polygon) {
    const currentDistance = a * current.x + b * current.y - c
    const previousInside = previousDistance <= 1e-10
    const currentInside = currentDistance <= 1e-10

    if (previousInside !== currentInside) {
      const fraction = previousDistance / (previousDistance - currentDistance)
      result.push({
        x: previous.x + fraction * (current.x - previous.x),
        y: previous.y + fraction * (current.y - previous.y),
      })
    }
    if (currentInside) result.push(current)

    previous = current
    previousDistance = currentDistance
  }

  return result
}

const municipalityCoordinates = (feature: MunicipalityFeature): MultiPolygonCoordinates =>
  feature.geometry.type === 'Polygon'
    ? [feature.geometry.coordinates]
    : feature.geometry.coordinates

const stationCell = (
  station: StationLocation,
  nearbyStations: StationLocation[],
  municipality: MultiPolygonCoordinates,
) => {
  const coordinates = municipality.flat(2)
  const longitudeScale = Math.cos((station.latitude * Math.PI) / 180)
  const projectedCoordinates = coordinates.map(([longitude, latitude]) => ({
    x: longitude * longitudeScale,
    y: latitude,
  }))
  const minX = Math.min(...projectedCoordinates.map(({ x }) => x))
  const maxX = Math.max(...projectedCoordinates.map(({ x }) => x))
  const minY = Math.min(...projectedCoordinates.map(({ y }) => y))
  const maxY = Math.max(...projectedCoordinates.map(({ y }) => y))
  const margin = 0.001
  const bounds: Point[] = [
    { x: minX - margin, y: minY - margin },
    { x: maxX + margin, y: minY - margin },
    { x: maxX + margin, y: maxY + margin },
    { x: minX - margin, y: maxY + margin },
  ]
  const site = {
    x: station.longitude * longitudeScale,
    y: station.latitude,
  }

  const cell = nearbyStations.reduce((polygon, otherStation) => {
    if (otherStation.station_id === station.station_id) return polygon
    const other = {
      x: otherStation.longitude * longitudeScale,
      y: otherStation.latitude,
    }
    const a = 2 * (other.x - site.x)
    const b = 2 * (other.y - site.y)
    const c = other.x ** 2 + other.y ** 2 - site.x ** 2 - site.y ** 2
    return clipToHalfPlane(polygon, a, b, c)
  }, bounds)

  const ring: Position[] = cell.map(
    ({ x, y }) => [x / longitudeScale, y],
  )
  if (ring.length) ring.push(ring[0])
  return [[ring]]
}

export const createStationRegions = (
  locations: StationLocation[],
  municipalities: MunicipalityCollection,
): StationRegion[] =>
  locations.map((station) => {
    const feature = municipalities.features.find(
      ({ properties }) => properties.codigo_ine === station.municipality_code,
    )
    if (!feature) {
      throw new Error(`Missing concejo boundary for ${station.municipality}.`)
    }

    const municipality = municipalityCoordinates(feature)
    const nearbyStations = locations.filter(
      (location) => location.municipality_code === station.municipality_code,
    )
    const positions = nearbyStations.length === 1
      ? municipality
      : polygonClipping.intersection(
          municipality,
          stationCell(station, nearbyStations, municipality),
        )

    if (!positions.length) {
      throw new Error(`Could not create a map area for station ${station.station_id}.`)
    }

    return {
      station,
      positions: positions.map((polygon) =>
        polygon.map((ring) =>
          ring.map(([longitude, latitude]) => [latitude, longitude]),
        ),
      ),
    }
  })
