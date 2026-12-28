export type StationLocation = {
  station_id: string
  label: string
  latitude: number
  longitude: number
}

export const stationLocations: StationLocation[] = [
  { station_id: 'aviles_llano', label: 'Avilés · Llano Ponte', latitude: 43.5542, longitude: -5.9181 },
  { station_id: 'aviles_llaranes', label: 'Avilés · Llaranes', latitude: 43.561, longitude: -5.889 },
  { station_id: 'aviles_guitarra', label: 'Avilés · Plaza de la Guitarra', latitude: 43.5587, longitude: -5.9279 },
  { station_id: 'cangas', label: 'Cangas del Narcea', latitude: 43.176, longitude: -6.55 },
  { station_id: 'castrillon', label: 'Castrillón · Salinas', latitude: 43.5704, longitude: -5.9566 },
  { station_id: 'gijon_argentina', label: 'Gijón · Avenida de Argentina', latitude: 43.5386, longitude: -5.7017 },
  { station_id: 'gijon_castilla', label: 'Gijón · Avenida de Castilla', latitude: 43.538, longitude: -5.652 },
  { station_id: 'gijon_constitucion', label: 'Gijón · Avenida de la Constitución', latitude: 43.5342, longitude: -5.669 },
  { station_id: 'gijon_lauredal', label: 'Gijón · El Lauredal', latitude: 43.5438, longitude: -5.7029 },
  { station_id: 'gijon_montevil', label: 'Gijón · Montevil', latitude: 43.5214, longitude: -5.6762 },
  { station_id: 'gijon_barbara', label: 'Gijón · Santa Bárbara', latitude: 43.5228, longitude: -5.6879 },
  { station_id: 'langreo_merian', label: 'Langreo · Meriñán', latitude: 43.3094, longitude: -5.7059 },
  { station_id: 'langreo_sama', label: 'Langreo · Sama', latitude: 43.2918, longitude: -5.6795 },
  { station_id: 'mieres', label: 'Mieres · Jardines Juan XXIII', latitude: 43.2557, longitude: -5.7759 },
  { station_id: 'oviedo_deportes', label: 'Oviedo · Palacio de los Deportes', latitude: 43.3676, longitude: -5.8314 },
  { station_id: 'oviedo_toros', label: 'Oviedo · Plaza de Toros', latitude: 43.365, longitude: -5.864 },
  { station_id: 'oviedo_purificacion', label: 'Oviedo · Purificación Tomás', latitude: 43.3726, longitude: -5.873 },
  { station_id: 'oviedo_trubia', label: 'Oviedo · Trubia', latitude: 43.315, longitude: -5.973 },
  { station_id: 'san_martin', label: 'San Martín del Rey Aurelio · Blimea', latitude: 43.282, longitude: -5.606 },
  { station_id: 'siero', label: 'Siero · Lugones Instituto', latitude: 43.4014, longitude: -5.8039 },
]
