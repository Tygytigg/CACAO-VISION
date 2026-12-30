"""Remplit la base avec des lots FICTIFS (source='demo') pour tester l'interface.
Ces donnees ne doivent jamais etre presentees comme des resultats reels (art. 9.4)."""
import os
import random
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import models  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.grading import evaluer  # noqa: E402

ORIGINES = [("Gagnoa", "COOP-GAGNOA", 2.2), ("Soubré", "COOP-SOUBRE", 3.4), ("Daloa", "COOP-DALOA", 1.6),
            ("Divo", "COOP-DIVO", 4.1), ("Abengourou", "COOP-ABG", 2.8)]


def main(n_par_origine=6):
    rnd = random.Random(2027)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    k = 0
    for origine, coop, tx_moisi in ORIGINES:
        for i in range(n_par_origine):
            jours = rnd.randint(0, 35)
            d = date.today() - timedelta(days=jours)
            lot = models.Lot(code=f"DEMO-{d:%Y%m%d}-{k:03d}", origine=origine, cooperative=coop,
                             poids_kg=round(rnd.uniform(400, 2500), 1), humidite_pct=round(rnd.uniform(6.5, 9.0), 1),
                             date_reception=d, source="demo", notes="Lot fictif de démonstration")
            db.add(lot); db.flush(); k += 1
            n = 300
            moi = max(0, round(rnd.gauss(n * tx_moisi / 100, 3)))
            ard = max(0, round(rnd.gauss(n * 0.025, 2)))
            cas = rnd.randint(5, 20); inc = rnd.randint(0, 20)
            nor = n - moi - ard - cas - inc
            ev = evaluer(n, moi, ard, inc, lot.humidite_pct)
            created = datetime.combine(d, datetime.min.time()) + timedelta(hours=rnd.randint(8, 17))
            a = models.Analyse(lot_id=lot.id, created_at=created, station_id="station-demo", n_feves=n,
                               n_normales=nor, n_moisies=moi, n_ardoisees=ard, n_cassees=cas, n_incertaines=inc,
                               modele_version="demo", statut=ev["statut"], grade_propose=ev["grade_propose"],
                               raisons=" | ".join(ev["raisons"]))
            db.add(a); db.flush()
            db.add(models.Evenement(lot_id=lot.id, type="analyse_recue", acteur="station-demo",
                                    detail=f"analyse #{a.id}: {ev['grade_propose']}", created_at=created))
            if ev["statut"] == "auto" and rnd.random() < 0.5:
                g = ev["grade_propose"].replace("(proposé)", "(validé)")
                db.add(models.Validation(analyse_id=a.id, valideur="Opérateur démo", decision="confirme",
                                         n_normales=nor, n_moisies=moi, n_ardoisees=ard, n_cassees=cas,
                                         n_incertaines=inc, grade_final=g, created_at=created))
                a.statut = "valide"
    db.commit()
    print(f"{k} lots de démonstration créés (source='demo').")


if __name__ == "__main__":
    main()
