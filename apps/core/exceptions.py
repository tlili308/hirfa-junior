"""
Exceptions metier transverses.

Une RuleViolation represente un refus CONTROLE (regle/permission non respectee) :
elle porte un message lisible destine a l'UI et est systematiquement journalisee
avant d'etre levee (cf. apps.core.services.deny).
"""


class RuleViolation(Exception):
    """Action refusee par une regle metier ou de permission (refus propre)."""
