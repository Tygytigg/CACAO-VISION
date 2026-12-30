import cv2
import numpy as np
import pytest

import analyser as cli
from cacao_ia import plateforme
from cacao_ia.config import CLASSES, INCERTAINE, TAILLE
from cacao_ia.images import detecter, normaliser, vignette_unique
from cacao_ia.modele import choisir_seuil
from synthese import FOND, dessiner, plateau

RNG = np.random.default_rng(1)


@pytest.mark.parametrize("n", [1, 23, 100])
def test_compte_les_feves(n):
    assert len(detecter(plateau(["normale"] * n, RNG))) == n


def test_plateau_mixte():
    classes = [CLASSES[i % 4] for i in range(60)]
    assert len(detecter(plateau(classes, RNG))) == 60


def test_plateau_vide():
    vide = np.clip(np.full((400, 400, 3), FOND) + RNG.normal(0, 3, (400, 400, 3)), 0, 255).astype(np.uint8)
    assert detecter(vide) == []


def test_feves_qui_se_touchent():
    img = np.full((200, 300, 3), FOND, np.uint8)
    for x in (100, 157):
        cv2.ellipse(img, (x, 100), (30, 20), 0, 0, 360, (45, 75, 125), -1)
    assert len(detecter(img)) == 2


def test_grande_image_coordonnees():
    img = np.full((3000, 4000, 3), FOND, np.uint8)
    dessiner(img, 3000, 2000, "normale", RNG, r=200)
    f, = detecter(img)
    assert abs(f.x + f.l / 2 - 3000) < 15 and abs(f.y + f.h / 2 - 2000) < 15


def test_vignette_et_normalisation():
    v = vignette_unique(plateau(["moisie"], RNG, 1))
    assert v.shape == (TAILLE, TAILLE, 3) and v[0, 0].sum() == 0
    x = normaliser([v, v])
    assert x.shape == (2, 3, TAILLE, TAILLE) and x.dtype == np.float32


def test_seuil():
    p = np.array([[.9, .1], [.8, .2], [.6, .4], [.55, .45]])
    y = np.array([0, 0, 1, 1])
    assert 0.6 < choisir_seuil(p, y, 1.0) <= 0.8


class FauxModele:
    version, demo = "test", False

    def predire(self, v):
        return [(INCERTAINE if i % 5 == 0 else CLASSES[i % 4], CLASSES[i % 4], .8) for i in range(len(v))]


def test_somme_egale_n_feves():
    d, vues, inc = cli.analyser([plateau(["normale"] * 30, RNG)] * 2, FauxModele())
    assert d["n_feves"] == 60 == sum(d[k] for k in
        ("n_normales", "n_moisies", "n_ardoisees", "n_cassees", "n_incertaines"))
    assert len(inc) == d["n_incertaines"] == 12 and len(vues) == 2


def test_demo_refuse_sur_lot_reel(monkeypatch):
    class R:
        def raise_for_status(self): pass
        def json(self): return {"source": "reel"}
    monkeypatch.setattr(plateforme.requests, "get", lambda *a, **k: R())
    monkeypatch.setattr(plateforme.requests, "post", lambda *a, **k: pytest.fail("ne doit rien envoyer"))
    with pytest.raises(ValueError, match="démonstration"):
        plateforme.Plateforme("http://x", "k").envoyer("LOT", {}, None, demo=True)
