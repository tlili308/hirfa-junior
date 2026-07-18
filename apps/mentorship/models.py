"""
Modeles du mentorat.

Phase 1 : Mentorship (parcours) + MentorshipEvent (journal scelle).
Phase 2 : MentorshipRequest (intake), MatchingRecommendation (reco explicable),
Session (suivi editable 7 j), SkillValidationRequest (validation de competence).
"""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.catalog.models import Craft, Skill
from apps.core.constants import (
    SESSION_EDIT_WINDOW_DAYS,
    EventType,
    MentorshipState,
    RequestStatus,
    TunisianRegion,
    ValidationStatus,
)
from apps.core.models import TimeStampedModel
from apps.core.services import compute_hash
from apps.skills.models import Apprentice, Master


class Mentorship(TimeStampedModel):
    """
    Parcours de mentorat entre un apprenti et un maitre, pour un metier donne.

    L'attribut `state` est pilote par la machine a etats (apps.mentorship.states)
    via le service transition() : on ne change JAMAIS l'etat « a la main ».
    """

    apprentice = models.ForeignKey(
        Apprentice, on_delete=models.PROTECT, related_name="mentorships"
    )
    master = models.ForeignKey(
        Master, on_delete=models.PROTECT, related_name="mentorships"
    )
    craft = models.ForeignKey(
        Craft, on_delete=models.PROTECT, related_name="mentorships"
    )
    state = models.CharField(
        "etat",
        max_length=15,
        choices=MentorshipState.choices,
        default=MentorshipState.DEMANDE,
    )
    start_date = models.DateField("date de debut", null=True, blank=True)
    end_date = models.DateField("date de fin", null=True, blank=True)
    total_hours = models.DecimalField(
        "heures cumulees",
        max_digits=6,
        decimal_places=1,
        default=Decimal("0.0"),
    )

    class Meta:
        verbose_name = "mentorat"
        verbose_name_plural = "mentorats"
        ordering = ["-created_at"]
        indexes = [
            # Filtrage frequent par etat (listes, dashboard, KPIs).
            models.Index(fields=["state"], name="mentorship_state_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_hours__gte=0),
                name="mentorship_heures_non_negatives",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.apprentice} <-> {self.master} ({self.get_state_display()})"

    def allowed_targets(self):
        """Etats vers lesquels ce mentorat peut transiter depuis son etat courant."""
        from apps.mentorship.states import allowed_targets

        return allowed_targets(self.state)

    def validated_skills_count(self) -> int:
        """Nombre de competences validees (demandes approuvees) pour ce parcours."""
        return self.skill_validations.filter(
            status=ValidationStatus.APPROUVEE
        ).count()

    def recompute_hours(self):
        """Recalcule total_hours comme la somme des heures des sessions."""
        agg = self.sessions.aggregate(total=models.Sum("hours"))
        self.total_hours = agg["total"] or Decimal("0.0")
        return self.total_hours


class MentorshipEvent(TimeStampedModel):
    """
    Evenement consigne dans le journal d'un mentorat (session, evaluation,
    incident, certification).

    Chaque evenement est SCELLE a la creation par un hash SHA-256 de son
    contenu. Toute tentative de modification ulterieure est refusee : le
    journal est append-only (preuve d'integrite).
    """

    mentorship = models.ForeignKey(
        Mentorship, on_delete=models.CASCADE, related_name="events"
    )
    event_type = models.CharField(
        "type", max_length=15, choices=EventType.choices
    )
    date = models.DateTimeField("date de l'evenement")
    content = models.TextField("contenu")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_events",
        verbose_name="cree par",
    )
    immutable_hash = models.CharField(
        "empreinte d'integrite (SHA-256)",
        max_length=64,
        editable=False,
        blank=True,
    )

    class Meta:
        verbose_name = "evenement de mentorat"
        verbose_name_plural = "evenements de mentorat"
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.get_event_type_display()} - {self.date:%Y-%m-%d}"

    def compute_integrity_hash(self) -> str:
        """Recalcule le hash a partir des champs scelles (verification)."""
        return compute_hash(
            self.mentorship_id,
            self.event_type,
            self.date.isoformat() if self.date else "",
            self.content,
            self.created_by_id,
        )

    def verify_integrity(self) -> bool:
        """Vrai si le contenu actuel correspond au hash scelle a la creation."""
        return self.immutable_hash == self.compute_integrity_hash()

    def save(self, *args, **kwargs):
        if self.pk is not None:
            # Immuabilite : on refuse toute modification d'un evenement scelle.
            raise ValidationError(
                "Un evenement de mentorat est immuable et ne peut etre modifie "
                "apres sa creation."
            )
        self.immutable_hash = self.compute_integrity_hash()
        super().save(*args, **kwargs)


class MentorshipRequest(TimeStampedModel):
    """
    Demande de mentorat (intake, Scenario 1) : un apprenti exprime un besoin
    (metier + region + disponibilites) AVANT qu'un maitre soit choisi. Le
    systeme genere des recommandations ; le coordinateur en retient une, ce qui
    cree le Mentorship correspondant.
    """

    apprentice = models.ForeignKey(
        Apprentice, on_delete=models.CASCADE, related_name="requests"
    )
    craft = models.ForeignKey(
        Craft, on_delete=models.PROTECT, related_name="requests"
    )
    region = models.CharField(
        "region souhaitee", max_length=20, choices=TunisianRegion.choices
    )
    availability = models.CharField(
        "disponibilites",
        max_length=200,
        blank=True,
        help_text="Texte libre (ex : week-ends, apres-midi en semaine).",
    )
    status = models.CharField(
        "statut", max_length=10, choices=RequestStatus.choices,
        default=RequestStatus.OUVERTE,
    )
    resulting_mentorship = models.ForeignKey(
        "mentorship.Mentorship",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="origin_request",
        verbose_name="mentorat issu de la demande",
    )
    # Track E : tracabilite de la decision humaine (validation / override).
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_requests",
        verbose_name="decidee par",
    )
    decision_reason = models.CharField("raison de la decision", max_length=255, blank=True)
    decision_is_override = models.BooleanField(
        "override humain (maitre non recommande #1)", default=False
    )

    class Meta:
        verbose_name = "demande de mentorat"
        verbose_name_plural = "demandes de mentorat"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Demande {self.apprentice} - {self.craft} ({self.get_status_display()})"


class MatchingRecommendation(TimeStampedModel):
    """
    Recommandation explicable d'un maitre pour une demande (Scenario 1).

    `explanation` est lisible par un humain ; `rule_breakdown` detaille chaque
    regle appliquee (nom, points, detail) => AUCUNE boite noire (exigence 6.2).
    Persistee comme snapshot des FAITS au moment du calcul (exportable).
    """

    request = models.ForeignKey(
        MentorshipRequest, on_delete=models.CASCADE, related_name="recommendations"
    )
    master = models.ForeignKey(
        Master, on_delete=models.CASCADE, related_name="recommendations"
    )
    score = models.DecimalField("score", max_digits=6, decimal_places=2, default=0)
    rank = models.PositiveIntegerField("rang", default=0)
    distance_km = models.FloatField("distance (km)", null=True, blank=True)
    explanation = models.TextField("explication lisible", blank=True)
    rule_breakdown = models.JSONField("detail des regles", default=list)
    # Track E : explicabilite du graphe de competences.
    covered_skills = models.JSONField("competences cibles couvertes", default=list)
    uncovered_skills = models.JSONField("competences cibles non couvertes", default=list)

    class Meta:
        verbose_name = "recommandation de matching"
        verbose_name_plural = "recommandations de matching"
        ordering = ["request", "rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "master"], name="unique_reco_par_demande_maitre"
            ),
        ]

    def __str__(self) -> str:
        return f"Reco #{self.rank} {self.master} (score {self.score})"


class Session(TimeStampedModel):
    """
    Session d'apprentissage (Scenario 2) : date, heures, competences travaillees,
    notes. Editable UNIQUEMENT dans la fenetre SESSION_EDIT_WINDOW_DAYS (7 j)
    apres creation ; au-dela elle est figee (immuabilite partielle).
    """

    mentorship = models.ForeignKey(
        Mentorship, on_delete=models.CASCADE, related_name="sessions"
    )
    date = models.DateField("date de la session")
    hours = models.DecimalField("heures", max_digits=4, decimal_places=1)
    skills_worked = models.ManyToManyField(
        Skill, blank=True, related_name="sessions", verbose_name="competences travaillees"
    )
    notes = models.TextField("notes", blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="recorded_sessions",
        verbose_name="enregistree par",
    )

    class Meta:
        verbose_name = "session"
        verbose_name_plural = "sessions"
        ordering = ["-date"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(hours__gt=0), name="session_heures_positives"
            ),
        ]

    def __str__(self) -> str:
        return f"Session {self.date} ({self.hours} h)"

    @property
    def is_locked(self) -> bool:
        """Vrai si la fenetre d'edition (7 j) est depassee."""
        if not self.pk or self.created_at is None:
            return False
        return timezone.now() - self.created_at > timedelta(
            days=SESSION_EDIT_WINDOW_DAYS
        )

    def save(self, *args, **kwargs):
        # Refuse la modification d'une session figee (creee il y a plus de 7 j).
        if self.pk is not None and self.is_locked:
            raise ValidationError(
                f"Cette session date de plus de {SESSION_EDIT_WINDOW_DAYS} jours "
                "et ne peut plus etre modifiee."
            )
        super().save(*args, **kwargs)


class SkillValidationRequest(TimeStampedModel):
    """
    Demande de validation d'une competence (Scenario 2) : l'apprenti demande,
    le maitre (ou coordinateur) decide. Une approbation cree la SkillAcquisition.
    """

    mentorship = models.ForeignKey(
        Mentorship, on_delete=models.CASCADE, related_name="skill_validations"
    )
    skill = models.ForeignKey(
        Skill, on_delete=models.PROTECT, related_name="validation_requests"
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="requested_validations",
        verbose_name="demandee par",
    )
    status = models.CharField(
        "statut", max_length=12, choices=ValidationStatus.choices,
        default=ValidationStatus.EN_ATTENTE,
    )
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_validations",
        verbose_name="decidee par",
    )
    decided_at = models.DateTimeField("decidee le", null=True, blank=True)
    decision_note = models.CharField("note de decision", max_length=255, blank=True)

    class Meta:
        verbose_name = "demande de validation de competence"
        verbose_name_plural = "demandes de validation de competence"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["mentorship", "skill"],
                name="unique_validation_par_mentorat_competence",
            ),
        ]

    def __str__(self) -> str:
        return f"Validation {self.skill} ({self.get_status_display()})"
