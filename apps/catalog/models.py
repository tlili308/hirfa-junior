"""
Catalogue : metiers (Craft) et competences (Skill).

Les competences forment un GRAPHE oriente via le M2M reflexif `prerequisites`
(arete Skill -> prerequis). Ce graphe doit rester acyclique : on l'impose par
une detection de cycle (DFS) declenchee a chaque ajout de prerequis.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from apps.core.constants import RiskLevel, SkillLevel, TunisianRegion
from apps.core.models import TimeStampedModel


class Craft(TimeStampedModel):
    """Metier artisanal (poterie, tissage, ferronnerie...)."""

    name = models.CharField("nom du metier", max_length=120, unique=True)
    region = models.CharField(
        "region d'ancrage",
        max_length=20,
        choices=TunisianRegion.choices,
    )
    description = models.TextField("description", blank=True)
    risk_level = models.CharField(
        "niveau de risque",
        max_length=10,
        choices=RiskLevel.choices,
        default=RiskLevel.FAIBLE,
        help_text="Sert a encadrer la securite des apprentis mineurs/jeunes.",
    )

    class Meta:
        verbose_name = "metier"
        verbose_name_plural = "metiers"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Skill(TimeStampedModel):
    """
    Competence rattachee a un metier, avec un niveau et des prerequis.

    `prerequisites` (M2M reflexif, non symetrique) modelise le graphe de
    competences : pour acquerir cette competence, il faut d'abord maitriser
    ses prerequis.
    """

    name = models.CharField("nom de la competence", max_length=150)
    craft = models.ForeignKey(
        Craft,
        on_delete=models.PROTECT,
        related_name="skills",
        verbose_name="metier",
    )
    level = models.CharField(
        "niveau",
        max_length=15,
        choices=SkillLevel.choices,
        default=SkillLevel.DEBUTANT,
    )
    prerequisites = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="unlocks",
        verbose_name="prerequis",
    )

    class Meta:
        verbose_name = "competence"
        verbose_name_plural = "competences"
        ordering = ["craft__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["craft", "name"], name="unique_skill_per_craft"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} [{self.get_level_display()}]"

    def reaches(self, target: "Skill", _seen=None) -> bool:
        """
        Vrai si `target` est atteignable depuis cette competence en suivant
        les aretes de prerequis (parcours en profondeur, protege des boucles).
        """
        if _seen is None:
            _seen = set()
        if self.pk in _seen:
            return False
        _seen.add(self.pk)
        for prereq in self.prerequisites.all():
            if prereq.pk == target.pk or prereq.reaches(target, _seen):
                return True
        return False


@receiver(m2m_changed, sender=Skill.prerequisites.through)
def prevent_prerequisite_cycle(sender, instance, action, pk_set, **kwargs):
    """
    Bloque tout ajout de prerequis qui creerait un cycle dans le graphe.

    Sur l'action `pre_add`, on verifie pour chaque prerequis candidat :
    - qu'une competence n'est pas son propre prerequis ;
    - que le candidat ne depend pas deja (transitivement) de `instance`,
      ce qui fermerait une boucle.
    """
    if action != "pre_add" or not pk_set:
        return

    for prereq_pk in pk_set:
        if prereq_pk == instance.pk:
            raise ValidationError(
                f"« {instance} » ne peut pas etre son propre prerequis."
            )
        candidate = Skill.objects.get(pk=prereq_pk)
        # Cycle si le candidat peut deja atteindre `instance` via ses prerequis.
        if candidate.reaches(instance):
            raise ValidationError(
                f"Ajouter « {candidate} » comme prerequis de « {instance} » "
                f"creerait un cycle dans le graphe de competences."
            )
