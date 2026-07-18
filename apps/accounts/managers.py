"""
Manager du modele utilisateur personnalise.
"""

from django.contrib.auth.models import UserManager


class CustomUserManager(UserManager):
    """
    Manager base sur UserManager (authentification par username conservee).

    Surcharge create_superuser pour attribuer automatiquement le role
    COORDINATEUR : un superutilisateur cree via `createsuperuser` est ainsi un
    coordinateur fonctionnel, coherent avec la matrice des roles.
    """

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Import local pour eviter un import circulaire au chargement du module.
        from apps.core.constants import Role

        extra_fields.setdefault("role", Role.COORDINATEUR)
        return super().create_superuser(username, email, password, **extra_fields)
