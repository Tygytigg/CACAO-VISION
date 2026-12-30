# CACAO-VISION — Vision & IA (rôle M2)

À partir des photos du plateau, ce module détecte chaque fève coupée, la classe avec un CNN
(normale, moisie, ardoisée, cassée), signale les cas incertains et envoie les totaux à la
plateforme de supervision (M4).

> **État : aucun modèle entraîné sur de vraies fèves n'est fourni.** La chaîne a été testée avec
> des fèves *dessinées* (`synthese.py`). Ces essais ne disent rien de la précision sur du vrai cacao
> et ne doivent pas être présentés comme des résultats (art. 9.4 du règlement).

## Installation
```bash
pip install -r requirements.txt                  # analyse seule (PC ou Raspberry Pi)
pip install -r requirements-entrainement.txt     # + entraînement et tests
python -m pytest -q
```

## 1. Préparer les données
Une photo par fève, rangée dans un dossier au nom de sa classe :
```bash
python preparer.py chemin/des/photos --sortie donnees/vignettes
```
Nommer vos photos `LOT__numero.jpg` : les fèves d'un même lot restent alors du même côté de la
séparation entraînement / test, sinon la précision mesurée est surestimée.

Jeux publics utilisables (CC BY 4.0, auteurs à citer dans le rapport) :
- [Image Datasets of Cocoa Beans for Taxonomy Nuances Evaluation](https://data.mendeley.com/datasets/pcx7mj68yn/4)
  (F. Antunes, Brésil) : 14 classes, 100 images par classe. N'utiliser **qu'une** des six archives :
  elles dérivent du même jeu source, et les mélanger risque de placer une même fève en entraînement et en test.
- [cocoaNoise](https://data.mendeley.com/datasets/z5n4fy9whk/1) (Nigeria) : moisies, ardoisées, cassées, bonnes.
  Ses fèves cassées sont photographiées **non coupées**, contrairement à celles de la station.

`correspondance.json` relie leurs classes aux nôtres. Choix à faire valider par un contrôleur :
violettes → normales, « brittle » → cassées, plates / germées / agglutinées → ignorées.

## 2. Entraîner
```bash
python entrainer.py --donnees donnees/vignettes --version cnn-0.1
```
MobileNetV3-Small pré-entraîné sur ImageNet (poids téléchargés au premier lancement), séparation
70 / 15 / 15. Le résultat va dans `modeles/courant/` : `modele.onnx` et `modele.json` (précision et
rappel par classe, matrice de confusion, seuil).

**Fève incertaine** : confiance inférieure au seuil. Ce seuil est choisi sur la validation pour que
les fèves acceptées soient justes à 95 % (`--exactitude-cible`) ; il vaut 0,99 si la cible est inatteignable.

## 3. Analyser un lot
```bash
python analyser.py photo1.jpg photo2.jpg
python analyser.py photo*.jpg --lot LOT-20270210-001 --envoyer
```
Variables d'environnement : `STATION_API_KEY` (obligatoire pour l'envoi) et `PLATEFORME_URL`
(défaut `http://localhost:8000`). `sorties/<lot>/` contient les photos annotées, `resultat.json` et
les vignettes `a_verifier/`. Un modèle entraîné avec `--demo` ne peut pas écrire dans un lot réel.

## Pour M3 (station)
- fond **uni et contrasté**, visible sur tout le bord de la photo ;
- éclairage constant et diffus, sans ombre marquée ; exposition et balance des blancs fixes ;
- fèves espacées : un léger contact est géré, pas la superposition ;
- chaque fève photographiée une seule fois, sinon elle est comptée deux fois.

## Limites connues
- Matières étrangères non reconnues : les compter à la main avec `--etrangeres N`.
- Les objets de moins de 20 % de la taille médiane sont ignorés (débris).
- Pas encore de carte de chaleur expliquant la décision ; seules la classe et la confiance sont affichées.

## Essai sans vraies photos
```bash
python synthese.py donnees/synthese
python preparer.py donnees/synthese --sortie donnees/vignettes_demo
python entrainer.py --donnees donnees/vignettes_demo --sortie modeles/demo --demo --sans-preentrainement
```
