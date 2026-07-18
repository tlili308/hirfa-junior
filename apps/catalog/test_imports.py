"""Tests de l'import CSV de competences (validation de schema + lignes)."""

import pytest

from apps.catalog.services.imports import import_skills_csv
from apps.catalog.models import Craft, Skill
from apps.core.constants import RiskLevel, TunisianRegion


@pytest.fixture
def craft(db):
    return Craft.objects.create(
        name="Poterie", region=TunisianRegion.NABEUL, risk_level=RiskLevel.MOYEN
    )


@pytest.mark.django_db
def test_import_valide(craft):
    csv = (
        "craft,name,level,prerequisites\n"
        "Poterie,Preparation,DEBUTANT,\n"
        "Poterie,Tournage,INTERMEDIAIRE,Preparation\n"
    )
    report = import_skills_csv(csv)
    assert report["ok"]
    assert report["created"] == 2
    assert report["rejected"] == []
    assert Skill.objects.filter(name="Tournage").first().prerequisites.count() == 1


@pytest.mark.django_db
def test_import_schema_invalide_refuse(craft):
    """CAS D'ECHEC : en-tete sans les colonnes obligatoires -> refus total."""
    csv = "metier,intitule\nPoterie,Tournage\n"
    report = import_skills_csv(csv)
    assert report["schema_error"] is not None
    assert not report["ok"]
    assert Skill.objects.count() == 0


@pytest.mark.django_db
def test_import_lignes_invalides_rapportees(craft):
    csv = (
        "craft,name,level,prerequisites\n"
        "Poterie,Bonne,DEBUTANT,\n"
        "MetierInconnu,X,DEBUTANT,\n"      # metier inconnu
        "Poterie,Y,NIVEAU_FAUX,\n"        # niveau invalide
    )
    report = import_skills_csv(csv)
    assert report["created"] == 1
    assert len(report["rejected"]) == 2
    lines = {r["line"] for r in report["rejected"]}
    assert lines == {3, 4}
