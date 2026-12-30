"""CACAO-VISION — plateforme de supervision (M4).  Lancer : uvicorn app.main:app --reload"""
import io
import secrets
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, models, schemas
from .db import Base, engine, get_db
from .grading import evaluer, pct
from .qrutil import qr_png_bytes
from .report import build_report

MAX_IMAGE = 8 * 1024 * 1024


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="CACAO-VISION — Plateforme", version="0.1.0", lifespan=lifespan)


def require_station(x_api_key: str = Header(default="")):
    if not secrets.compare_digest(x_api_key.encode(), config.STATION_API_KEY.encode()):
        raise HTTPException(401, "Clé API station invalide (en-tête X-API-Key)")


def log(db: Session, lot: models.Lot, type_: str, acteur: str, detail: str):
    db.add(models.Evenement(lot_id=lot.id, type=type_, acteur=acteur, detail=detail))


def get_lot(db: Session, code: str) -> models.Lot:
    lot = db.scalar(select(models.Lot).where(models.Lot.code == code))
    if not lot:
        raise HTTPException(404, "Lot introuvable")
    return lot


def analyse_out(a: models.Analyse) -> schemas.AnalyseOut:
    return schemas.AnalyseOut(
        id=a.id, created_at=a.created_at, station_id=a.station_id, n_feves=a.n_feves,
        n_normales=a.n_normales, n_moisies=a.n_moisies, n_ardoisees=a.n_ardoisees,
        n_cassees=a.n_cassees, n_incertaines=a.n_incertaines, n_etrangeres=a.n_etrangeres,
        modele_version=a.modele_version,
        image_url=f"/media/{a.image_path}" if a.image_path else None,
        statut=a.statut, grade_propose=a.grade_propose,
        raisons=[r for r in a.raisons.split(" | ") if r],
        pct_moisies=pct(a.n_moisies, a.n_feves), pct_ardoisees=pct(a.n_ardoisees, a.n_feves),
        pct_incertaines=pct(a.n_incertaines, a.n_feves),
        validations=[schemas.ValidationOut.model_validate(v) for v in a.validations])


def lot_summary(lot: models.Lot) -> dict:
    d = dict(code=lot.code, origine=lot.origine, cooperative=lot.cooperative, poids_kg=lot.poids_kg,
             humidite_pct=lot.humidite_pct, date_reception=lot.date_reception, source=lot.source,
             notes=lot.notes, created_at=lot.created_at, nb_analyses=len(lot.analyses))
    if lot.analyses:
        last = lot.analyses[-1]
        d["statut"] = last.statut
        d["grade"] = last.validations[-1].grade_final if last.validations else last.grade_propose
    else:
        d["statut"], d["grade"] = "sans_analyse", ""
    return d


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


# ---------- Lots ----------
@app.post("/api/lots", response_model=schemas.LotOut, status_code=201)
def creer_lot(data: schemas.LotIn, db: Session = Depends(get_db)):
    d = data.date_reception or date.today()
    prefix = f"LOT-{d:%Y%m%d}-"
    existants = db.scalars(select(models.Lot.code).where(models.Lot.code.like(prefix + "%"))).all()
    n = max([int(c.split("-")[-1]) for c in existants] + [0]) + 1
    lot = models.Lot(code=f"{prefix}{n:03d}", origine=data.origine.strip(), cooperative=data.cooperative.strip(),
                     poids_kg=data.poids_kg, humidite_pct=data.humidite_pct, date_reception=d,
                     source=data.source, notes=data.notes)
    db.add(lot)
    db.flush()
    log(db, lot, "lot_cree", "operateur", f"origine={lot.origine}")
    db.commit()
    return schemas.LotOut(**lot_summary(lot))


@app.get("/api/lots", response_model=list[schemas.LotOut])
def lister_lots(statut: str | None = None, origine: str | None = None, q: str | None = None,
                limit: int = Query(200, le=1000), db: Session = Depends(get_db)):
    lots = db.scalars(select(models.Lot).order_by(models.Lot.id.desc())).all()
    out = [lot_summary(l) for l in lots]
    if statut:
        out = [l for l in out if l["statut"] == statut]
    if origine:
        out = [l for l in out if origine.lower() in l["origine"].lower()]
    if q:
        out = [l for l in out if q.lower() in (l["code"] + l["origine"] + l["cooperative"]).lower()]
    return out[:limit]


@app.get("/api/lots/{code}", response_model=schemas.LotDetail)
def detail_lot(code: str, db: Session = Depends(get_db)):
    lot = get_lot(db, code)
    return schemas.LotDetail(**lot_summary(lot),
                             analyses=[analyse_out(a) for a in reversed(lot.analyses)],
                             evenements=[schemas.EvenementOut.model_validate(e) for e in reversed(lot.evenements)])


# ---------- Analyses (appelees par la station M3 / le module IA M2) ----------
@app.post("/api/lots/{code}/analyses", response_model=schemas.AnalyseOut, status_code=201,
          dependencies=[Depends(require_station)])
def ajouter_analyse(code: str, data: schemas.AnalyseIn, db: Session = Depends(get_db)):
    lot = get_lot(db, code)
    ev = evaluer(data.n_feves, data.n_moisies, data.n_ardoisees, data.n_incertaines, lot.humidite_pct)
    a = models.Analyse(lot_id=lot.id, station_id=data.station_id, n_feves=data.n_feves,
                       n_normales=data.n_normales, n_moisies=data.n_moisies, n_ardoisees=data.n_ardoisees,
                       n_cassees=data.n_cassees, n_incertaines=data.n_incertaines,
                       n_etrangeres=data.n_etrangeres, modele_version=data.modele_version,
                       statut=ev["statut"], grade_propose=ev["grade_propose"],
                       raisons=" | ".join(ev["raisons"]))
    db.add(a)
    db.flush()
    log(db, lot, "analyse_recue", data.station_id,
        f"analyse #{a.id}: {ev['grade_propose']} ({ev['statut']})")
    db.commit()
    return analyse_out(a)


@app.post("/api/analyses/{analyse_id}/image", dependencies=[Depends(require_station)])
async def envoyer_image(analyse_id: int, fichier: UploadFile = File(...), db: Session = Depends(get_db)):
    a = db.get(models.Analyse, analyse_id)
    if not a:
        raise HTTPException(404, "Analyse introuvable")
    raw = await fichier.read(MAX_IMAGE + 1)
    if len(raw) > MAX_IMAGE:
        raise HTTPException(413, "Image trop volumineuse (max 8 Mo)")
    try:
        img = Image.open(io.BytesIO(raw))
        fmt = (img.format or "").upper()
        img.verify()
    except Exception:
        raise HTTPException(422, "Fichier image invalide")
    ext = {"JPEG": "jpg", "PNG": "png"}.get(fmt)
    if not ext:
        raise HTTPException(422, "Formats acceptés : JPEG, PNG")
    name = f"analyse_{a.id}.{ext}"
    (config.MEDIA_DIR / name).write_bytes(raw)
    a.image_path = name
    db.commit()
    return {"image_url": f"/media/{name}"}


# ---------- Validation humaine ----------
@app.post("/api/analyses/{analyse_id}/validation", response_model=schemas.ValidationOut, status_code=201)
def valider(analyse_id: int, data: schemas.ValidationIn, db: Session = Depends(get_db)):
    a = db.get(models.Analyse, analyse_id)
    if not a:
        raise HTTPException(404, "Analyse introuvable")
    if data.decision == "confirme":
        c = dict(n_normales=a.n_normales, n_moisies=a.n_moisies, n_ardoisees=a.n_ardoisees,
                 n_cassees=a.n_cassees, n_incertaines=a.n_incertaines)
    else:
        c = dict(n_normales=data.n_normales, n_moisies=data.n_moisies, n_ardoisees=data.n_ardoisees,
                 n_cassees=data.n_cassees, n_incertaines=data.n_incertaines or 0)
        if any(v is None for v in c.values()):
            raise HTTPException(422, "Correction : renseigner normales, moisies, ardoisées et cassées")
        if sum(c.values()) != a.n_feves:
            raise HTTPException(422, f"La somme des classes ({sum(c.values())}) doit égaler {a.n_feves}")
    ev = evaluer(a.n_feves, c["n_moisies"], c["n_ardoisees"], c["n_incertaines"], a.lot.humidite_pct)
    grade_final = ev["grade_propose"].replace("(proposé)", "(validé)").replace(" — à vérifier", " (validé)")
    v = models.Validation(analyse_id=a.id, valideur=data.valideur.strip(), decision=data.decision,
                          grade_final=grade_final, commentaire=data.commentaire, **c)
    a.statut = "valide"
    db.add(v)
    log(db, a.lot, "validation", data.valideur.strip(), f"analyse #{a.id}: {data.decision} → {grade_final}")
    db.commit()
    return schemas.ValidationOut.model_validate(v)


# ---------- QR + rapport ----------
@app.get("/api/lots/{code}/qr.png")
def qr_lot(code: str, db: Session = Depends(get_db)):
    lot = get_lot(db, code)
    return Response(qr_png_bytes(f"{config.BASE_URL}/#/lot/{lot.code}"), media_type="image/png")


@app.get("/api/lots/{code}/report.pdf")
def rapport(code: str, db: Session = Depends(get_db)):
    lot = get_lot(db, code)
    last = lot.analyses[-1] if lot.analyses else None
    val = last.validations[-1] if last and last.validations else None
    return Response(build_report(lot, last, val), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{lot.code}.pdf"'})


# ---------- Statistiques ----------
@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    lots = db.scalars(select(models.Lot)).all()
    analyses = db.scalars(select(models.Analyse)).all()
    summaries = [lot_summary(l) for l in lots]
    avec = [s for s in summaries if s["nb_analyses"]]
    g1 = [s for s in avec if s["grade"].startswith("Grade I ")]
    par_origine: dict[str, list] = defaultdict(list)
    for l in lots:
        if l.analyses:
            a = l.analyses[-1]
            par_origine[l.origine].append((pct(a.n_moisies, a.n_feves), pct(a.n_ardoisees, a.n_feves)))
    defauts = [{"origine": o, "lots": len(v),
                "moisies_pct": round(sum(x[0] for x in v) / len(v), 2),
                "ardoisees_pct": round(sum(x[1] for x in v) / len(v), 2)}
               for o, v in par_origine.items()]
    defauts.sort(key=lambda d: -d["moisies_pct"])
    sem: dict[str, list] = defaultdict(list)
    for a in analyses:
        y, w, _ = a.created_at.isocalendar()
        sem[f"{y}-S{w:02d}"].append(pct(a.n_moisies, a.n_feves))
    tendance = [{"semaine": k, "moisies_pct": round(sum(v) / len(v), 2), "analyses": len(v)}
                for k, v in sorted(sem.items())]
    return {"total_lots": len(lots), "total_analyses": len(analyses),
            "a_verifier": sum(1 for s in summaries if s["statut"] == "a_verifier"),
            "taux_grade1_pct": round(100 * len(g1) / len(avec), 1) if avec else None,
            "lots_demo": sum(1 for l in lots if l.source == "demo"),
            "defauts_par_origine": defauts, "tendance_hebdo": tendance}


app.mount("/media", StaticFiles(directory=str(config.MEDIA_DIR)), name="media")
app.mount("/", StaticFiles(directory=str(config.BASE_DIR / "web"), html=True), name="web")
