"""Configuration (variables d'environnement)."""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'cacao_vision.db'}")
STATION_API_KEY = os.getenv("STATION_API_KEY", "dev-station-key")
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", str(BASE_DIR / "media")))
SEUILS_PATH = Path(os.getenv("SEUILS_PATH", str(BASE_DIR / "seuils.json")))
DEFAULT_SAMPLE = 300
MEDIA_DIR.mkdir(parents=True, exist_ok=True)


def load_seuils() -> dict:
    with open(SEUILS_PATH, encoding="utf-8") as f:
        return json.load(f)
