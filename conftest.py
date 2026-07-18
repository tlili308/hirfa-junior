"""
Fixtures pytest partagees (utilisateurs des 3 roles, profils, mentorat type).

Disponibles dans tous les tests du projet.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.accounts.models import CustomUser
from apps.catalog.models import Craft, Skill
from apps.core.constants import MentorshipState, RiskLevel, Role, SkillLevel, TunisianRegion
from apps.mentorship.models import Mentorship
from apps.mentorship.services import transition
from apps.skills.models import Apprentice, Master


@pytest.fixture
def coordinator(db):
    return CustomUser.objects.create_user(
        username="coord", password="pw", role=Role.COORDINATEUR,
        region=TunisianRegion.TUNIS, is_staff=True, is_superuser=True,
    )


@pytest.fixture
def master_user(db):
    return CustomUser.objects.create_user(
        username="master", password="pw", role=Role.MAITRE_ARTISAN,
        region=TunisianRegion.NABEUL,
    )


@pytest.fixture
def apprentice_user(db):
    return CustomUser.objects.create_user(
        username="appr", password="pw", role=Role.APPRENTI,
        region=TunisianRegion.NABEUL,
        birth_date=date.today() - timedelta(days=18 * 365),
    )


@pytest.fixture
def craft(db):
    return Craft.objects.create(
        name="Poterie", region=TunisianRegion.NABEUL, risk_level=RiskLevel.MOYEN
    )


@pytest.fixture
def skills(db, craft):
    return [
        Skill.objects.create(name=f"Competence {i}", craft=craft, level=SkillLevel.DEBUTANT)
        for i in range(1, 6)
    ]


@pytest.fixture
def master(db, master_user, craft):
    m = Master.objects.create(
        user=master_user, region=TunisianRegion.NABEUL,
        available_slots=2, years_experience=10,
    )
    m.crafts.set([craft])
    return m


@pytest.fixture
def apprentice(db, apprentice_user):
    return Apprentice.objects.create(
        user=apprentice_user, region=TunisianRegion.NABEUL
    )


@pytest.fixture
def mentorship(db, apprentice, master, craft, coordinator):
    """Mentorat amene a l'etat ACTIVE."""
    m = Mentorship.objects.create(apprentice=apprentice, master=master, craft=craft)
    transition(m, MentorshipState.EN_REVUE, user=coordinator)
    transition(m, MentorshipState.ACTIVE, user=coordinator)
    return m


@pytest.fixture
def client_logged(client):
    """Fabrique un client connecte pour un utilisateur donne."""
    def _login(user):
        client.force_login(user)
        return client
    return _login
