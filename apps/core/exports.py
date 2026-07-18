"""
Exports : CSV (mentorats, audit) et PDF (convention de mentorat, ReportLab).

Les fonctions retournent directement une HttpResponse telechargeable, pretes a
etre branchees sur une vue.
"""

import csv

from django.http import HttpResponse
from django.utils import timezone


def _csv_response(filename, header, rows):
    """Construit une reponse HTTP CSV (UTF-8 BOM pour Excel)."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")  # BOM => accents corrects dans Excel
    writer = csv.writer(response, delimiter=";")
    writer.writerow(header)
    writer.writerows(rows)
    return response


def mentorships_csv_response(queryset):
    """Export CSV d'un queryset de mentorats (vue filtree)."""
    header = ["ID", "Apprenti", "Maitre", "Metier", "Etat", "Heures",
              "Debut", "Fin", "Region apprenti"]
    rows = [
        [
            m.id,
            m.apprentice.user.get_full_name() or m.apprentice.user.username,
            m.master.user.get_full_name() or m.master.user.username,
            m.craft.name,
            m.get_state_display(),
            m.total_hours,
            m.start_date or "",
            m.end_date or "",
            m.apprentice.get_region_display(),
        ]
        for m in queryset
    ]
    return _csv_response("mentorats.csv", header, rows)


def audit_csv_response(queryset):
    """Export CSV du journal d'audit (vue filtree)."""
    header = ["Horodatage", "Auteur", "Role", "Action", "Resultat", "Raison"]
    rows = [
        [
            log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            (log.user.username if log.user else "systeme"),
            (log.user.get_role_display() if log.user else ""),
            log.action,
            log.get_result_display(),
            log.reason,
        ]
        for log in queryset
    ]
    return _csv_response("audit.csv", header, rows)


def convention_pdf_bytes(mentorship) -> bytes:
    """
    Genere la convention de mentorat en PDF (ReportLab) et retourne les OCTETS.

    Fonction pure (pas de HttpResponse) : reutilisable par l'export synchrone
    (vue) comme par la tache asynchrone (thread).
    """
    import io

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="Convention de mentorat")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Hirfa Junior", styles["Title"]))
    story.append(Paragraph("Convention de mentorat artisanal", styles["Heading2"]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        f"Document genere le {timezone.now():%d/%m/%Y a %H:%M} "
        f"(reference mentorat n° {mentorship.id}).",
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.6 * cm))

    apprentice = mentorship.apprentice
    master = mentorship.master
    data = [
        ["Apprenti", apprentice.user.get_full_name() or apprentice.user.username],
        ["Region de l'apprenti", apprentice.get_region_display()],
        ["Maitre artisan", master.user.get_full_name() or master.user.username],
        ["Region du maitre", master.get_region_display()],
        ["Metier", mentorship.craft.name],
        ["Niveau de risque du metier", mentorship.craft.get_risk_level_display()],
        ["Etat du parcours", mentorship.get_state_display()],
        ["Heures cumulees", f"{mentorship.total_hours} h"],
        ["Date de debut", mentorship.start_date or "—"],
    ]
    table = Table(data, colWidths=[6 * cm, 9 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#8c5a2b")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 1 * cm))

    story.append(Paragraph(
        "Les parties s'engagent a respecter le cadre du programme Hirfa Junior : "
        "assiduite aux sessions, securite de l'apprenti et tracabilite des "
        "competences acquises. La certification est conditionnee a l'atteinte "
        "des seuils d'heures et de competences validees.",
        styles["Normal"],
    ))
    story.append(Spacer(1, 1.2 * cm))
    signatures = Table(
        [["Signature de l'apprenti", "Signature du maitre", "Signature du coordinateur"]],
        colWidths=[5 * cm, 5 * cm, 5 * cm],
    )
    signatures.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.5, colors.grey),
        ("TOPPADDING", (0, 0), (-1, 0), 18),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    story.append(signatures)

    doc.build(story)
    return buffer.getvalue()


def convention_pdf_response(mentorship):
    """Convention de mentorat en PDF, en telechargement (export synchrone)."""
    response = HttpResponse(
        convention_pdf_bytes(mentorship), content_type="application/pdf"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="convention_mentorat_{mentorship.id}.pdf"'
    )
    return response
