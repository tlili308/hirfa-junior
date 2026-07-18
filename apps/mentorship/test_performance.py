"""
Tests de non-regression des requetes ORM (Track A).

Verrouillent le caractere CONSTANT (non N+1) du nombre de requetes quand le
volume de donnees augmente. Voir docs/performance.md.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import CustomUser
from apps.core.constants import MentorshipState, Role, TunisianRegion
from apps.mentorship.models import Mentorship, MentorshipRequest
from apps.mentorship.services.lifecycle import transition
from apps.mentorship.services.matching import compute_recommendations
from apps.skills.models import Apprentice, Master


def _make_master(craft, i):
    u = CustomUser.objects.create_user(
        username=f"perf_m{i}", password="pw", role=Role.MAITRE_ARTISAN,
        region=TunisianRegion.NABEUL,
    )
    m = Master.objects.create(user=u, region=TunisianRegion.NABEUL, available_slots=2)
    m.crafts.set([craft])
    return m


@pytest.mark.django_db
def test_recommandation_cout_constant(django_assert_max_num_queries, apprentice, craft):
    # 8 maitres candidats : le cout doit rester borne (pas de N+1).
    for i in range(8):
        _make_master(craft, i)
    req = MentorshipRequest.objects.create(
        apprentice=apprentice, craft=craft, region=apprentice.region
    )
    from apps.governance.models import MatchingConfig
    MatchingConfig.load()  # cree la config hors du bloc mesure
    with django_assert_max_num_queries(6):
        compute_recommendations(req)


@pytest.mark.django_db
def test_liste_mentorats_cout_constant(django_assert_max_num_queries, client,
                                       coordinator, craft):
    # Cree 12 mentorats avec des couples apprenti/maitre distincts.
    for i in range(12):
        au = CustomUser.objects.create_user(
            username=f"perf_a{i}", password="pw", role=Role.APPRENTI,
            region=TunisianRegion.NABEUL,
            birth_date=date.today() - timedelta(days=18 * 365),
        )
        mu = CustomUser.objects.create_user(
            username=f"perf_mm{i}", password="pw", role=Role.MAITRE_ARTISAN,
        )
        appr = Apprentice.objects.create(user=au, region=TunisianRegion.NABEUL)
        mas = Master.objects.create(user=mu, region=TunisianRegion.NABEUL, available_slots=1)
        Mentorship.objects.create(apprentice=appr, master=mas, craft=craft)

    client.force_login(coordinator)
    # Borne constante malgre 12 mentorats (le naif ferait ~1 + 5*12 requetes).
    with django_assert_max_num_queries(10):
        resp = client.get("/mentorat/")
    assert resp.status_code == 200


@pytest.mark.django_db
def test_timeline_audit_optimisee(django_assert_max_num_queries, mentorship,
                                  client, coordinator):
    # Genere quelques entrees d'audit via des transitions.
    transition(mentorship, MentorshipState.SUSPENDUE, user=coordinator)
    transition(mentorship, MentorshipState.ACTIVE, user=coordinator)
    client.force_login(coordinator)
    # La vue detail reste bornee (audit/events/sessions precharges).
    with django_assert_max_num_queries(18):
        resp = client.get(f"/mentorat/{mentorship.id}/")
    assert resp.status_code == 200
