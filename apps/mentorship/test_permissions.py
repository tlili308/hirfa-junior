"""
Tests de permissions : chaque role x chaque action sensible (permise/interdite).

Ce module ECRIT l'artefact permission_coverage.json (combinaisons testees /
total) consomme par le KPI « couverture des tests de permissions » du dashboard.
"""

import json
from datetime import date, timedelta

import pytest

from apps.accounts.models import CustomUser
from apps.catalog.models import Craft, Skill
from apps.core.constants import (
    MentorshipState,
    RiskLevel,
    Role,
    SkillLevel,
    TunisianRegion,
    ValidationStatus,
)
from apps.core.exceptions import RuleViolation
from apps.governance.kpis import PERMISSION_COVERAGE_FILE
from apps.mentorship.services import decisions
from apps.mentorship.models import Mentorship, MentorshipRequest, SkillValidationRequest
from apps.mentorship.services import transition
from apps.mentorship.states import TransitionError
from apps.skills.models import Apprentice, Master

ACTIONS = [
    "create_mentorship",
    "master_decision",
    "request_skill_validation",
    "decide_skill_validation",
]
ROLES = [Role.APPRENTI, Role.MAITRE_ARTISAN, Role.COORDINATEUR]

# Matrice de reference : (action, role) -> autorise ?
EXPECTED = {
    ("create_mentorship", Role.COORDINATEUR): True,
    ("create_mentorship", Role.MAITRE_ARTISAN): False,
    ("create_mentorship", Role.APPRENTI): False,
    ("master_decision", Role.MAITRE_ARTISAN): True,   # le maitre du mentorat
    ("master_decision", Role.COORDINATEUR): True,
    ("master_decision", Role.APPRENTI): False,
    ("request_skill_validation", Role.APPRENTI): True,  # l'apprenti du mentorat
    ("request_skill_validation", Role.MAITRE_ARTISAN): False,
    ("request_skill_validation", Role.COORDINATEUR): False,
    ("decide_skill_validation", Role.MAITRE_ARTISAN): True,
    ("decide_skill_validation", Role.COORDINATEUR): True,
    ("decide_skill_validation", Role.APPRENTI): False,
}

_counter = {"n": 0}


def _world():
    """Cree un monde isole (coord, maitre+profil, apprenti+profil, metier, skill)."""
    _counter["n"] += 1
    s = _counter["n"]
    coord = CustomUser.objects.create_user(
        username=f"c{s}", password="pw", role=Role.COORDINATEUR
    )
    mu = CustomUser.objects.create_user(
        username=f"m{s}", password="pw", role=Role.MAITRE_ARTISAN,
        region=TunisianRegion.NABEUL,
    )
    au = CustomUser.objects.create_user(
        username=f"a{s}", password="pw", role=Role.APPRENTI,
        region=TunisianRegion.NABEUL,
        birth_date=date.today() - timedelta(days=18 * 365),
    )
    craft = Craft.objects.create(
        name=f"Metier{s}", region=TunisianRegion.NABEUL, risk_level=RiskLevel.MOYEN
    )
    skill = Skill.objects.create(name=f"Skill{s}", craft=craft, level=SkillLevel.DEBUTANT)
    master = Master.objects.create(user=mu, region=TunisianRegion.NABEUL, available_slots=2)
    master.crafts.set([craft])
    appr = Apprentice.objects.create(user=au, region=TunisianRegion.NABEUL)
    return dict(coord=coord, mu=mu, au=au, craft=craft, skill=skill,
               master=master, appr=appr)


def _actor_for(role, w):
    return {Role.APPRENTI: w["au"], Role.MAITRE_ARTISAN: w["mu"],
            Role.COORDINATEUR: w["coord"]}[role]


def _run_action(action, role):
    """Execute l'action avec un acteur du role donne ; leve si refus."""
    w = _world()
    actor = _actor_for(role, w)

    if action == "create_mentorship":
        req = MentorshipRequest.objects.create(
            apprentice=w["appr"], craft=w["craft"], region=w["appr"].region
        )
        decisions.create_mentorship_from_request(req, w["master"], actor=actor, chosen_rank=1)

    elif action == "master_decision":
        m = Mentorship.objects.create(
            apprentice=w["appr"], master=w["master"], craft=w["craft"]
        )
        transition(m, MentorshipState.EN_REVUE, user=w["coord"])
        decisions.master_decision(m, accept=True, actor=actor)

    elif action == "request_skill_validation":
        m = Mentorship.objects.create(
            apprentice=w["appr"], master=w["master"], craft=w["craft"]
        )
        decisions.request_skill_validation(m, w["skill"], actor=actor)

    elif action == "decide_skill_validation":
        m = Mentorship.objects.create(
            apprentice=w["appr"], master=w["master"], craft=w["craft"]
        )
        val = SkillValidationRequest.objects.create(
            mentorship=m, skill=w["skill"], requested_by=w["au"],
            status=ValidationStatus.EN_ATTENTE,
        )
        decisions.decide_skill_validation(val, approve=True, actor=actor)


@pytest.mark.django_db
def test_permission_matrix_and_write_coverage():
    tested = 0
    total = len(ACTIONS) * len(ROLES)

    for action in ACTIONS:
        for role in ROLES:
            expected_allowed = EXPECTED[(action, role)]
            if expected_allowed:
                # Doit reussir sans lever.
                _run_action(action, role)
            else:
                # Doit etre refuse proprement.
                with pytest.raises((RuleViolation, TransitionError)):
                    _run_action(action, role)
            tested += 1

    assert tested == total
    PERMISSION_COVERAGE_FILE.write_text(
        json.dumps({"tested": tested, "total": total}, indent=2), encoding="utf-8"
    )
