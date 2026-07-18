"""Tests du suivi : sessions, adherence, abandon, eligibilite (Scenario 2)."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.core.constants import EventType, ValidationStatus
from apps.governance.models import MatchingConfig
from apps.mentorship.models import Session, SkillValidationRequest
from apps.mentorship.services.tracking import (
    certification_eligibility,
    compute_adherence,
    detect_abandon,
    record_session,
)


@pytest.mark.django_db
def test_record_session_met_a_jour_les_heures(mentorship, master_user):
    record_session(mentorship, date=date.today(), hours=Decimal("10"), user=master_user)
    record_session(mentorship, date=date.today(), hours=Decimal("5"), user=master_user)
    mentorship.refresh_from_db()
    assert mentorship.total_hours == Decimal("15.0")


@pytest.mark.django_db
def test_session_figee_apres_7_jours(mentorship, master_user):
    s = record_session(mentorship, date=date.today(), hours=Decimal("3"), user=master_user)
    # Force une creation ancienne (> 7 jours).
    Session.objects.filter(pk=s.pk).update(
        created_at=date.today() - timedelta(days=10)
    )
    s.refresh_from_db()
    assert s.is_locked
    s.notes = "modif tardive"
    with pytest.raises(Exception):
        s.save()


@pytest.mark.django_db
def test_adherence_calculee(mentorship, master_user):
    config = MatchingConfig.load()
    config.expected_sessions_per_month = 4
    config.save()
    for d in (2, 8, 15):
        record_session(mentorship, date=date.today() - timedelta(days=d),
                       hours=Decimal("2"), user=master_user)
    adh = compute_adherence(mentorship)
    assert adh["effective"] == 3
    assert adh["expected"] == 4
    assert adh["percent"] == 75.0


@pytest.mark.django_db
def test_detection_abandon_cree_relance(mentorship, master_user):
    record_session(mentorship, date=date.today() - timedelta(days=40),
                   hours=Decimal("2"), user=master_user)
    flagged = detect_abandon()
    assert mentorship in flagged
    assert mentorship.events.filter(event_type=EventType.INCIDENT).exists()
    # Idempotence : pas de nouvelle relance au second passage.
    assert detect_abandon() == []


@pytest.mark.django_db
def test_eligibilite_certification(mentorship, master_user, coordinator):
    elig = certification_eligibility(mentorship)
    assert not elig["eligible"]  # 0 h, 0 competence

    record_session(mentorship, date=date.today(), hours=Decimal("100"), user=master_user)
    for i in range(3):
        from apps.catalog.models import Skill
        from apps.core.constants import SkillLevel
        sk = Skill.objects.create(name=f"S{i}", craft=mentorship.craft, level=SkillLevel.DEBUTANT)
        SkillValidationRequest.objects.create(
            mentorship=mentorship, skill=sk, requested_by=mentorship.apprentice.user,
            validated_by=coordinator, status=ValidationStatus.APPROUVEE,
        )
    mentorship.refresh_from_db()
    elig = certification_eligibility(mentorship)
    assert elig["eligible"]
