import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_DIR = os.path.join(BASE_DIR, "dataset")
ENCODINGS_DIR = os.path.join(BASE_DIR, "encodings")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
DATA_DIR = os.path.join(BASE_DIR, "data")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

STUDENTS_JSON = os.path.join(DATA_DIR, "students.json")
ENCODINGS_FILE = os.path.join(ENCODINGS_DIR, "encodings.pkl")

IMAGES_PER_STUDENT = 80
VERIFICATION_DURATION = 10
FACE_TOLERANCE = 0.5
MIN_CONFIRMATIONS = 3

COLORS = {
    "bg_main": "#F5F7FA",
    "sidebar": "#2C3E50",
    "button": "#3498DB",
    "button_hover": "#2980B9",
    "text_main": "#2D3436",
    "text_secondary": "#636E72",
    "present": "#27AE60",
    "absent": "#E74C3C",
    "white": "#FFFFFF",
    "card_bg": "#FFFFFF",
    "border": "#DFE6E9",
    "sidebar_hover": "#34495E",
    "sidebar_active": "#3498DB",
}

ANGLES = [
    ("Regardez droit devant", 20),
    ("Tournez légèrement à gauche", 15),
    ("Tournez légèrement à droite", 15),
    ("Levez légèrement la tête", 15),
    ("Baissez légèrement la tête", 15),
]

for d in [DATASET_DIR, ENCODINGS_DIR, REPORTS_DIR, DATA_DIR, ASSETS_DIR]:
    os.makedirs(d, exist_ok=True)
