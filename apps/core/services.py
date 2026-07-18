"""
Services transverses : journal d'audit, hash d'integrite, distance geographique.
"""

import hashlib
import math

from apps.core.constants import REGION_COORDS, AuditResult
from apps.core.exceptions import RuleViolation
from apps.core.models import AuditLog


def log_action(*, user, action, target=None, reason="", result=AuditResult.SUCCESS):
    """
    Cree une entree dans le journal d'audit.

    Point d'entree unique pour tracer une action sensible. `target` est un objet
    quelconque (resolu en GenericForeignKey). Retourne l'AuditLog cree.
    """
    return AuditLog.objects.create(
        user=user,
        action=action,
        target=target,
        reason=reason,
        result=result,
    )


def deny(*, user, action, message, target=None):
    """
    Journalise un refus controle (resultat BLOCKED) puis leve RuleViolation.

    Point d'entree unique pour les cas d'echec : garantit qu'aucun refus
    n'echappe a l'audit et que l'UI recoit un message lisible.
    """
    log_action(
        user=user, action=action, target=target, reason=message,
        result=AuditResult.BLOCKED,
    )
    raise RuleViolation(message)


def compute_hash(*parts) -> str:
    """
    Calcule un hash SHA-256 hexadecimal a partir de plusieurs composants.

    Utilise pour sceller un MentorshipEvent (preuve d'integrite du contenu).
    Les composants sont convertis en chaine et joints par un separateur stable.
    """
    payload = "||".join("" if p is None else str(p) for p in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def haversine_km(coord_a, coord_b) -> float:
    """Distance en km entre deux couples (lat, lon) (formule de haversine)."""
    lat1, lon1 = coord_a
    lat2, lon2 = coord_b
    r = 6371.0  # rayon terrestre moyen en km
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def region_distance_km(region_a, region_b) -> float:
    """
    Distance en km entre deux gouvernorats (0 si identiques).

    Retourne None si une region est inconnue (coordonnees absentes).
    """
    if region_a == region_b:
        return 0.0
    ca, cb = REGION_COORDS.get(region_a), REGION_COORDS.get(region_b)
    if ca is None or cb is None:
        return None
    return round(haversine_km(ca, cb), 1)
