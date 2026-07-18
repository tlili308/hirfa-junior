"""Tests du recommandeur base graphe de competences (Track E)."""

import pytest

from apps.core.constants import TunisianRegion
from apps.governance.models import MatchingConfig
from apps.mentorship.services.recommender import (
    compute_recommendations,
    recommend_and_store,
    required_skills_for_craft,
)
from apps.mentorship.models import MentorshipRequest


@pytest.fixture
def request_obj(db, apprentice, craft):
    return MentorshipRequest.objects.create(
        apprentice=apprentice, craft=craft, region=TunisianRegion.NABEUL,
        availability="week-ends",
    )


@pytest.mark.django_db
def test_breakdown_trois_regles_et_couverture(request_obj, master, skills):
    results = compute_recommendations(request_obj)
    assert len(results) == 1
    reco = results[0]
    assert reco["master"] == master
    rules = " ".join(r["rule"] for r in reco["rule_breakdown"])
    assert "Couverture competences" in rules
    assert "Proximite geographique" in rules
    assert "Disponibilite" in rules
    # L'apprenti n'a aucune competence -> les 5 du metier sont couvertes.
    assert len(reco["covered"]) == 5
    assert reco["uncovered"] == []
    assert reco["score"] > 0


@pytest.mark.django_db
def test_couverture_partielle_avec_competences_acquises(request_obj, master, skills,
                                                        coordinator):
    # L'apprenti acquiert 2 des 5 competences -> 3 restent manquantes.
    from datetime import date
    from apps.skills.models import SkillAcquisition
    for sk in skills[:2]:
        SkillAcquisition.objects.create(
            apprentice=request_obj.apprentice, skill=sk,
            acquired_on=date.today(), validated_by=coordinator,
        )
    reco = compute_recommendations(request_obj)[0]
    assert len(reco["covered"]) == 3  # 3 manquantes, toutes couvertes par le maitre


@pytest.mark.django_db
def test_ponderation_configurable(request_obj, master, skills):
    config = MatchingConfig.load()
    config.w_coverage = 100
    config.w_proximity = 0
    config.w_availability = 0
    config.save()
    reco = compute_recommendations(request_obj)[0]
    # Couverture totale + poids 100 => score ~ 100.
    assert reco["score"] == 100


@pytest.mark.django_db
def test_maitre_hors_distance_ecarte(request_obj, master, skills):
    request_obj.region = TunisianRegion.TOZEUR
    request_obj.save()
    config = MatchingConfig.load()
    config.max_distance_km = 50
    config.save()
    assert compute_recommendations(request_obj) == []


@pytest.mark.django_db
def test_traversee_graphe_prerequis(craft, skills):
    # Chaine de prerequis : skills[1] requiert skills[0].
    skills[1].prerequisites.add(skills[0])
    required = required_skills_for_craft(craft)
    assert skills[0].id in required and skills[1].id in required


@pytest.mark.django_db
def test_recommend_and_store_persiste(request_obj, master, skills):
    created = recommend_and_store(request_obj)
    assert len(created) == 1
    assert created[0].rank == 1
    assert created[0].covered_skills  # snapshot des competences couvertes
