"""Prétraitement : trouver chaque fève sur le plateau et la découper."""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .config import ECART_TYPE, MOYENNE, TAILLE

COTE_TRAVAIL = 1600  # la détection se fait sur une image réduite


@dataclass
class Feve:
    x: int
    y: int
    l: int
    h: int
    vignette: np.ndarray  # BGR, TAILLE x TAILLE, fond noir


def lire(chemin) -> np.ndarray:
    # imdecode plutôt que imread : imread échoue sous Windows avec des accents dans le chemin
    img = cv2.imdecode(np.fromfile(str(chemin), np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Image illisible : {chemin}")
    return img


def ecrire(chemin, img, qualite=90):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    options = [cv2.IMWRITE_JPEG_QUALITY, qualite] if chemin.suffix.lower() in (".jpg", ".jpeg") else []
    ok, buf = cv2.imencode(chemin.suffix, img, options)
    if not ok:
        raise ValueError(f"Écriture impossible : {chemin}")
    buf.tofile(str(chemin))


def masque_feves(img: np.ndarray) -> np.ndarray:
    """Sépare les fèves du fond. Suppose un fond uni, visible sur le bord de l'image."""
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    b = max(2, min(img.shape[:2]) // 50)
    bord = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3),
                           lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    dist = np.linalg.norm(lab - np.median(bord, axis=0), axis=2)
    dist = np.clip(dist, 0, 255).astype(np.uint8)
    seuil, _ = cv2.threshold(dist, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = (dist > max(seuil * 0.8, 12)).astype(np.uint8) * 255  # 12 : plancher contre le bruit
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    plein = np.zeros_like(m)
    cv2.drawContours(plein, contours, -1, 255, cv2.FILLED)  # bouche les trous internes
    return plein


def _separer(m: np.ndarray) -> np.ndarray:
    """Étiquette les fèves ; coupe celles qui se touchent légèrement (watershed)."""
    dist = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    n, zones = cv2.connectedComponents(m)
    graines = np.zeros_like(m)
    for i in range(1, n):
        zone = zones == i
        graines[zone & (dist > 0.6 * dist[zone].max())] = 255
    _, marques = cv2.connectedComponents(graines)
    marques = marques + 1
    marques[(m > 0) & (graines == 0)] = 0
    marques = cv2.watershed(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR), marques.astype(np.int32))
    marques[marques <= 1] = 0
    return marques


def _vignette(img, masque, x, y, l, h) -> np.ndarray:
    """Découpe carrée centrée, fond noir, proportions conservées."""
    cote = int(max(l, h) * 1.1) + 2
    carre = np.zeros((cote, cote, 3), np.uint8)
    ox, oy = (cote - l) // 2, (cote - h) // 2
    carre[oy:oy + h, ox:ox + l] = cv2.bitwise_and(img[y:y + h, x:x + l], img[y:y + h, x:x + l],
                                                  mask=masque)
    return cv2.resize(carre, (TAILLE, TAILLE), interpolation=cv2.INTER_AREA)


def detecter(img: np.ndarray, separer: bool = True) -> list[Feve]:
    """Renvoie les fèves, de haut en bas. Les objets < 20 % de l'aire médiane sont ignorés."""
    ech = min(1.0, COTE_TRAVAIL / max(img.shape[:2]))
    petite = cv2.resize(img, None, fx=ech, fy=ech, interpolation=cv2.INTER_AREA) if ech < 1 else img
    m = masque_feves(petite)
    marques = _separer(m) if separer else cv2.connectedComponents(m)[1].astype(np.int32)
    objets = []
    for i in np.unique(marques[marques > 0]):
        ys, xs = np.where(marques == i)
        objets.append((len(xs), i, xs.min(), ys.min(), np.ptp(xs) + 1, np.ptp(ys) + 1))
    objets = [o for o in objets if o[0] >= 0.0002 * m.size]
    if not objets:
        return []
    mediane = float(np.median([o[0] for o in objets]))
    feves = []
    for aire, i, x, y, l, h in objets:
        if aire < 0.2 * mediane:
            continue
        X, Y = int(x / ech), int(y / ech)
        L, H = min(int(np.ceil(l / ech)), img.shape[1] - X), min(int(np.ceil(h / ech)), img.shape[0] - Y)
        local = (marques[y:y + h, x:x + l] == i).astype(np.uint8) * 255
        local = cv2.resize(local, (L, H), interpolation=cv2.INTER_NEAREST)
        feves.append(Feve(X, Y, L, H, _vignette(img, local, X, Y, L, H)))
    return sorted(feves, key=lambda f: (f.y, f.x))


def vignette_unique(img: np.ndarray) -> np.ndarray | None:
    """Pour une photo d'une seule fève (jeu d'entraînement) : garde le plus grand objet."""
    feves = detecter(img, separer=False)
    return max(feves, key=lambda f: f.l * f.h).vignette if feves else None


def normaliser(vignettes: list[np.ndarray]) -> np.ndarray:
    """BGR uint8 -> lot NCHW float32 normalisé, identique à l'entraînement."""
    x = np.stack(vignettes)[..., ::-1].astype(np.float32) / 255
    x = (x - np.array(MOYENNE, np.float32)) / np.array(ECART_TYPE, np.float32)
    return np.ascontiguousarray(x.transpose(0, 3, 1, 2))
