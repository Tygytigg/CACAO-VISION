"""Fabrique de FAUSSES fèves dessinées, pour vérifier que la chaîne fonctionne sans vraies photos.
Ne mesure rien sur du vrai cacao : un modèle entraîné ainsi doit l'être avec --demo.

    python synthese.py donnees/synthese"""
import sys
from pathlib import Path

import cv2
import numpy as np

from cacao_ia.config import CLASSES
from cacao_ia.images import ecrire

FOND = (225, 225, 225)
TEINTES = {"normale": (45, 75, 125), "ardoisee": (105, 100, 95), "moisie": (45, 75, 125), "cassee": (45, 75, 125)}


def dessiner(img, cx, cy, classe, rng, r=30):
    angle = float(rng.uniform(0, 180))
    teinte = tuple(int(np.clip(v + rng.integers(-12, 13), 0, 255)) for v in TEINTES[classe])
    arc = (0, 215) if classe == "cassee" else (0, 360)
    cv2.ellipse(img, (cx, cy), (r, int(r * 0.6)), angle, *arc, teinte, -1, cv2.LINE_AA)
    if classe == "moisie":
        for _ in range(7):
            dx, dy = rng.integers(-r // 3, r // 3 + 1, 2)
            cv2.circle(img, (cx + int(dx), cy + int(dy)), max(2, r // 8), (190, 205, 200), -1, cv2.LINE_AA)


def plateau(classes, rng, colonnes=10, pas=90):
    lignes = -(-len(classes) // colonnes)
    img = np.full((lignes * pas + 40, colonnes * pas + 40, 3), FOND, np.uint8)
    for i, c in enumerate(classes):
        dessiner(img, 20 + pas // 2 + (i % colonnes) * pas, 20 + pas // 2 + (i // colonnes) * pas, c, rng)
    bruit = rng.normal(0, 3, img.shape)
    return np.clip(img + bruit, 0, 255).astype(np.uint8)


def jeu(dossier, par_classe=60, graine=0):
    rng = np.random.default_rng(graine)
    for c in CLASSES:
        for i in range(par_classe):
            ecrire(Path(dossier) / c / f"{i:03d}.png", plateau([c], rng, 1))


if __name__ == "__main__":
    jeu(sys.argv[1])
