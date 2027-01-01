export type StationLocation = {
  station_id: string
  label: string
  municipality_code: number
  municipality: string
  latitude: number
  longitude: number
}

export const stationLocations: StationLocation[] = [
  { station_id: 'aviles_llano', label: 'Avilés · Llano Ponte', municipality_code: 33004, municipality: 'Avilés', latitude: 43.5542, longitude: -5.9181 },
  { station_id: 'aviles_llaranes', label: 'Avilés · Llaranes', municipality_code: 33004, municipality: 'Avilés', latitude: 43.561, longitude: -5.889 },
  { station_id: 'aviles_guitarra', label: 'Avilés · Plaza de la Guitarra', municipality_code: 33004, municipality: 'Avilés', latitude: 43.5587, longitude: -5.9279 },
  { station_id: 'cangas', label: 'Cangas del Narcea', municipality_code: 33011, municipality: 'Cangas del Narcea', latitude: 43.176, longitude: -6.55 },
  { station_id: 'castrillon', label: 'Castrillón · Salinas', municipality_code: 33016, municipality: 'Castrillón', latitude: 43.5704, longitude: -5.9566 },
  { station_id: 'gijon_argentina', label: 'Gijón · Avenida de Argentina', municipality_code: 33024, municipality: 'Gijón', latitude: 43.5386, longitude: -5.7017 },
  { station_id: 'gijon_castilla', label: 'Gijón · Avenida de Castilla', municipality_code: 33024, municipality: 'Gijón', latitude: 43.538, longitude: -5.652 },
  { station_id: 'gijon_constitucion', label: 'Gijón · Avenida de la Constitución', municipality_code: 33024, municipality: 'Gijón', latitude: 43.5342, longitude: -5.669 },
  { station_id: 'gijon_lauredal', label: 'Gijón · El Lauredal', municipality_code: 33024, municipality: 'Gijón', latitude: 43.5438, longitude: -5.7029 },
  { station_id: 'gijon_montevil', label: 'Gijón · Montevil', municipality_code: 33024, municipality: 'Gijón', latitude: 43.5214, longitude: -5.6762 },
  { station_id: 'gijon_barbara', label: 'Gijón · Santa Bárbara', municipality_code: 33024, municipality: 'Gijón', latitude: 43.5228, longitude: -5.6879 },
  { station_id: 'langreo_merian', label: 'Langreo · Meriñán', municipality_code: 33031, municipality: 'Langreo', latitude: 43.3094, longitude: -5.7059 },
  { station_id: 'langreo_sama', label: 'Langreo · Sama', municipality_code: 33031, municipality: 'Langreo', latitude: 43.2918, longitude: -5.6795 },
  { station_id: 'mieres', label: 'Mieres · Jardines Juan XXIII', municipality_code: 33037, municipality: 'Mieres', latitude: 43.2557, longitude: -5.7759 },
  { station_id: 'oviedo_deportes', label: 'Oviedo · Palacio de los Deportes', municipality_code: 33044, municipality: 'Oviedo', latitude: 43.3676, longitude: -5.8314 },
  { station_id: 'oviedo_toros', label: 'Oviedo · Plaza de Toros', municipality_code: 33044, municipality: 'Oviedo', latitude: 43.365, longitude: -5.864 },
  { station_id: 'oviedo_purificacion', label: 'Oviedo · Purificación Tomás', municipality_code: 33044, municipality: 'Oviedo', latitude: 43.3726, longitude: -5.873 },
  { station_id: 'oviedo_trubia', label: 'Oviedo · Trubia', municipality_code: 33044, municipality: 'Oviedo', latitude: 43.315, longitude: -5.973 },
  { station_id: 'san_martin', label: 'San Martín del Rey Aurelio · Blimea', municipality_code: 33060, municipality: 'San Martín del Rey Aurelio', latitude: 43.282, longitude: -5.606 },
  { station_id: 'siero', label: 'Siero · Lugones Instituto', municipality_code: 33066, municipality: 'Siero', latitude: 43.4014, longitude: -5.8039 },
]
