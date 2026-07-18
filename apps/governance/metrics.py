"""
Metriques d'evaluation du projet (PDF section 10), calculees en live depuis la
base et le systeme de fichiers. Chaque metrique expose une valeur + un detail.
"""

from django.conf import settings

from apps.core.constants import AuditResult, MentorshipState, ValidationStatus
from apps.core.models import AuditLog
from apps.governance.kpis import permission_coverage
from apps.mentorship.models import (
    Mentorship,
    MentorshipEvent,
    SkillValidationRequest,
)
from apps.mentorship.services.tracking import RELANCE_MARKER, last_activity_date


def _pct(num, den):
    return round(100 * num / den, 1) if den else 0.0


def workflow_completion_rate():
    total = Mentorship.objects.count()
    done = Mentorship.objects.filter(state=MentorshipState.CERTIFIEE).count()
    return {"key": "workflow_completion", "label": "Workflow completion rate",
            "value": _pct(done, total), "unit": "%",
            "detail": f"{done} certifie(s) / {total} parcours"}


def data_validation_pass_rate():
    approved = SkillValidationRequest.objects.filter(status=ValidationStatus.APPROUVEE).count()
    rejected = SkillValidationRequest.objects.filter(status=ValidationStatus.REJETEE).count()
    return {"key": "data_validation", "label": "Data validation pass rate",
            "value": _pct(approved, approved + rejected), "unit": "%",
            "detail": f"{approved} acceptee(s) / {rejected} rejetee(s)"}


def alert_precision_proxy():
    """
    Proxy de precision des alertes d'abandon : parmi les mentorats ayant recu une
    relance auto, proportion qui sont REELLEMENT encore inactifs (vrai positif).
    """
    from apps.governance.models import MatchingConfig
    threshold = MatchingConfig.load().abandon_threshold_days
    from django.utils import timezone
    today = timezone.now().date()

    flagged_ids = list(
        MentorshipEvent.objects.filter(
            event_type="INCIDENT", content__startswith=RELANCE_MARKER
        ).values_list("mentorship_id", flat=True).distinct()
    )
    if not flagged_ids:
        return {"key": "alert_precision", "label": "Alert precision (proxy)",
                "value": None, "unit": "%", "detail": "aucune alerte emise"}
    true_pos = 0
    for m in Mentorship.objects.filter(id__in=flagged_ids):
        if (today - last_activity_date(m)).days > threshold:
            true_pos += 1
    return {"key": "alert_precision", "label": "Alert precision (proxy)",
            "value": _pct(true_pos, len(flagged_ids)), "unit": "%",
            "detail": f"{true_pos} vrai(s) positif(s) / {len(flagged_ids)} alerte(s)"}


def recovery_effectiveness():
    """
    % des echecs (refus controles) qui sont BIEN geres = journalises ET explicites
    (raison non vide). Mesure la qualite du failure-handling.
    """
    blocked = AuditLog.objects.filter(result=AuditResult.BLOCKED)
    total = blocked.count()
    explained = blocked.exclude(reason="").count()
    return {"key": "recovery", "label": "Recovery effectiveness",
            "value": _pct(explained, total) if total else 100.0, "unit": "%",
            "detail": f"{explained} refus explicites / {total} refus"}


def security_checks_coverage():
    cov = permission_coverage()
    return {"key": "security_coverage", "label": "Security checks coverage",
            "value": cov["value"], "unit": "%",
            "detail": f"{cov['tested']}/{cov['total']} combinaisons role x action"}


def reproducibility_score():
    """Checklist auto-verifiee de reproductibilite (presence des artefacts cles)."""
    base = settings.BASE_DIR
    checks = {
        "requirements.txt": (base / "requirements.txt").exists(),
        "fixtures/demo.json": (base / "fixtures" / "demo.json").exists(),
        "README.md": (base / "README.md").exists(),
        "pytest.ini": (base / "pytest.ini").exists(),
        "docs/performance.md": (base / "docs" / "performance.md").exists(),
        "permission_coverage.json": (base / "permission_coverage.json").exists(),
        ".env.example": (base / ".env.example").exists(),
    }
    passed = sum(1 for ok in checks.values() if ok)
    return {"key": "reproducibility", "label": "Reproducibility score",
            "value": _pct(passed, len(checks)), "unit": "%",
            "detail": f"{passed}/{len(checks)} elements presents",
            "checks": checks}


def all_metrics():
    return [
        workflow_completion_rate(),
        data_validation_pass_rate(),
        alert_precision_proxy(),
        recovery_effectiveness(),
        security_checks_coverage(),
        reproducibility_score(),
    ]
