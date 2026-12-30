"""Analyse complète d'un échantillon : totaux pour la plateforme et détail de chaque fève.
Partagé par la ligne de commande (analyser.py) et l'API (api.py)."""
from dataclasses import dataclass

import cv2
import numpy as np

from .config import CHAMPS_API, INCERTAINE
from .images import detecter

COULEURS = {"normale": (80, 175, 76), "moisie": (40, 40, 220), "ardoisee": (200, 120, 40),
            "cassee": (0, 140, 255), INCERTAINE: (0, 220, 255)}  # BGR


@dataclass
class Resultat:
    totaux: dict                  # corps attendu par POST /api/lots/{code}/analyses (M4)
    feves: list[dict]             # une entrée par fève
    annotees: list[np.ndarray]    # une image par photo
    vignettes: list[np.ndarray]   # même ordre que feves

    def en_json(self, modele) -> dict:
        return {"totaux": self.totaux, "seuil_confiance": modele.seuil, "modele_demo": modele.demo,
                "feves": self.feves}


def analyser(images, modele, station="station-1", etrangeres=0, noms=None) -> Resultat:
    noms = noms or [f"photo{i}" for i in range(1, len(images) + 1)]
    compte = dict.fromkeys(CHAMPS_API, 0)
    feves, annotees, vignettes = [], [], []
    for p, (img, nom) in enumerate(zip(images, noms), 1):
        trouvees, vue = detecter(img), img.copy()
        ep = max(2, max(img.shape[:2]) // 500)
        predictions = modele.predire([f.vignette for f in trouvees])
        for n, (f, (decision, classe, conf)) in enumerate(zip(trouvees, predictions), 1):
            compte[decision] += 1
            incertaine = decision == INCERTAINE
            feves.append({"id": f"P{p}-F{n:03d}", "photo": nom, "classe": classe,
                          "confiance": round(conf, 4), "a_verifier": incertaine,
                          "position": {"x": int(f.x), "y": int(f.y), "largeur": int(f.l), "hauteur": int(f.h)}})
            vignettes.append(f.vignette)
            cv2.rectangle(vue, (f.x, f.y), (f.x + f.l, f.y + f.h), COULEURS[decision], ep)
            texte = f"{n} {classe[:3]}{'?' if incertaine else ''} {conf:.0%}"
            cv2.putText(vue, texte, (f.x, max(12, f.y - 4)), cv2.FONT_HERSHEY_SIMPLEX, ep * 0.22,
                        COULEURS[decision], max(1, ep // 2), cv2.LINE_AA)
        annotees.append(vue)
    totaux = {"station_id": station, "n_feves": len(feves),
              **{CHAMPS_API[c]: n for c, n in compte.items()},
              "n_etrangeres": etrangeres, "modele_version": modele.version}
    return Resultat(totaux, feves, annotees, vignettes)
