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

from cacao_ia.analyse import analyser
from cacao_ia.images import ecrire, lire
from cacao_ia.modele import Classifieur
from cacao_ia.plateforme import Plateforme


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
    res = analyser([lire(p) for p in photos], modele, a.station, a.etrangeres, [Path(p).name for p in photos])
    donnees, annotees = res.totaux, res.annotees
    if not donnees["n_feves"]:
        raise SystemExit("Aucune fève détectée : vérifier le fond (uni, contrasté) et l'éclairage.")
    if donnees["n_feves"] < 300:
        print(f"Attention : {donnees['n_feves']} fèves analysées, l'échantillon prévu est d'au moins 300.")
    dossier = a.sortie / (a.lot or "essai")
    for p, vue in zip(photos, annotees):
        ecrire(dossier / f"{Path(p).stem}_annotee.jpg", vue)
    for f, v in zip(res.feves, res.vignettes):
        if f["a_verifier"]:
            ecrire(dossier / "a_verifier" / f"{f['id']}_{f['classe']}_{f['confiance']:.2f}.png", v)
    (dossier / "resultat.json").write_text(json.dumps(res.en_json(modele), ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print(json.dumps(donnees, indent=2))
    print("Fichiers :", dossier)
    if a.envoyer:
        cle = os.environ.get("STATION_API_KEY")
        if not cle:
            raise SystemExit("Définir la variable d'environnement STATION_API_KEY.")
        pf = Plateforme(os.environ.get("PLATEFORME_URL", "http://localhost:8000"), cle)
        rep = pf.envoyer(a.lot, donnees, empiler(annotees), modele.demo)
        print(f"Envoyé : analyse #{rep['id']} — {rep['grade_propose']} ({rep['statut']})")


if __name__ == "__main__":
    main()
