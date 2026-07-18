"""Tests de la machine a etats du mentorat."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import CustomUser
from apps.catalog.models import Craft
from apps.core.constants import AuditResult, MentorshipState, RiskLevel, Role, TunisianRegion
from apps.core.models import AuditLog
from apps.mentorship.models import Mentorship
from apps.mentorship.services import transition
from apps.mentorship.states import TransitionError
from apps.skills.models import Apprentice, Master


@pytest.fixture
def data(db):
    coord = CustomUser.objects.create_user(
        username="coord", password="x", role=Role.COORDINATEUR
    )
    appr_user = CustomUser.objects.create_user(
        username="app", password="x", role=Role.APPRENTI,
        birth_date=date.today() - timedelta(days=18 * 365),
    )
    master_user = CustomUser.objects.create_user(
        username="mas", password="x", role=Role.MAITRE_ARTISAN
    )
    craft = Craft.objects.create(
        name="Poterie", region=TunisianRegion.NABEUL, risk_level=RiskLevel.MOYEN
    )
    appr = Apprentice.objects.create(user=appr_user, region=TunisianRegion.NABEUL)
    master = Master.objects.create(user=master_user, region=TunisianRegion.NABEUL)
    m = Mentorship.objects.create(apprentice=appr, master=master, craft=craft)
    return {"coord": coord, "mentorship": m}


@pytest.mark.django_db
def test_parcours_nominal_jusqu_active(data):
    m, coord = data["mentorship"], data["coord"]
    transition(m, MentorshipState.EN_REVUE, user=coord)
    transition(m, MentorshipState.ACTIVE, user=coord)
    m.refresh_from_db()
    assert m.state == MentorshipState.ACTIVE
    assert m.start_date is not None  # effet de bord applique


@pytest.mark.django_db
def test_transition_interdite_leve_et_loggue(data):
    m, coord = data["mentorship"], data["coord"]
    with pytest.raises(TransitionError):
        transition(m, MentorshipState.ACTIVE, user=coord)  # DEMANDE -> ACTIVE interdit
    assert AuditLog.objects.filter(result=AuditResult.BLOCKED).exists()


@pytest.mark.django_db
def test_certification_bloquee_sous_100h(data):
    m, coord = data["mentorship"], data["coord"]
    m.total_hours = Decimal("50.0")
    m.save()
    transition(m, MentorshipState.EN_REVUE, user=coord)
    transition(m, MentorshipState.ACTIVE, user=coord)
    transition(m, MentorshipState.CLOTUREE, user=coord)
    with pytest.raises(TransitionError):
        transition(m, MentorshipState.CERTIFIEE, user=coord)


@pytest.mark.django_db
def test_certification_autorisee_au_dela_100h(data):
    from apps.catalog.models import Skill
    from apps.core.constants import SkillLevel, ValidationStatus
    from apps.mentorship.models import SkillValidationRequest

    m, coord = data["mentorship"], data["coord"]
    m.total_hours = Decimal("100.0")
    m.save()
    # Certification = heures ET >= 3 competences validees : on les cree.
    for i in range(3):
        sk = Skill.objects.create(name=f"C{i}", craft=m.craft, level=SkillLevel.DEBUTANT)
        SkillValidationRequest.objects.create(
            mentorship=m, skill=sk, requested_by=m.apprentice.user,
            validated_by=coord, status=ValidationStatus.APPROUVEE,
        )
    transition(m, MentorshipState.EN_REVUE, user=coord)
    transition(m, MentorshipState.ACTIVE, user=coord)
    transition(m, MentorshipState.CLOTUREE, user=coord)
    transition(m, MentorshipState.CERTIFIEE, user=coord)
    m.refresh_from_db()
    assert m.state == MentorshipState.CERTIFIEE


@pytest.mark.django_db
def test_evenement_immuable(data):
    from django.utils import timezone

    from apps.core.constants import EventType
    from apps.mentorship.models import MentorshipEvent

    ev = MentorshipEvent.objects.create(
        mentorship=data["mentorship"], event_type=EventType.SESSION,
        date=timezone.now(), content="contenu", created_by=data["coord"],
    )
    assert ev.verify_integrity()
    ev.content = "modifie"
    with pytest.raises(Exception):  # save bloque sur objet existant
        ev.save()
