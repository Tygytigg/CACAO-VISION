"""Transforme des photos classées par dossier en vignettes prêtes pour l'entraînement.

    python preparer.py DOSSIER_SOURCE [DOSSIER_SOURCE...] --sortie donnees/vignettes

Chaque sous-dossier porte un nom de classe (normale, moisie, ardoisee, cassee) ou un nom de
correspondance.json. Une photo = une fève. Nommer vos propres photos « LOT__numero.jpg » :
les fèves d'un même lot restent alors du même côté de la séparation entraînement / test."""
import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cacao_ia.config import CLASSES
from cacao_ia.images import ecrire, lire, vignette_unique

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def nettoyer(nom):
    return " ".join(nom.lower().replace("_", " ").replace("-", " ").split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("sources", nargs="+", type=Path)
    ap.add_argument("--sortie", type=Path, default=Path("donnees/vignettes"))
    ap.add_argument("--correspondance", type=Path, default=Path(__file__).with_name("correspondance.json"))
    a = ap.parse_args()
    table = {nettoyer(k): v for k, v in json.loads(a.correspondance.read_text(encoding="utf-8")).items()}
    table.update({c: c for c in CLASSES})
    taches, inconnus = [], Counter()
    for src in a.sources:
        for f in sorted(src.rglob("*")):
            if f.suffix.lower() not in EXT:
                continue
            nom = nettoyer(f.parent.name)
            if nom not in table:
                inconnus[f.parent.name] += 1
            elif table[nom]:
                taches.append((f, table[nom]))
    if inconnus:
        print("Dossiers ignorés (absents de la correspondance) :", dict(inconnus))

    def traiter(t):
        f, classe = t
        try:
            v = vignette_unique(lire(f))
        except ValueError:
            v = None
        if v is None:
            return f"échec : {f}"
        marque = hashlib.sha1(str(f.resolve()).encode()).hexdigest()[:8]
        ecrire(a.sortie / classe / f"{f.stem}_{marque}.png", v)
        return classe

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(traiter, taches))
    for r in res:
        if r not in CLASSES:
            print(r)
    print("Vignettes :", dict(Counter(r for r in res if r in CLASSES)))


if __name__ == "__main__":
    main()
