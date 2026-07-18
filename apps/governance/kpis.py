"""
Calcul des 5 KPIs du dashboard, tous derives de la base (sauf la couverture des
tests de permissions, lue depuis un artefact ecrit par la suite de tests).
"""

import json

from django.conf import settings
from django.db.models import Count

from apps.core.constants import EventType, MentorshipState, ValidationStatus
from apps.mentorship.models import (
    Mentorship,
    MentorshipEvent,
    SkillValidationRequest,
)
from apps.mentorship.services.tracking import RELANCE_MARKER

PERMISSION_COVERAGE_FILE = settings.BASE_DIR / "permission_coverage.json"


def _rate(numerator, denominator):
    return round(100 * numerator / denominator, 1) if denominator else 0.0


def completion_rate():
    """Taux de completion : mentorats certifies / total."""
    total = Mentorship.objects.count()
    done = Mentorship.objects.filter(state=MentorshipState.CERTIFIEE).count()
    return {"value": _rate(done, total), "done": done, "total": total}


def data_validation_rate():
    """
    Taux de validation des donnees : demandes de validation de competence
    approuvees / (approuvees + rejetees).
    """
    approved = SkillValidationRequest.objects.filter(
        status=ValidationStatus.APPROUVEE
    ).count()
    rejected = SkillValidationRequest.objects.filter(
        status=ValidationStatus.REJETEE
    ).count()
    decided = approved + rejected
    return {"value": _rate(approved, decided), "accepted": approved, "rejected": rejected}


def active_by_region():
    """Nombre de mentorats actifs par region (de l'apprenti)."""
    rows = (
        Mentorship.objects.filter(state=MentorshipState.ACTIVE)
        .values("apprentice__region")
        .annotate(n=Count("id"))
        .order_by("-n")
    )
    return [
        {"region": r["apprentice__region"] or "—", "count": r["n"]} for r in rows
    ]


def abandon_rate():
    """
    Taux d'abandon detecte : mentorats actifs ayant recu une relance auto
    (incident) / total actifs.
    """
    actives = Mentorship.objects.filter(state=MentorshipState.ACTIVE).count()
    flagged_ids = (
        MentorshipEvent.objects.filter(
            event_type=EventType.INCIDENT, content__startswith=RELANCE_MARKER
        )
        .values_list("mentorship_id", flat=True)
        .distinct()
    )
    flagged = Mentorship.objects.filter(
        id__in=flagged_ids, state=MentorshipState.ACTIVE
    ).count()
    return {"value": _rate(flagged, actives), "flagged": flagged, "active": actives}


def permission_coverage():
    """
    Couverture des tests de permissions, lue depuis permission_coverage.json
    (ecrit par la suite de tests). Retourne value=None si l'artefact est absent.
    """
    try:
        data = json.loads(PERMISSION_COVERAGE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"value": None, "tested": 0, "total": 0}
    tested = data.get("tested", 0)
    total = data.get("total", 0)
    return {"value": _rate(tested, total), "tested": tested, "total": total}


def all_kpis():
    """Agrege les 5 KPIs pour le dashboard."""
    return {
        "completion": completion_rate(),
        "data_validation": data_validation_rate(),
        "active_by_region": active_by_region(),
        "abandon": abandon_rate(),
        "permission_coverage": permission_coverage(),
    }


def dashboard_charts():
    """
    Donnees pretes a tracer (Chart.js) : labels + valeurs, calculees en base.
    Retourne un dict serialisable JSON.
    """
    # 1. Repartition des mentorats par etat.
    state_counts = {
        row["state"]: row["n"]
        for row in Mentorship.objects.values("state").annotate(n=Count("id"))
    }
    by_state = {
        "labels": [label for _v, label in MentorshipState.choices],
        "values": [state_counts.get(val, 0) for val, _label in MentorshipState.choices],
    }

    # 2. Mentorats actifs par region.
    regions = active_by_region()
    by_region = {
        "labels": [r["region"] for r in regions],
        "values": [r["count"] for r in regions],
    }

    # 3. Validation des competences (acceptees / rejetees / en attente).
    vstatus = {
        row["status"]: row["n"]
        for row in SkillValidationRequest.objects.values("status").annotate(n=Count("id"))
    }
    validation = {
        "labels": ["Approuvees", "Rejetees", "En attente"],
        "values": [
            vstatus.get(ValidationStatus.APPROUVEE, 0),
            vstatus.get(ValidationStatus.REJETEE, 0),
            vstatus.get(ValidationStatus.EN_ATTENTE, 0),
        ],
    }

    # 4. Mentorats par niveau de risque du metier.
    risk_rows = (
        Mentorship.objects.values("craft__risk_level")
        .annotate(n=Count("id")).order_by("craft__risk_level")
    )
    by_risk = {
        "labels": [r["craft__risk_level"] or "—" for r in risk_rows],
        "values": [r["n"] for r in risk_rows],
    }

    return {
        "by_state": by_state,
        "by_region": by_region,
        "validation": validation,
        "by_risk": by_risk,
    }
