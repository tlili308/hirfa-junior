"""
Tests des decisions de workflow et des CAS D'ECHEC INJECTES.

Tous les refus doivent etre PROPRES (RuleViolation, pas de crash) et JOURNALISES
(AuditLog avec resultat BLOCKED).
"""

import pytest

from apps.core.constants import AuditResult, MentorshipState, Role, ValidationStatus
from apps.core.exceptions import RuleViolation
from apps.core.models import AuditLog
from apps.mentorship.services import decisions
from apps.mentorship.models import (
    Mentorship,
    MentorshipRequest,
    SkillValidationRequest,
)
from apps.skills.models import Apprentice, Master


def _blocked_count():
    return AuditLog.objects.filter(result=AuditResult.BLOCKED).count()


@pytest.fixture
def request_obj(db, apprentice, craft):
    return MentorshipRequest.objects.create(
        apprentice=apprentice, craft=craft, region=apprentice.region
    )


# ---------------------- chemins nominaux ---------------------- #
@pytest.mark.django_db
def test_creation_mentorat_par_coordinateur(request_obj, master, coordinator):
    m = decisions.create_mentorship_from_request(
        request_obj, master, actor=coordinator, chosen_rank=1
    )
    assert m.state == MentorshipState.EN_REVUE
    request_obj.refresh_from_db()
    assert request_obj.resulting_mentorship_id == m.id


@pytest.mark.django_db
def test_override_humain_exige_une_raison(request_obj, master, coordinator):
    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.create_mentorship_from_request(
            request_obj, master, actor=coordinator, reason="", chosen_rank=2
        )
    assert _blocked_count() == before + 1
    assert not Mentorship.objects.exists()


@pytest.mark.django_db
def test_override_humain_avec_raison_ok(request_obj, master, coordinator):
    m = decisions.create_mentorship_from_request(
        request_obj, master, actor=coordinator,
        reason="Meilleure compatibilite humaine", chosen_rank=3,
    )
    request_obj.refresh_from_db()
    assert request_obj.decision_is_override is True
    assert request_obj.decision_reason
    assert m.state == MentorshipState.EN_REVUE


@pytest.mark.django_db
def test_validation_reco1_sans_raison_ok(request_obj, master, coordinator):
    decisions.create_mentorship_from_request(
        request_obj, master, actor=coordinator, chosen_rank=1
    )
    request_obj.refresh_from_db()
    assert request_obj.decision_is_override is False


@pytest.mark.django_db
def test_master_decision_accept_active(request_obj, master, coordinator, master_user):
    m = decisions.create_mentorship_from_request(
        request_obj, master, actor=coordinator, chosen_rank=1
    )
    decisions.master_decision(m, accept=True, actor=master_user)
    m.refresh_from_db()
    assert m.state == MentorshipState.ACTIVE


@pytest.mark.django_db
def test_validation_competence_cree_acquisition(mentorship, skills, apprentice_user, master_user):
    val = decisions.request_skill_validation(mentorship, skills[0], actor=apprentice_user)
    decisions.decide_skill_validation(val, approve=True, actor=master_user)
    val.refresh_from_db()
    assert val.status == ValidationStatus.APPROUVEE
    assert mentorship.apprentice.acquisitions.filter(skill=skills[0]).exists()


# ---------------------- CAS D'ECHEC S1 ---------------------- #
@pytest.mark.django_db
def test_echec_creation_par_non_coordinateur(request_obj, master, apprentice_user):
    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.create_mentorship_from_request(request_obj, master, actor=apprentice_user)
    assert _blocked_count() == before + 1


@pytest.mark.django_db
def test_echec_auto_mentorat(craft, coordinator):
    """Un apprenti qui serait aussi maitre ne peut pas se mentorer lui-meme."""
    from apps.accounts.models import CustomUser
    from apps.core.constants import TunisianRegion

    # Meme utilisateur porte un profil apprenti ET un profil maitre.
    user = CustomUser.objects.create_user(
        username="dual", password="pw", role=Role.APPRENTI,
        region=TunisianRegion.NABEUL,
    )
    appr = Apprentice.objects.create(user=user, region=TunisianRegion.NABEUL)
    master = Master.objects.create(user=user, region=TunisianRegion.NABEUL, available_slots=1)
    master.crafts.set([craft])
    req = MentorshipRequest.objects.create(apprentice=appr, craft=craft, region=appr.region)

    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.create_mentorship_from_request(req, master, actor=coordinator)
    assert _blocked_count() == before + 1
    assert not Mentorship.objects.exists()


# ---------------------- CAS D'ECHEC S2 ---------------------- #
@pytest.mark.django_db
def test_echec_apprenti_valide_ses_propres_competences(mentorship, skills, apprentice_user):
    val = decisions.request_skill_validation(mentorship, skills[0], actor=apprentice_user)
    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.decide_skill_validation(val, approve=True, actor=apprentice_user)
    assert _blocked_count() == before + 1
    val.refresh_from_db()
    assert val.status == ValidationStatus.EN_ATTENTE


@pytest.mark.django_db
def test_echec_demande_validation_par_non_apprenti(mentorship, skills, master_user):
    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.request_skill_validation(mentorship, skills[0], actor=master_user)
    assert _blocked_count() == before + 1


@pytest.mark.django_db
def test_echec_decision_maitre_par_etranger(request_obj, master, coordinator):
    from apps.accounts.models import CustomUser

    m = decisions.create_mentorship_from_request(
        request_obj, master, actor=coordinator, chosen_rank=1
    )
    intrus = CustomUser.objects.create_user(
        username="intrus", password="pw", role=Role.MAITRE_ARTISAN
    )
    before = _blocked_count()
    with pytest.raises(RuleViolation):
        decisions.master_decision(m, accept=True, actor=intrus)
    assert _blocked_count() == before + 1
