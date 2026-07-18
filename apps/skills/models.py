"""
Profils metier (apprenti / maitre) et acquisition de competences.

Distinction volontaire avec l'app catalog : catalog = referentiel stable
(metiers, competences) ; skills = donnees vivantes (qui possede quoi, qui
encadre quoi).
"""

from django.conf import settings
from django.db import models

from apps.catalog.models import Craft, Skill
from apps.core.constants import Role, TunisianRegion
from apps.core.models import TimeStampedModel


class Apprentice(TimeStampedModel):
    """Profil d'un apprenti (16-24 ans, controle a l'inscription)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="apprentice_profile",
        limit_choices_to={"role": Role.APPRENTI},
        verbose_name="compte utilisateur",
    )
    region = models.CharField(
        "region", max_length=20, choices=TunisianRegion.choices
    )
    bio = models.TextField("presentation", blank=True)
    acquired_skills = models.ManyToManyField(
        Skill,
        through="skills.SkillAcquisition",
        related_name="apprentices",
        blank=True,
        verbose_name="competences acquises",
    )

    class Meta:
        verbose_name = "apprenti"
        verbose_name_plural = "apprentis"
        ordering = ["user__username"]

    def __str__(self) -> str:
        return f"Apprenti : {self.user.get_full_name() or self.user.username}"


class Master(TimeStampedModel):
    """Profil d'un maitre artisan encadrant des apprentis."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="master_profile",
        limit_choices_to={"role": Role.MAITRE_ARTISAN},
        verbose_name="compte utilisateur",
    )
    crafts = models.ManyToManyField(
        Craft, related_name="masters", verbose_name="metiers maitrises"
    )
    region = models.CharField(
        "region", max_length=20, choices=TunisianRegion.choices
    )
    available_slots = models.PositiveIntegerField(
        "places disponibles",
        default=0,
        help_text="Nombre d'apprentis que le maitre peut encore accueillir.",
    )
    years_experience = models.PositiveIntegerField(
        "annees d'experience", default=0
    )

    class Meta:
        verbose_name = "maitre artisan"
        verbose_name_plural = "maitres artisans"
        ordering = ["user__username"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(available_slots__gte=0),
                name="master_slots_non_negatifs",
            ),
        ]

    def __str__(self) -> str:
        return f"Maitre : {self.user.get_full_name() or self.user.username}"


class SkillAcquisition(TimeStampedModel):
    """
    Table de liaison apprenti <-> competence, enrichie de la tracabilite :
    date d'acquisition et personne (maitre/coordinateur) qui a valide.
    """

    apprentice = models.ForeignKey(
        Apprentice, on_delete=models.CASCADE, related_name="acquisitions"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.PROTECT, related_name="acquisitions"
    )
    acquired_on = models.DateField("date d'acquisition")
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="validated_acquisitions",
        verbose_name="valide par",
        help_text="Maitre artisan ou coordinateur ayant valide la competence.",
    )

    class Meta:
        verbose_name = "acquisition de competence"
        verbose_name_plural = "acquisitions de competences"
        ordering = ["-acquired_on"]
        indexes = [
            # Acces frequent aux competences acquises d'un apprenti.
            models.Index(fields=["apprentice"], name="acquisition_apprentice_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["apprentice", "skill"],
                name="unique_acquisition_par_apprenti",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.apprentice} -> {self.skill} ({self.acquired_on})"
