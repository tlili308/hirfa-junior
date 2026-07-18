"""Tests de la validation d'age des apprentis."""

from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.validators import compute_age, validate_apprentice_age
from apps.core.constants import Role


def _birth_for_age(age: int) -> date:
    return date.today() - timedelta(days=age * 365 + 100)


def test_compute_age_coherent():
    assert compute_age(_birth_for_age(18)) == 18


@pytest.mark.parametrize("age", [16, 20, 24])
def test_age_valide_dans_bornes(age):
    # Ne doit pas lever.
    validate_apprentice_age(_birth_for_age(age))


@pytest.mark.parametrize("age", [10, 15, 25, 40])
def test_age_hors_bornes_refuse(age):
    with pytest.raises(ValidationError):
        validate_apprentice_age(_birth_for_age(age))


def test_date_future_refusee():
    with pytest.raises(ValidationError):
        validate_apprentice_age(date.today() + timedelta(days=10))


@pytest.mark.django_db
def test_customuser_clean_bloque_apprenti_trop_age():
    from apps.accounts.models import CustomUser

    user = CustomUser(username="trop_age", role=Role.APPRENTI, birth_date=_birth_for_age(30))
    with pytest.raises(ValidationError):
        user.clean()
