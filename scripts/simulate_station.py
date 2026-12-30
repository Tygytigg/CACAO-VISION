"""Simule la station (M3) + le module IA (M2) : cree un lot, envoie une analyse puis une image.
Sert d'EXEMPLE de contrat d'API pour M2/M3.  Usage :
    python scripts/simulate_station.py [--url http://localhost:8000] [--key dev-station-key]
Les chiffres envoyes sont ALEATOIRES (simulation) et le lot est marque 'demo'."""
import argparse
import io
import random

import requests
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--key", default="dev-station-key")
    a = ap.parse_args()
    H = {"X-API-Key": a.key}

    lot = requests.post(f"{a.url}/api/lots", json={"origine": "Gagnoa", "cooperative": "COOP-SIM",
                        "humidite_pct": 7.2, "poids_kg": 800, "source": "demo", "notes": "simulation station"}).json()
    print("lot :", lot["code"])

    n = 300
    moi, ard, cas, inc = random.randint(2, 15), random.randint(0, 10), random.randint(5, 15), random.randint(0, 20)
    payload = dict(station_id="station-sim", n_feves=n, n_normales=n - moi - ard - cas - inc, n_moisies=moi,
                   n_ardoisees=ard, n_cassees=cas, n_incertaines=inc, modele_version="sim-0.0")
    r = requests.post(f"{a.url}/api/lots/{lot['code']}/analyses", json=payload, headers=H)
    r.raise_for_status()
    an = r.json()
    print("analyse :", an["id"], an["grade_propose"], an["statut"])

    img = Image.new("RGB", (640, 360), (60, 40, 30))
    d = ImageDraw.Draw(img)
    for i in range(30):
        x, y = 30 + (i % 10) * 60, 40 + (i // 10) * 100
        d.ellipse([x, y, x + 40, y + 70], fill=(110 + i % 5 * 10, 70, 45))
    buf = io.BytesIO(); img.save(buf, "JPEG")
    r = requests.post(f"{a.url}/api/analyses/{an['id']}/image", headers=H,
                      files={"fichier": ("echantillon.jpg", buf.getvalue(), "image/jpeg")})
    r.raise_for_status()
    print("image :", r.json())
    print("voir :", f"{a.url}/#/lot/{lot['code']}")


if __name__ == "__main__":
    main()
