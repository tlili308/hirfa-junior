"""
Import CSV de competences (Scenario 1, validation de donnees).

Schema attendu (en-tete obligatoire) :
    craft,name,level,prerequisites
- craft        : nom EXACT d'un metier existant
- name         : nom de la competence
- level        : DEBUTANT | INTERMEDIAIRE | AVANCE
- prerequisites : optionnel, noms separes par « ; » (competences du meme metier)

Retour : un rapport structure (lignes acceptees / rejetees + raisons). En cas de
schema invalide, l'import est REFUSE sans rien creer (CAS D'ECHEC injecte).
"""

import csv
import io

from django.db import transaction

from apps.catalog.models import Craft, Skill
from apps.core.constants import SkillLevel

REQUIRED_COLUMNS = {"craft", "name", "level"}
VALID_LEVELS = {choice.value for choice in SkillLevel}


def _read_rows(file_or_text):
    """Normalise l'entree (fichier binaire/texte ou chaine) en DictReader."""
    if hasattr(file_or_text, "read"):
        raw = file_or_text.read()
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8-sig")
    else:
        raw = file_or_text
    return csv.DictReader(io.StringIO(raw))


def import_skills_csv(file_or_text):
    """
    Importe des competences depuis un CSV et retourne un rapport :

    {
      ok, schema_error, total, created, rejected: [{line, data, errors}]
    }
    """
    report = {"ok": False, "schema_error": None, "total": 0, "created": 0,
              "rejected": []}

    reader = _read_rows(file_or_text)
    header = set(reader.fieldnames or [])

    # Validation du schema : colonnes obligatoires presentes ?
    missing = REQUIRED_COLUMNS - header
    if missing:
        report["schema_error"] = (
            "Schema invalide : colonnes manquantes " + ", ".join(sorted(missing))
            + f". En-tete attendu : {', '.join(sorted(REQUIRED_COLUMNS))}, prerequisites."
        )
        return report

    # ligne 1 = en-tete ; les donnees commencent ligne 2.
    for offset, row in enumerate(reader, start=2):
        report["total"] += 1
        errors = []

        craft_name = (row.get("craft") or "").strip()
        skill_name = (row.get("name") or "").strip()
        level = (row.get("level") or "").strip().upper()

        craft = None
        if not craft_name:
            errors.append("metier (craft) vide")
        else:
            craft = Craft.objects.filter(name=craft_name).first()
            if craft is None:
                errors.append(f"metier inconnu : « {craft_name} »")

        if not skill_name:
            errors.append("nom de competence vide")

        if level not in VALID_LEVELS:
            errors.append(
                f"niveau invalide : « {level or '(vide)'} » "
                f"(attendu : {', '.join(sorted(VALID_LEVELS))})"
            )

        if errors:
            report["rejected"].append({"line": offset, "data": row, "errors": errors})
            continue

        try:
            with transaction.atomic():
                skill, _ = Skill.objects.get_or_create(
                    craft=craft, name=skill_name, defaults={"level": level}
                )
                prereq_raw = (row.get("prerequisites") or "").strip()
                if prereq_raw:
                    prereq_objs = []
                    for pname in [p.strip() for p in prereq_raw.split(";") if p.strip()]:
                        pre = Skill.objects.filter(craft=craft, name=pname).first()
                        if pre is None:
                            raise ValueError(f"prerequis inconnu : « {pname} »")
                        prereq_objs.append(pre)
                    skill.prerequisites.set(prereq_objs)
                report["created"] += 1
        except Exception as exc:  # cycle, prerequis inconnu, etc.
            report["rejected"].append(
                {"line": offset, "data": row, "errors": [str(exc)]}
            )

    report["ok"] = report["created"] > 0 and not report["schema_error"]
    return report
