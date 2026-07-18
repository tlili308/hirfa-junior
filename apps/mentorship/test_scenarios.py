"""
Tests d'integration end-to-end des 2 scenarios, via le client web (Django
Templates). Verifient le parcours complet exigible depuis l'UI.
"""

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.core.constants import MentorshipState, ValidationStatus
from apps.mentorship.models import Mentorship, MentorshipRequest, SkillValidationRequest


@pytest.mark.django_db
def test_scenario1_intake_a_activation(client, apprentice, master, craft,
                                       coordinator, apprentice_user, master_user):
    # 1. L'apprenti cree une demande (intake) -> recommandations generees.
    client.force_login(apprentice_user)
    resp = client.post(reverse("mentorship:request_create"), {
        "craft": craft.id, "region": apprentice.region, "availability": "week-ends",
    })
    assert resp.status_code == 302
    req = MentorshipRequest.objects.get()
    assert req.recommendations.count() == 1

    # 2. Le coordinateur consulte les recommandations explicables.
    client.force_login(coordinator)
    detail = client.get(reverse("mentorship:request_detail", args=[req.id]))
    assert detail.status_code == 200
    assert b"RECOMMANDATIONS" in detail.content

    # 3. Le coordinateur retient un maitre -> mentorat cree en EN_REVUE.
    resp = client.post(reverse("mentorship:request_choose_master", args=[req.id, master.id]))
    m = Mentorship.objects.get()
    assert m.state == MentorshipState.EN_REVUE

    # 4. Le maitre accepte -> ACTIVE.
    client.force_login(master_user)
    client.post(reverse("mentorship:master_decision", args=[m.id]), {"decision": "accept"})
    m.refresh_from_db()
    assert m.state == MentorshipState.ACTIVE

    # 5. Convention PDF telechargeable.
    pdf = client.get(reverse("mentorship:convention_pdf", args=[m.id]))
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_scenario2_suivi_jusqu_certification(client, mentorship, skills,
                                             master_user, apprentice_user, coordinator):
    m = mentorship  # deja ACTIVE

    # 1. Le maitre enregistre une session (100 h pour le seuil).
    client.force_login(master_user)
    client.post(reverse("mentorship:session_create", args=[m.id]), {
        "date": date.today().isoformat(), "hours": "100",
        "skills_worked": [skills[0].id], "notes": "session longue",
    })
    m.refresh_from_db()
    assert m.total_hours == Decimal("100.0")

    # 2. L'apprenti demande la validation de 3 competences.
    client.force_login(apprentice_user)
    for sk in skills[:3]:
        client.post(reverse("mentorship:skill_validation_request", args=[m.id, sk.id]))
    assert m.skill_validations.count() == 3

    # 3. Le maitre approuve les 3 validations.
    client.force_login(master_user)
    for val in SkillValidationRequest.objects.all():
        client.post(reverse("mentorship:skill_validation_decide", args=[val.id]),
                    {"decision": "approve"})
    assert m.validated_skills_count() == 3

    # 4. Le coordinateur cloture puis certifie (criteres remplis).
    client.force_login(coordinator)
    client.post(reverse("mentorship:transition", args=[m.id]),
                {"target": MentorshipState.CLOTUREE})
    client.post(reverse("mentorship:transition", args=[m.id]),
                {"target": MentorshipState.CERTIFIEE})
    m.refresh_from_db()
    assert m.state == MentorshipState.CERTIFIEE


@pytest.mark.django_db
def test_scenario2_certification_bloquee_sans_criteres(client, mentorship, coordinator):
    """Certification refusee (0 h, 0 competence) : reste CLOTUREE."""
    client.force_login(coordinator)
    client.post(reverse("mentorship:transition", args=[mentorship.id]),
                {"target": MentorshipState.CLOTUREE})
    client.post(reverse("mentorship:transition", args=[mentorship.id]),
                {"target": MentorshipState.CERTIFIEE})
    mentorship.refresh_from_db()
    assert mentorship.state == MentorshipState.CLOTUREE
