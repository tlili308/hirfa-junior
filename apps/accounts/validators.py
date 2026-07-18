"""
Validation de l'age des apprentis (regle metier stricte 16-24 ans inclus).
"""

from datetime import date

from django.core.exceptions import ValidationError

from apps.core.constants import AGE_MAX_APPRENTI, AGE_MIN_APPRENTI


def compute_age(birth_date: date, on_day: date | None = None) -> int:
    """Age en annees revolues a la date `on_day` (aujourd'hui par defaut)."""
    today = on_day or date.today()
    return (
        today.year
        - birth_date.year
        - ((today.month, today.day) < (birth_date.month, birth_date.day))
    )


def validate_apprentice_age(birth_date: date) -> None:
    """
    Refuse une date de naissance hors bornes pour un apprenti.

    Leve ValidationError avec un message lisible si l'age n'est pas dans
    [AGE_MIN_APPRENTI, AGE_MAX_APPRENTI]. Refuse aussi une date future.
    """
    if birth_date is None:
        raise ValidationError("La date de naissance est obligatoire pour un apprenti.")

    if birth_date > date.today():
        raise ValidationError("La date de naissance ne peut pas etre dans le futur.")

    age = compute_age(birth_date)
    if age < AGE_MIN_APPRENTI or age > AGE_MAX_APPRENTI:
        raise ValidationError(
            f"Un apprenti doit avoir entre {AGE_MIN_APPRENTI} et "
            f"{AGE_MAX_APPRENTI} ans (age calcule : {age} ans)."
        )
