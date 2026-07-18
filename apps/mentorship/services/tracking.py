"""
Suivi d'apprentissage (Scenario 2) : sessions, adherence, detection d'abandon,
eligibilite a la certification.
"""

from datetime import timedelta

from django.utils import timezone

from apps.core.constants import AuditResult, EventType
from apps.core.services import log_action
from apps.governance.models import MatchingConfig
from apps.mentorship.models import Mentorship, MentorshipEvent, Session

RELANCE_MARKER = "[RELANCE AUTO]"


def record_session(mentorship, *, date, hours, skills=None, notes="", user=None):
    """
    Enregistre une session et met a jour les heures cumulees du mentorat.

    Retourne la Session creee. Journalise l'action.
    """
    session = Session.objects.create(
        mentorship=mentorship, date=date, hours=hours, notes=notes, created_by=user
    )
    if skills:
        session.skills_worked.set(skills)
    mentorship.recompute_hours()
    mentorship.save(update_fields=["total_hours", "updated_at"])
    log_action(
        user=user,
        action="SESSION_RECORDED",
        target=mentorship,
        reason=f"Session {date} ({hours} h)",
    )
    return session


def compute_adherence(mentorship, *, as_of=None, window_days=30):
    """
    Adherence sur une fenetre glissante : sessions effectives vs attendues.

    Retourne un dict : effective, expected, ratio (0-1), percent (0-100).
    """
    as_of = as_of or timezone.now().date()
    since = as_of - timedelta(days=window_days)
    effective = mentorship.sessions.filter(date__gte=since, date__lte=as_of).count()

    config = MatchingConfig.load()
    # Attendu proratise a la fenetre (config = sessions / mois ~ 30 j).
    expected = max(1, round(config.expected_sessions_per_month * window_days / 30))
    ratio = min(1.0, effective / expected) if expected else 0.0
    return {
        "effective": effective,
        "expected": expected,
        "ratio": round(ratio, 2),
        "percent": round(ratio * 100, 1),
        "window_days": window_days,
    }


def last_activity_date(mentorship):
    """Date de la derniere session, ou date de debut/creation si aucune."""
    last = mentorship.sessions.order_by("-date").values_list("date", flat=True).first()
    if last:
        return last
    return mentorship.start_date or mentorship.created_at.date()


def detect_abandon(*, actor=None):
    """
    Detecte les mentorats ACTIFS sans session depuis > seuil (config) jours.

    Pour chaque cas : cree une alerte (MentorshipEvent INCIDENT = relance auto)
    et journalise (AuditLog). Idempotent : ne re-alerte pas tant qu'aucune
    nouvelle session n'a eu lieu depuis la derniere relance.

    Retourne la liste des mentorats nouvellement signales.
    """
    from apps.core.constants import MentorshipState

    config = MatchingConfig.load()
    today = timezone.now().date()
    cutoff_days = config.abandon_threshold_days
    flagged = []

    actives = Mentorship.objects.filter(state=MentorshipState.ACTIVE)
    for mentorship in actives:
        last = last_activity_date(mentorship)
        idle_days = (today - last).days
        if idle_days <= cutoff_days:
            continue

        # Idempotence : une relance posterieure a la derniere activite existe ?
        already = mentorship.events.filter(
            event_type=EventType.INCIDENT,
            content__startswith=RELANCE_MARKER,
            date__date__gte=last,
        ).exists()
        if already:
            continue

        MentorshipEvent.objects.create(
            mentorship=mentorship,
            event_type=EventType.INCIDENT,
            date=timezone.now(),
            content=(
                f"{RELANCE_MARKER} Abandon potentiel : {idle_days} jours sans "
                f"session (seuil {cutoff_days} j). Relance de l'apprenti et "
                f"alerte du coordinateur."
            ),
            created_by=actor,
        )
        log_action(
            user=actor,
            action="ABANDON_ALERT",
            target=mentorship,
            reason=f"{idle_days} j sans session (seuil {cutoff_days} j)",
            result=AuditResult.SUCCESS,
        )
        flagged.append(mentorship)

    return flagged


def certification_eligibility(mentorship):
    """
    Evalue l'eligibilite a la certification (sans transitionner).

    Retourne {eligible: bool, reasons: [str], hours, validated_skills,
    min_hours, min_skills}.
    """
    config = MatchingConfig.load()
    hours = mentorship.total_hours
    validated = mentorship.validated_skills_count()
    reasons = []
    if hours < config.min_hours_certification:
        reasons.append(
            f"Heures insuffisantes : {hours}/{config.min_hours_certification} h."
        )
    if validated < config.min_skills_certification:
        reasons.append(
            f"Competences validees insuffisantes : "
            f"{validated}/{config.min_skills_certification}."
        )
    return {
        "eligible": not reasons,
        "reasons": reasons,
        "hours": hours,
        "validated_skills": validated,
        "min_hours": config.min_hours_certification,
        "min_skills": config.min_skills_certification,
    }
