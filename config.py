"""
Zentrale Konfiguration für FOS Graph Tool.
Alle Magic Numbers und Konstanten hier definieren.
"""
from pathlib import Path
from typing import Tuple

# === Daten-Konstanten ===
DEFAULT_SAMPLE: int = 42
MAX_GRAPH_COUNT: int = 3  # Maximal 3 Versuche gleichzeitig
CURVE_TYPES: Tuple[str, ...] = ('spec01', 'spec02', 'inn01', 'inn02', 'out01', 'out02')

# === GUI-Dimensionen ===
WINDOW_WIDTH: int = 1600
WINDOW_HEIGHT: int = 900
PLOT_WIDTH: int = 800
PLOT_HEIGHT: int = 600
BUTTON_WIDTH: int = 300
BUTTON_WIDTH_60: int = 200
INPUT_WIDTH: int = 100

# === Farben (RGBA) ===
COLOR_SUCCESS: Tuple[int, int, int, int] = (0, 255, 0, 255)
COLOR_ERROR: Tuple[int, int, int, int] = (255, 0, 0, 255)

# === Erscheinung ===
DEFAULT_LINE_WEIGHT = 2.0

# Neue Definition
COLOR_WARNING: Tuple[int, int, int, int] = (200, 200, 200, 255)  # neutrales Grau
COLOR_REF:     Tuple[int, int, int, int] = (204,  85,   0, 255)  # Orange/Rot
COLOR_INFO: Tuple[int, int, int, int] = (0, 255, 255, 255)

# === Standard-Pfade ===
DEFAULT_DATA_PATH: Path = Path(r'C:\Users\H\FOS\#out_tare')
OUTPUT_PATH: Path = Path('./graph_out')

# Stelle sicher dass Output-Ordner existiert
OUTPUT_PATH.mkdir(exist_ok=True)

# === Filter-Defaults ===
GAUSS_WINDOW_DEFAULT: int = 10
GAUSS_STD_DEFAULT: float = 0.5
SAVGOL_WINDOW_DEFAULT: int = 11
SAVGOL_POLY_DEFAULT: int = 3

# === Achsen-Presets ===
AXIS_PRESETS = {
    'PP_01_800': {'x': (0, 430), 'y': (0, 800)},
    'PP_01_1200': {'x': (0, 430), 'y': (0, 1200)},
    'PP_01_3250': {'x': (0, 430), 'y': (-1250, 3250)},
    'Default': {'x': (0, 650), 'y': (0, 800)},
    'Zoom': {'x': (0, 250), 'y': (500, 800)},
}
