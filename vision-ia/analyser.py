"""Analyse les photos du plateau d'un lot : compte les fèves par classe et envoie le résultat.

    python analyser.py photo1.jpg photo2.jpg                          # analyse seule
    python analyser.py photo*.jpg --lot LOT-20270210-001 --envoyer    # + envoi à la plateforme

Clé et adresse : variables d'environnement STATION_API_KEY et PLATEFORME_URL."""
import argparse
import glob
import json
import os
from pathlib import Path

import cv2
import numpy as np

from cacao_ia.config import CHAMPS_API, INCERTAINE
from cacao_ia.images import detecter, ecrire, lire
from cacao_ia.modele import Classifieur
from cacao_ia.plateforme import Plateforme

COULEURS = {"normale": (80, 175, 76), "moisie": (40, 40, 220), "ardoisee": (200, 120, 40),
            "cassee": (0, 140, 255), INCERTAINE: (0, 220, 255)}  # BGR


def analyser(images, modele, station="station-1", etrangeres=0):
    """Renvoie (données pour l'API, images annotées, fèves incertaines)."""
    compte = dict.fromkeys(CHAMPS_API, 0)
    annotees, incertaines = [], []
    for img in images:
        feves, vue = detecter(img), img.copy()
        ep = max(2, max(img.shape[:2]) // 500)
        for f, (decision, classe, conf) in zip(feves, modele.predire([f.vignette for f in feves])):
            compte[decision] += 1
            cv2.rectangle(vue, (f.x, f.y), (f.x + f.l, f.y + f.h), COULEURS[decision], ep)
            texte = f"{classe[:3]}{'?' if decision == INCERTAINE else ''} {conf:.0%}"
            cv2.putText(vue, texte, (f.x, max(12, f.y - 4)), cv2.FONT_HERSHEY_SIMPLEX, ep * 0.22,
                        COULEURS[decision], max(1, ep // 2), cv2.LINE_AA)
            if decision == INCERTAINE:
                incertaines.append((classe, conf, f.vignette))
        annotees.append(vue)
    donnees = {"station_id": station, "n_feves": sum(compte.values()),
               **{CHAMPS_API[c]: n for c, n in compte.items()},
               "n_etrangeres": etrangeres, "modele_version": modele.version}
    return donnees, annotees, incertaines


def empiler(images):
    larg = max(i.shape[1] for i in images)
    return np.vstack([cv2.copyMakeBorder(i, 0, 0, 0, larg - i.shape[1], cv2.BORDER_CONSTANT) for i in images])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--modele", default="modeles/courant")
    ap.add_argument("--sortie", type=Path, default=Path("sorties"))
    ap.add_argument("--lot")
    ap.add_argument("--envoyer", action="store_true")
    ap.add_argument("--station", default="station-1")
    ap.add_argument("--etrangeres", type=int, default=0,
                    help="matières étrangères comptées à la main (le modèle ne les reconnaît pas)")
    a = ap.parse_args()
    if a.envoyer and not a.lot:
        ap.error("--envoyer demande --lot")
    # PowerShell ne développe pas les « * »
    photos = [p for motif in a.photos for p in (sorted(glob.glob(motif)) or [motif])]
    modele = Classifieur(a.modele)
    donnees, annotees, incertaines = analyser([lire(p) for p in photos], modele, a.station, a.etrangeres)
    if not donnees["n_feves"]:
        raise SystemExit("Aucune fève détectée : vérifier le fond (uni, contrasté) et l'éclairage.")
    if donnees["n_feves"] < 300:
        print(f"Attention : {donnees['n_feves']} fèves analysées, l'échantillon prévu est d'au moins 300.")
    dossier = a.sortie / (a.lot or "essai")
    for p, vue in zip(photos, annotees):
        ecrire(dossier / f"{Path(p).stem}_annotee.jpg", vue)
    for i, (classe, conf, v) in enumerate(incertaines):
        ecrire(dossier / "a_verifier" / f"{i:03d}_{classe}_{conf:.2f}.png", v)
    (dossier / "resultat.json").write_text(json.dumps(donnees, indent=2), encoding="utf-8")
    print(json.dumps(donnees, indent=2))
    print("Fichiers :", dossier)
    if a.envoyer:
        cle = os.environ.get("STATION_API_KEY")
        if not cle:
            raise SystemExit("Définir la variable d'environnement STATION_API_KEY.")
        pf = Plateforme(os.environ.get("PLATEFORME_URL", "http://localhost:8000"), cle)
        res = pf.envoyer(a.lot, donnees, empiler(annotees), modele.demo)
        print(f"Envoyé : analyse #{res['id']} — {res['grade_propose']} ({res['statut']})")


if __name__ == "__main__":
    main()
