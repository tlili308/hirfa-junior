"""
Modeles transverses : mixin horodatage + journal d'audit generique.

AuditLog vit ici (et non dans une app metier) parce qu'il pointe, via une cle
etrangere generique, vers n'importe quel objet du projet. Le placer dans core
evite tout import circulaire entre apps metier.
"""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from apps.core.constants import AuditResult, JobStatus


class TimeStampedModel(models.Model):
    """Mixin abstrait ajoutant created_at / updated_at a un modele."""

    created_at = models.DateTimeField("cree le", auto_now_add=True)
    updated_at = models.DateTimeField("modifie le", auto_now=True)

    class Meta:
        abstract = True


class AuditLog(models.Model):
    """
    Trace immuable d'une action sensible (transition d'etat, validation...).

    Modele generique : `target` peut referencer n'importe quel objet grace au
    couple (target_type, target_id). On ne modifie jamais un AuditLog apres
    creation : c'est un journal en append-only.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="auteur de l'action",
    )
    action = models.CharField("action", max_length=100)

    target_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="type de cible",
    )
    target_id = models.PositiveIntegerField("id de la cible", null=True, blank=True)
    target = GenericForeignKey("target_type", "target_id")

    timestamp = models.DateTimeField("horodatage", auto_now_add=True)
    reason = models.TextField("raison / motif", blank=True)
    result = models.CharField(
        "resultat",
        max_length=10,
        choices=AuditResult.choices,
        default=AuditResult.SUCCESS,
    )

    class Meta:
        verbose_name = "entree d'audit"
        verbose_name_plural = "journal d'audit"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["action"]),
            # Filtrage/tri du journal par periode (vue d'audit, exports).
            models.Index(fields=["timestamp"], name="auditlog_timestamp_idx"),
        ]

    def __str__(self) -> str:
        who = self.user or "systeme"
        return f"[{self.result}] {self.action} par {who} le {self.timestamp:%Y-%m-%d %H:%M}"


class ExportJob(TimeStampedModel):
    """
    Tache d'export asynchrone (ex : convention PDF) avec statut interrogeable.

    Le resultat (octets) est stocke en base (BinaryField) pour rester
    auto-portant (pas de stockage fichier a configurer). Le cycle de vie du
    statut (PENDING -> RUNNING -> DONE/FAILED) est mis a jour de facon atomique
    par le worker (thread), ce qui rend l'observation concurrence-safe.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="export_jobs",
        verbose_name="demande par",
    )
    job_type = models.CharField("type", max_length=40, default="CONVENTION_PDF")
    object_id = models.PositiveIntegerField("id de l'objet cible")
    status = models.CharField(
        "statut", max_length=10, choices=JobStatus.choices, default=JobStatus.PENDING
    )
    filename = models.CharField("nom du fichier", max_length=200, blank=True)
    content_type = models.CharField("type MIME", max_length=80, default="application/pdf")
    result = models.BinaryField("resultat", null=True, blank=True, editable=False)
    error = models.TextField("erreur", blank=True)
    finished_at = models.DateTimeField("termine le", null=True, blank=True)

    class Meta:
        verbose_name = "tache d'export"
        verbose_name_plural = "taches d'export"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Export {self.job_type} #{self.object_id} [{self.get_status_display()}]"

    @property
    def is_finished(self) -> bool:
        return self.status in (JobStatus.DONE, JobStatus.FAILED)
