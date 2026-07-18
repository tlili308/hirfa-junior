"""Tests du graphe de competences (detection de cycle)."""

import pytest
from django.core.exceptions import ValidationError

from apps.catalog.models import Craft, Skill
from apps.core.constants import RiskLevel, SkillLevel, TunisianRegion


@pytest.fixture
def craft(db):
    return Craft.objects.create(
        name="Poterie test", region=TunisianRegion.NABEUL, risk_level=RiskLevel.MOYEN
    )


@pytest.mark.django_db
def test_prerequis_simple_autorise(craft):
    a = Skill.objects.create(name="A", craft=craft, level=SkillLevel.DEBUTANT)
    b = Skill.objects.create(name="B", craft=craft, level=SkillLevel.INTERMEDIAIRE)
    b.prerequisites.add(a)  # B depend de A : pas de cycle
    assert a in b.prerequisites.all()


@pytest.mark.django_db
def test_auto_prerequis_refuse(craft):
    a = Skill.objects.create(name="A", craft=craft, level=SkillLevel.DEBUTANT)
    with pytest.raises(ValidationError):
        a.prerequisites.add(a)


@pytest.mark.django_db
def test_cycle_indirect_refuse(craft):
    a = Skill.objects.create(name="A", craft=craft, level=SkillLevel.DEBUTANT)
    b = Skill.objects.create(name="B", craft=craft, level=SkillLevel.INTERMEDIAIRE)
    c = Skill.objects.create(name="C", craft=craft, level=SkillLevel.AVANCE)
    b.prerequisites.add(a)  # B -> A
    c.prerequisites.add(b)  # C -> B
    with pytest.raises(ValidationError):
        a.prerequisites.add(c)  # A -> C fermerait le cycle A->C->B->A
