"""Calcul des proportions et PROPOSITION de grade.

Le grade n'est qu'une proposition : la decision humaine (validation) prevaut.
Les seuils viennent de seuils.json (a confirmer avec un controleur / guide ARS 1000).
"""
from .config import load_seuils


def pct(n: int, total: int) -> float:
    return round(100.0 * n / total, 2) if total else 0.0


def evaluer(n_feves: int, n_moisies: int, n_ardoisees: int, n_incertaines: int,
            humidite_pct: float | None = None, seuils: dict | None = None) -> dict:
    s = seuils or load_seuils()
    p_moi, p_ard, p_inc = pct(n_moisies, n_feves), pct(n_ardoisees, n_feves), pct(n_incertaines, n_feves)
    raisons: list[str] = []
    grade = None
    for g in s["grades"]:
        if g["moisies_max_pct"] is None or g["ardoisees_max_pct"] is None:
            continue  # grade non renseigne
        if p_moi <= g["moisies_max_pct"] and p_ard <= g["ardoisees_max_pct"]:
            grade = g["nom"]
            break
    if grade is None:
        verdict = "Hors Grade I — à vérifier"
        raisons.append(f"moisies {p_moi}% / ardoisées {p_ard}% au-dessus des seuils")
    else:
        verdict = f"{grade} (proposé)"
    if humidite_pct is not None and humidite_pct > s["humidite_max_pct"]:
        raisons.append(f"humidité {humidite_pct}% > {s['humidite_max_pct']}%")
    if p_inc > s["incertaines_max_pct"]:
        raisons.append(f"{p_inc}% de fèves incertaines (> {s['incertaines_max_pct']}%)")
    a_verifier = grade is None or p_inc > s["incertaines_max_pct"] or \
        (humidite_pct is not None and humidite_pct > s["humidite_max_pct"])
    return {"pct_moisies": p_moi, "pct_ardoisees": p_ard, "pct_incertaines": p_inc,
            "grade_propose": verdict, "raisons": raisons,
            "statut": "a_verifier" if a_verifier else "auto"}
