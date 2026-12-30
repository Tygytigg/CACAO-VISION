from app.grading import evaluer

S = {"humidite_max_pct": 8.0, "incertaines_max_pct": 5.0,
     "grades": [{"nom": "Grade I", "moisies_max_pct": 3.0, "ardoisees_max_pct": 3.0},
                {"nom": "Grade II", "moisies_max_pct": None, "ardoisees_max_pct": None}]}


def test_grade1_ok():
    r = evaluer(300, 6, 6, 3, 7.5, S)           # 2% / 2% / 1%
    assert r["grade_propose"] == "Grade I (proposé)" and r["statut"] == "auto"


def test_limite_incluse():
    assert evaluer(300, 9, 9, 0, None, S)["grade_propose"].startswith("Grade I")   # 3.00% pile


def test_hors_grade1():
    r = evaluer(300, 12, 0, 0, None, S)          # 4% moisies
    assert r["grade_propose"].startswith("Hors Grade I") and r["statut"] == "a_verifier"


def test_humidite_force_verification():
    r = evaluer(300, 0, 0, 0, 9.2, S)
    assert r["statut"] == "a_verifier" and any("humidité" in x for x in r["raisons"])


def test_trop_d_incertaines():
    r = evaluer(300, 0, 0, 30, None, S)          # 10%
    assert r["statut"] == "a_verifier"


def test_grade_non_renseigne_ignore():
    # un grade dont les seuils sont null ne doit jamais etre propose
    assert "Grade II" not in evaluer(300, 20, 20, 0, None, S)["grade_propose"]
