"""
Modele utilisateur personnalise (CustomUser).

Defini AVANT la premiere migration et declare via AUTH_USER_MODEL : c'est la
seule facon propre d'avoir un utilisateur a roles dans Django.
"""

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models

from apps.accounts.managers import CustomUserManager
from apps.accounts.validators import validate_apprentice_age
from apps.core.constants import Role, TunisianRegion


class CustomUser(AbstractUser):
    """
    Utilisateur a role applicatif (APPRENTI, MAITRE_ARTISAN, COORDINATEUR).

    On conserve l'authentification par username heritee d'AbstractUser et on
    ajoute role, date de naissance (requise pour les apprentis), region et
    telephone (donnees synthetiques).
    """

    role = models.CharField(
        "role",
        max_length=20,
        choices=Role.choices,
        help_text="Role applicatif determinant les droits de l'utilisateur.",
    )
    birth_date = models.DateField(
        "date de naissance",
        null=True,
        blank=True,
        help_text="Obligatoire pour les apprentis (controle d'age 16-24 ans).",
    )
    region = models.CharField(
        "region",
        max_length=20,
        choices=TunisianRegion.choices,
        blank=True,
    )
    phone = models.CharField("telephone", max_length=20, blank=True)

    objects = CustomUserManager()

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_apprentice(self) -> bool:
        return self.role == Role.APPRENTI

    @property
    def is_master(self) -> bool:
        return self.role == Role.MAITRE_ARTISAN

    @property
    def is_coordinator(self) -> bool:
        return self.role == Role.COORDINATEUR

    def clean(self):
        """Validation au niveau modele : coherence role / date de naissance."""
        super().clean()
        if self.role == Role.APPRENTI:
            # Leve un message lisible si la date manque ou est hors bornes.
            validate_apprentice_age(self.birth_date)
