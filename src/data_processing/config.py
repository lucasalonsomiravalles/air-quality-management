from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = ROOT / "data" / "raw" / "pm10_asturias.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
PREDICTIONS_DIR = ROOT / "data" / "predictions"

MODEL_VERSION = "astur-air-1.0.0"
HORIZONS = (3, 6, 12)
MODEL_NAMES = ("random_forest", "hist_gradient_boosting")
MIN_FORECAST_COMPLETE_ROWS = 60
VALIDATION_ORIGINS = 12

DISPLAY_NAMES = {
    "aviles_llano": "Avilés-Llano Ponte",
    "aviles_llaranes": "Avilés-Llaranes",
    "aviles_guitarra": "Avilés-Plaza de la Guitarra",
    "cangas": "Cangas del Narcea",
    "castrillon": "Castrillón-Salinas",
    "gijon_argentina": "Gijón-Avenida de Argentina",
    "gijon_castilla": "Gijón-Avenida de Castilla",
    "gijon_constitucion": "Gijón-Avenida de la Constitución",
    "gijon_lauredal": "Gijón-El Lauredal",
    "gijon_montevil": "Gijón-Montevil",
    "gijon_barbara": "Gijón-Santa Bárbara",
    "langreo_merian": "Langreo-Meriñán",
    "langreo_sama": "Langreo-Sama",
    "mieres": "Mieres-Jardines Juan XXIII",
    "oviedo_deportes": "Oviedo-Palacio de los Deportes",
    "oviedo_toros": "Oviedo-Plaza de Toros",
    "oviedo_purificacion": "Oviedo-Purificación Tomás",
    "oviedo_trubia": "Oviedo-Trubia",
    "san_martin": "San Martín del Rey Aurelio-Blimea",
    "siero": "Siero-Lugones Instituto",
}
