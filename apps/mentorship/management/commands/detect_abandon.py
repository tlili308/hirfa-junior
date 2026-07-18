"""
Detection des abandons : mentorats actifs sans session depuis > seuil jours.

Usage : python manage.py detect_abandon

Pour chaque cas detecte, une relance automatique (evenement INCIDENT) est creee
et l'action est journalisee (AuditLog). Idempotent : relance une seule fois tant
qu'aucune nouvelle session n'a lieu. A lancer manuellement ou via une tache
planifiee.
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.core.constants import Role
from apps.mentorship.services.tracking import detect_abandon


class Command(BaseCommand):
    help = "Detecte les abandons (mentorats actifs inactifs) et cree des relances."

    def handle(self, *args, **options):
        # Acteur systeme : le premier coordinateur (sinon None).
        User = get_user_model()
        actor = User.objects.filter(role=Role.COORDINATEUR).first()

        flagged = detect_abandon(actor=actor)
        if not flagged:
            self.stdout.write(self.style.SUCCESS("Aucun abandon detecte."))
            return
        for m in flagged:
            self.stdout.write(
                self.style.WARNING(f"Abandon detecte : mentorat #{m.id} ({m}).")
            )
        self.stdout.write(
            self.style.SUCCESS(f"{len(flagged)} relance(s) creee(s) et journalisee(s).")
        )
