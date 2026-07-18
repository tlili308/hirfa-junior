"""
Gouvernance : configuration des regles metier ajustables par le coordinateur.

MatchingConfig est un singleton (une seule ligne, pk=1) : il porte les seuils
configurables via l'UI (exigence PDF 8.1 : « au moins une regle de seuil
configurable par le coordinateur »).
"""

from django.db import models

from apps.core.constants import (
    DEFAULT_ABANDON_THRESHOLD_DAYS,
    DEFAULT_EXPECTED_SESSIONS_PER_MONTH,
    DEFAULT_MAX_DISTANCE_KM,
    HEURES_MIN_CERTIFICATION,
    MIN_SKILLS_CERTIFICATION,
)
from apps.core.models import TimeStampedModel


class MatchingConfig(TimeStampedModel):
    """Parametres globaux du matching et du suivi (une seule instance)."""

    max_distance_km = models.PositiveIntegerField(
        "distance max (km)",
        default=DEFAULT_MAX_DISTANCE_KM,
        help_text="Au-dela, le maitre est ecarte des recommandations.",
    )
    weight_region = models.PositiveIntegerField("poids proximite regionale", default=40)
    weight_craft = models.PositiveIntegerField("poids metier", default=30)
    weight_skills = models.PositiveIntegerField("poids competences a enseigner", default=20)
    weight_slots = models.PositiveIntegerField("poids places disponibles", default=10)
    # --- Track E : poids du recommandeur base graphe de competences (en %) ---
    w_coverage = models.PositiveIntegerField(
        "poids couverture competences (%)", default=60,
        help_text="Part du score liee aux competences manquantes couvertes.",
    )
    w_proximity = models.PositiveIntegerField(
        "poids proximite geographique (%)", default=25,
    )
    w_availability = models.PositiveIntegerField(
        "poids disponibilite (%)", default=15,
    )
    expected_sessions_per_month = models.PositiveIntegerField(
        "sessions attendues / mois",
        default=DEFAULT_EXPECTED_SESSIONS_PER_MONTH,
        help_text="Base de calcul de l'adherence.",
    )
    abandon_threshold_days = models.PositiveIntegerField(
        "seuil d'abandon (jours)",
        default=DEFAULT_ABANDON_THRESHOLD_DAYS,
        help_text="Sans session depuis ce delai => alerte d'abandon.",
    )
    min_hours_certification = models.PositiveIntegerField(
        "heures min. pour certifier", default=HEURES_MIN_CERTIFICATION
    )
    min_skills_certification = models.PositiveIntegerField(
        "competences validees min. pour certifier", default=MIN_SKILLS_CERTIFICATION
    )

    class Meta:
        verbose_name = "configuration du matching"
        verbose_name_plural = "configuration du matching"

    def __str__(self) -> str:
        return f"Config matching (distance max {self.max_distance_km} km)"

    @classmethod
    def load(cls) -> "MatchingConfig":
        """Retourne l'unique instance (la cree avec les valeurs par defaut)."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1  # force le singleton
        super().save(*args, **kwargs)
