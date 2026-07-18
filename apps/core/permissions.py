"""
Helpers de roles reutilisables par les vues, l'admin et (plus tard) DRF.

La matrice complete des droits est documentee dans docs/roles_matrix.md ;
ces helpers en sont la traduction executable cote serveur.
"""

from django.contrib.auth.mixins import UserPassesTestMixin

from apps.core.constants import Role


def has_role(user, *roles) -> bool:
    """Vrai si l'utilisateur est authentifie et porte l'un des roles donnes."""
    return bool(
        user
        and user.is_authenticated
        and getattr(user, "role", None) in {r for r in roles}
    )


def is_coordinator(user) -> bool:
    return has_role(user, Role.COORDINATEUR)


def is_master(user) -> bool:
    return has_role(user, Role.MAITRE_ARTISAN)


def is_apprentice(user) -> bool:
    return has_role(user, Role.APPRENTI)


class RoleRequiredMixin(UserPassesTestMixin):
    """
    Mixin de vue limitant l'acces a une liste de roles.

    Usage : definir `allowed_roles = [Role.COORDINATEUR, ...]` sur la vue.
    """

    allowed_roles: tuple = ()

    def test_func(self) -> bool:
        return has_role(self.request.user, *self.allowed_roles)
