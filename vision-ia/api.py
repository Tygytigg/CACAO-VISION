"""API de prédiction : reçoit les photos d'un échantillon, renvoie les totaux et le détail par fève.

    uvicorn api:creer_app --factory --port 8001      # documentation : http://localhost:8001/docs

Variables d'environnement : MODELE_DIR (défaut modeles/courant) et IA_API_KEY (obligatoire)."""
import os
import secrets

import cv2
import numpy as np
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile

from cacao_ia.analyse import analyser
from cacao_ia.modele import Classifieur

MAX_PHOTOS = 20
MAX_OCTETS = 20 * 1024 * 1024


def creer_app(modele=None, cle=None) -> FastAPI:
    cle = cle or os.environ.get("IA_API_KEY")
    if not cle:
        raise RuntimeError("Définir la variable d'environnement IA_API_KEY.")
    modele = modele or Classifieur(os.environ.get("MODELE_DIR", "modeles/courant"))
    app = FastAPI(title="CACAO-VISION — API de prédiction (M2)", version="0.1.0")

    def verifier_cle(x_api_key: str = Header(default="")):
        if not secrets.compare_digest(x_api_key.encode(), cle.encode()):
            raise HTTPException(401, "Clé API invalide (en-tête X-API-Key)")

    @app.get("/sante")
    def sante():
        return {"etat": "ok", "modele_version": modele.version, "modele_demo": modele.demo}

    # « def » et non « async def » : le calcul se fait hors de la boucle, /sante reste disponible
    @app.post("/predictions", dependencies=[Depends(verifier_cle)])
    def predictions(photos: list[UploadFile] = File(...), station_id: str = Form("station-1"),
                    n_etrangeres: int = Form(0, ge=0)):
        if len(photos) > MAX_PHOTOS:
            raise HTTPException(413, f"{MAX_PHOTOS} photos au maximum")
        images, noms = [], []
        for i, p in enumerate(photos, 1):
            nom = p.filename or f"photo{i}"
            brut = p.file.read(MAX_OCTETS + 1)
            if len(brut) > MAX_OCTETS:
                raise HTTPException(413, f"{nom} : photo trop volumineuse (20 Mo maximum)")
            try:
                img = cv2.imdecode(np.frombuffer(brut, np.uint8), cv2.IMREAD_COLOR)
            except cv2.error:  # fichier vide ou dimensions excessives
                img = None
            if img is None:
                raise HTTPException(422, f"{nom} : image illisible")
            images.append(img)
            noms.append(nom)
        res = analyser(images, modele, station_id, n_etrangeres, noms)
        if not res.feves:
            raise HTTPException(422, "Aucune fève détectée : vérifier le fond et l'éclairage")
        return res.en_json(modele)

    return app
