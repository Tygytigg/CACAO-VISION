"""Chargement du modèle ONNX et décision, y compris les cas incertains."""
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .config import CLASSES, INCERTAINE
from .images import normaliser


def softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def choisir_seuil(probas: np.ndarray, verites: np.ndarray, exactitude_cible=0.95) -> float:
    """Plus petit seuil de confiance tel que les fèves acceptées atteignent la cible (validation)."""
    conf, justes = probas.max(1), probas.argmax(1) == verites
    for s in np.round(np.arange(0.40, 0.991, 0.01), 2):
        gardees = conf >= s
        if gardees.any() and justes[gardees].mean() >= exactitude_cible:
            return float(s)
    return 0.99


class Classifieur:
    def __init__(self, dossier):
        dossier = Path(dossier)
        self.infos = json.loads((dossier / "modele.json").read_text(encoding="utf-8"))
        if self.infos["classes"] != CLASSES:
            raise ValueError("Les classes du modèle ne correspondent pas à cacao_ia/config.py")
        self.seuil = self.infos["seuil_confiance"]
        self.version = self.infos["version"]
        self.demo = self.infos["demo"]
        self.session = ort.InferenceSession(str(dossier / "modele.onnx"),
                                            providers=["CPUExecutionProvider"])

    def predire(self, vignettes, lot=32) -> list[tuple[str, str, float]]:
        """Pour chaque fève : (décision, classe la plus probable, confiance)."""
        res = []
        for i in range(0, len(vignettes), lot):
            z = self.session.run(None, {"image": normaliser(vignettes[i:i + lot])})[0]
            for p in softmax(z):
                c, conf = CLASSES[int(p.argmax())], float(p.max())
                res.append((c if conf >= self.seuil else INCERTAINE, c, conf))
        return res
