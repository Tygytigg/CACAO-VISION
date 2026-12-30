"""Rapport PDF d'un lot (avec QR code)."""
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import BASE_URL
from .qrutil import qr_png_bytes


def build_report(lot, last, validation) -> bytes:
    """lot: modele Lot ; last: Analyse la plus recente (ou None) ; validation: derniere Validation (ou None)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title=f"Rapport {lot.code}")
    ss = getSampleStyleSheet()
    el = [Paragraph("CACAO-VISION — Rapport de lot", ss["Title"])]
    if lot.source == "demo":
        el.append(Paragraph("<font color='#B3261E'><b>DONNÉES DE DÉMONSTRATION — non réelles</b></font>", ss["Normal"]))
    el.append(Spacer(1, 4 * mm))
    qr = Image(io.BytesIO(qr_png_bytes(f"{BASE_URL}/#/lot/{lot.code}")), 32 * mm, 32 * mm)
    info = [[Paragraph(f"<b>Lot</b> : {lot.code}", ss["Normal"])],
            [Paragraph(f"<b>Origine</b> : {lot.origine}", ss["Normal"])],
            [Paragraph(f"<b>Coopérative</b> : {lot.cooperative or '—'}", ss["Normal"])],
            [Paragraph(f"<b>Réception</b> : {lot.date_reception}", ss["Normal"])],
            [Paragraph(f"<b>Poids</b> : {lot.poids_kg if lot.poids_kg is not None else '—'} kg &nbsp; "
                       f"<b>Humidité</b> : {lot.humidite_pct if lot.humidite_pct is not None else '—'} %", ss["Normal"])]]
    head = Table([[Table(info), qr]], colWidths=[130 * mm, 40 * mm])
    el += [head, Spacer(1, 6 * mm)]
    if last is None:
        el.append(Paragraph("Aucune analyse enregistrée pour ce lot.", ss["Normal"]))
    else:
        n = last.n_feves
        pc = lambda v: f"{100 * v / n:.1f} %"
        rows = [["Classe", "Fèves", "Part"],
                ["Normales", last.n_normales, pc(last.n_normales)],
                ["Moisies", last.n_moisies, pc(last.n_moisies)],
                ["Ardoisées", last.n_ardoisees, pc(last.n_ardoisees)],
                ["Cassées", last.n_cassees, pc(last.n_cassees)],
                ["Incertaines", last.n_incertaines, pc(last.n_incertaines)],
                ["Total échantillon", n, "100 %"]]
        t = Table(rows, colWidths=[70 * mm, 40 * mm, 40 * mm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3B2A20")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                               ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]))
        el += [Paragraph(f"Analyse n°{last.id} — {last.created_at:%Y-%m-%d %H:%M} — {last.station_id} "
                         f"(modèle : {last.modele_version or 'n/c'})", ss["Heading3"]), t, Spacer(1, 4 * mm)]
        el.append(Paragraph(f"<b>Grade proposé par le système</b> : {last.grade_propose}", ss["Normal"]))
        if last.raisons:
            el.append(Paragraph("Points d'attention : " + " ; ".join(last.raisons.split(" | ")), ss["Normal"]))
        if validation:
            el += [Spacer(1, 3 * mm),
                   Paragraph(f"<b>Décision humaine</b> : {validation.decision} par {validation.valideur} "
                             f"le {validation.created_at:%Y-%m-%d %H:%M} — grade final : "
                             f"<b>{validation.grade_final}</b>", ss["Normal"])]
            if validation.commentaire:
                el.append(Paragraph(f"Commentaire : {validation.commentaire}", ss["Normal"]))
        else:
            el.append(Paragraph("<i>Non encore validé par un opérateur.</i>", ss["Normal"]))
    el += [Spacer(1, 8 * mm),
           Paragraph("<font size=8 color='#666666'>Le grade est une proposition d'aide à la décision ; "
                     "la décision finale appartient à l'opérateur. Seuils à confirmer (guide ARS 1000).</font>",
                     ss["Normal"])]
    doc.build(el)
    return buf.getvalue()
