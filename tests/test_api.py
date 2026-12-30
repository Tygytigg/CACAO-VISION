import io

from PIL import Image

from .conftest import HDR

ANALYSE = dict(n_feves=300, n_normales=270, n_moisies=6, n_ardoisees=6, n_cassees=12, n_incertaines=6,
               modele_version="test-0.1")


def nouveau_lot(client, **kw):
    r = client.post("/api/lots", json={"origine": "Gagnoa", "cooperative": "COOP-T", "humidite_pct": 7.4,
                                       "source": "demo", **kw})
    assert r.status_code == 201, r.text
    return r.json()


def test_code_lot_incremente(client):
    a = nouveau_lot(client, date_reception="2027-02-10")
    b = nouveau_lot(client, date_reception="2027-02-10")
    assert a["code"] == "LOT-20270210-001" and b["code"] == "LOT-20270210-002"


def test_analyse_exige_cle_api(client):
    lot = nouveau_lot(client)
    assert client.post(f"/api/lots/{lot['code']}/analyses", json=ANALYSE).status_code == 401
    assert client.post(f"/api/lots/{lot['code']}/analyses", json=ANALYSE,
                       headers={"X-API-Key": "mauvaise"}).status_code == 401


def test_somme_incoherente_refusee(client):
    lot = nouveau_lot(client)
    bad = dict(ANALYSE, n_normales=100)
    assert client.post(f"/api/lots/{lot['code']}/analyses", json=bad, headers=HDR).status_code == 422


def test_flux_complet_et_validation(client):
    lot = nouveau_lot(client)
    r = client.post(f"/api/lots/{lot['code']}/analyses", json=ANALYSE, headers=HDR)
    assert r.status_code == 201
    a = r.json()
    assert a["grade_propose"] == "Grade I (proposé)" and a["statut"] == "auto"
    # correction humaine : plus de moisies -> hors grade I
    corr = dict(valideur="Awa", decision="corrige", n_normales=250, n_moisies=20, n_ardoisees=6,
                n_cassees=18, n_incertaines=6, commentaire="moisissure sous-estimee")
    v = client.post(f"/api/analyses/{a['id']}/validation", json=corr)
    assert v.status_code == 201 and v.json()["grade_final"].startswith("Hors Grade I")
    d = client.get(f"/api/lots/{lot['code']}").json()
    assert d["statut"] == "valide" and d["grade"].startswith("Hors Grade I")
    assert [e["type"] for e in d["evenements"]][:2] == ["validation", "analyse_recue"]


def test_validation_corrigee_somme_invalide(client):
    lot = nouveau_lot(client)
    a = client.post(f"/api/lots/{lot['code']}/analyses", json=ANALYSE, headers=HDR).json()
    bad = dict(valideur="Awa", decision="corrige", n_normales=1, n_moisies=1, n_ardoisees=1, n_cassees=1)
    assert client.post(f"/api/analyses/{a['id']}/validation", json=bad).status_code == 422


def test_image_qr_pdf_stats(client):
    lot = nouveau_lot(client)
    a = client.post(f"/api/lots/{lot['code']}/analyses", json=ANALYSE, headers=HDR).json()
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), "brown").save(buf, "PNG")
    r = client.post(f"/api/analyses/{a['id']}/image", headers=HDR,
                    files={"fichier": ("x.png", buf.getvalue(), "image/png")})
    assert r.status_code == 200 and client.get(r.json()["image_url"]).status_code == 200
    bad = client.post(f"/api/analyses/{a['id']}/image", headers=HDR,
                      files={"fichier": ("x.png", b"pas une image", "image/png")})
    assert bad.status_code == 422
    assert client.get(f"/api/lots/{lot['code']}/qr.png").content[:4] == b"\x89PNG"
    pdf = client.get(f"/api/lots/{lot['code']}/report.pdf")
    assert pdf.content[:4] == b"%PDF"
    s = client.get("/api/stats").json()
    assert s["total_lots"] >= 1 and s["total_analyses"] >= 1 and s["lots_demo"] >= 1


def test_lot_inconnu_404(client):
    assert client.get("/api/lots/LOT-INCONNU").status_code == 404
