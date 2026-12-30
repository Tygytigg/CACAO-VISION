"""Envoi des résultats à la plateforme de supervision (M4)."""
import cv2
import requests


class Plateforme:
    def __init__(self, url, cle):
        self.url, self.entetes = url.rstrip("/"), {"X-API-Key": cle}

    def envoyer(self, code_lot, analyse: dict, image, demo: bool) -> dict:
        r = requests.get(f"{self.url}/api/lots/{code_lot}", timeout=10)
        r.raise_for_status()
        if demo and r.json()["source"] != "demo":
            raise ValueError("Modèle de démonstration : envoi refusé vers un lot réel (art. 9.4).")
        r = requests.post(f"{self.url}/api/lots/{code_lot}/analyses", json=analyse,
                          headers=self.entetes, timeout=10)
        r.raise_for_status()
        res = r.json()
        ech = min(1.0, 2000 / max(image.shape[:2]))  # la plateforme refuse les images > 8 Mo
        petite = cv2.resize(image, None, fx=ech, fy=ech, interpolation=cv2.INTER_AREA)
        jpg = cv2.imencode(".jpg", petite, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()
        requests.post(f"{self.url}/api/analyses/{res['id']}/image", headers=self.entetes, timeout=30,
                      files={"fichier": ("analyse.jpg", jpg, "image/jpeg")}).raise_for_status()
        return res
