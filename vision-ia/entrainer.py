"""Entraîne le CNN (MobileNetV3-Small), l'évalue sur un jeu de test et l'exporte en ONNX.

    python entrainer.py --donnees donnees/vignettes --version cnn-0.1"""
import argparse
import json
import random
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from cacao_ia.config import CLASSES, ECART_TYPE, MOYENNE, TAILLE
from cacao_ia.images import lire, normaliser
from cacao_ia.modele import choisir_seuil, softmax


def separer(dossier: Path, graine: int):
    """70 / 15 / 15 par classe, sans partager un même lot (préfixe avant « __ ») entre les parties."""
    parties = ([], [], [])
    vus = {}
    rng = random.Random(graine)
    for k, c in enumerate(CLASSES):
        groupes = defaultdict(list)
        for f in sorted((dossier / c).glob("*.png")):
            groupes[f.name.split("__")[0] if "__" in f.name else f.name].append((f, k))
        libres = [g for g in groupes if g not in vus]
        rng.shuffle(libres)
        n = len(libres)
        for i, g in enumerate(libres):
            vus[g] = 0 if i < 0.70 * n else 1 if i < 0.85 * n else 2
        for g, items in groupes.items():
            parties[vus[g]].extend(items)
    for nom, p in zip(("entraînement", "validation", "test"), parties):
        manque = set(range(len(CLASSES))) - {k for _, k in p}
        if manque:
            raise SystemExit(f"Pas d'image en {nom} pour : {[CLASSES[k] for k in manque]}. "
                             "Ajoutez des photos (ou des lots) pour ces classes.")
    return parties


def charger(items):
    x = torch.from_numpy(normaliser([lire(f) for f, _ in items]))
    return x, torch.tensor([k for _, k in items])


def augmenter(x):
    """Retournements, quarts de tour et petite variation d'éclairage.
    Pas de changement de teinte : la couleur distingue une ardoisée d'une normale."""
    if random.random() < 0.5:
        x = x.flip(3)
    x = torch.rot90(x, random.randrange(4), (2, 3))
    gain = 1 + (torch.rand(len(x), 1, 1, 1) - 0.5) * 0.3
    decalage = torch.tensor(MOYENNE).div(torch.tensor(ECART_TYPE)).view(1, 3, 1, 1)
    return (x + decalage) * gain - decalage  # gain appliqué aux pixels, pas aux valeurs normalisées


@torch.no_grad()
def logits(modele, x):
    modele.eval()
    return torch.cat([modele(p) for p in x.split(64)]).numpy()


def rapport(probas, y, seuil):
    pred, conf = probas.argmax(1), probas.max(1)
    n = len(CLASSES)
    mat = np.zeros((n, n), int)
    np.add.at(mat, (y, pred), 1)
    ok = conf >= seuil
    par_classe = {}
    for i, c in enumerate(CLASSES):
        vp = mat[i, i]
        par_classe[c] = {"precision": round(float(vp / max(1, mat[:, i].sum())), 3),
                         "rappel": round(float(vp / max(1, mat[i].sum())), 3),
                         "images": int(mat[i].sum())}
    return {"exactitude": round(float((pred == y).mean()), 4),
            "rappel_moyen": round(float(np.mean([v["rappel"] for v in par_classe.values()])), 4),
            "part_incertaines": round(float((~ok).mean()), 4),
            "exactitude_hors_incertaines": round(float((pred == y)[ok].mean()), 4) if ok.any() else None,
            "par_classe": par_classe, "matrice_confusion_lignes_verite": mat.tolist()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--donnees", type=Path, default=Path("donnees/vignettes"))
    ap.add_argument("--sortie", type=Path, default=Path("modeles/courant"))
    ap.add_argument("--version", default="cnn-0.1")
    ap.add_argument("--epoques", type=int, default=15)
    ap.add_argument("--lot", type=int, default=32)
    ap.add_argument("--graine", type=int, default=0)
    ap.add_argument("--exactitude-cible", type=float, default=0.95)
    ap.add_argument("--sans-preentrainement", action="store_true", help="ne télécharge pas les poids ImageNet")
    ap.add_argument("--demo", action="store_true", help="données synthétiques : envoi interdit vers un lot réel")
    a = ap.parse_args()
    random.seed(a.graine); np.random.seed(a.graine); torch.manual_seed(a.graine)

    parties = separer(a.donnees, a.graine)
    (xa, ya), (xv, yv), (xt, yt) = map(charger, parties)
    print(f"Images : {len(ya)} entraînement, {len(yv)} validation, {len(yt)} test")

    modele = mobilenet_v3_small(weights=None if a.sans_preentrainement else MobileNet_V3_Small_Weights.DEFAULT)
    modele.classifier[3] = nn.Linear(modele.classifier[3].in_features, len(CLASSES))
    for m in modele.modules():
        if isinstance(m, nn.BatchNorm2d):
            m.momentum = 0.1  # 0,01 par défaut : trop lent pour un petit jeu de données
    eff = torch.bincount(ya, minlength=len(CLASSES)).float()
    perte = nn.CrossEntropyLoss(weight=eff.sum() / (len(CLASSES) * eff))  # classes déséquilibrées
    opt = torch.optim.AdamW(modele.parameters(), lr=1e-3, weight_decay=1e-4)
    pas = max(1, len(ya) // a.lot)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=pas * a.epoques)

    meilleur, etat = float("inf"), None
    for ep in range(1, a.epoques + 1):
        t = time.time()
        modele.train()
        for idx in torch.randperm(len(ya))[:pas * a.lot].split(a.lot):
            opt.zero_grad()
            perte(modele(augmenter(xa[idx])), ya[idx]).backward()
            opt.step(); plan.step()
        z = logits(modele, xv)
        pv = float(perte(torch.from_numpy(z), yv))
        print(f"époque {ep:2d}  perte val {pv:.3f}  exactitude val {(z.argmax(1) == yv.numpy()).mean():.3f}"
              f"  ({time.time() - t:.0f} s)", flush=True)
        if pv < meilleur:
            meilleur, etat = pv, {k: v.clone() for k, v in modele.state_dict().items()}
    modele.load_state_dict(etat)

    # Seuil choisi sur la validation ; le test ne sert qu'à la mesure finale.
    seuil = choisir_seuil(softmax(logits(modele, xv)), yv.numpy(), a.exactitude_cible)
    res = rapport(softmax(logits(modele, xt)), yt.numpy(), seuil)
    a.sortie.mkdir(parents=True, exist_ok=True)
    modele.eval()
    torch.onnx.export(modele, (torch.zeros(2, 3, TAILLE, TAILLE),), str(a.sortie / "modele.onnx"),
                      input_names=["image"], output_names=["logits"], dynamo=True, external_data=False,
                      dynamic_shapes=({0: torch.export.Dim("n")},))
    version = f"demo-{a.version}" if a.demo else a.version
    infos = {"version": version, "demo": a.demo, "classes": CLASSES, "seuil_confiance": seuil,
             "date": datetime.now().isoformat(timespec="seconds"),
             "images": {"entrainement": len(ya), "validation": len(yv), "test": len(yt)}, "test": res}
    (a.sortie / "modele.json").write_text(json.dumps(infos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    print(f"Seuil de confiance : {seuil}  ->  {a.sortie}")


if __name__ == "__main__":
    main()
