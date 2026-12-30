"""Constantes partagées par l'entraînement et l'analyse."""
# L'ordre fixe les sorties du réseau : ne pas le changer sans réentraîner.
CLASSES = ["ardoisee", "cassee", "moisie", "normale"]
INCERTAINE = "incertaine"
# Classe -> champ du contrat d'API de la plateforme (M4)
CHAMPS_API = {"normale": "n_normales", "moisie": "n_moisies", "ardoisee": "n_ardoisees",
              "cassee": "n_cassees", INCERTAINE: "n_incertaines"}
TAILLE = 224
MOYENNE = (0.485, 0.456, 0.406)
ECART_TYPE = (0.229, 0.224, 0.225)
