"""
Machine a etats du mentorat (exigence PDF section 6.1).

Definition declarative et explicite des transitions autorisees, des gardes
(regles bloquantes) et des effets de bord. La logique d'execution (validation +
journalisation) vit dans services.transition() ; ce module ne decrit que les
REGLES, ce qui le rend lisible et testable isolement.
"""

from dataclasses import dataclass
from typing import Callable, Optional

from apps.core.constants import MentorshipState

S = MentorshipState


class TransitionError(Exception):
    """Levee lorsqu'une transition est interdite ou bloquee par une garde."""


@dataclass(frozen=True)
class Transition:
    """
    Une transition d'etat.

    - source / target : etats concernes.
    - guard : fonction optionnelle (mentorship) -> message d'erreur si bloquee,
      ou None si la transition est autorisee.
    - effect : effet de bord optionnel applique au mentorat avant sauvegarde
      (ex : renseigner une date).
    - label : libelle lisible de l'action.
    """

    source: str
    target: str
    label: str
    guard: Optional[Callable] = None
    effect: Optional[Callable] = None


# --------------------------------------------------------------------------- #
# Gardes (regles bloquantes)
# --------------------------------------------------------------------------- #
def _guard_certification(mentorship) -> Optional[str]:
    """
    Interdit la certification tant que les deux criteres ne sont pas remplis :
    heures cumulees ET nombre de competences validees (seuils configurables via
    MatchingConfig, exigence Scenario 2).
    """
    from apps.governance.models import MatchingConfig

    config = MatchingConfig.load()
    if mentorship.total_hours < config.min_hours_certification:
        return (
            f"Certification impossible : {mentorship.total_hours} h cumulees "
            f"sur les {config.min_hours_certification} h requises."
        )
    validated = mentorship.validated_skills_count()
    if validated < config.min_skills_certification:
        return (
            f"Certification impossible : {validated} competence(s) validee(s) "
            f"sur les {config.min_skills_certification} requises."
        )
    return None


# --------------------------------------------------------------------------- #
# Effets de bord
# --------------------------------------------------------------------------- #
def _effect_start(mentorship) -> None:
    from django.utils import timezone

    if mentorship.start_date is None:
        mentorship.start_date = timezone.now().date()


def _effect_close(mentorship) -> None:
    from django.utils import timezone

    if mentorship.end_date is None:
        mentorship.end_date = timezone.now().date()


# --------------------------------------------------------------------------- #
# Table des transitions autorisees
# --------------------------------------------------------------------------- #
TRANSITIONS = {
    (S.DEMANDE, S.EN_REVUE): Transition(
        S.DEMANDE, S.EN_REVUE, "Soumettre a la revue"
    ),
    (S.EN_REVUE, S.ACTIVE): Transition(
        S.EN_REVUE, S.ACTIVE, "Approuver et activer", effect=_effect_start
    ),
    (S.EN_REVUE, S.DEMANDE): Transition(
        S.EN_REVUE, S.DEMANDE, "Renvoyer pour complement"
    ),
    (S.ACTIVE, S.SUSPENDUE): Transition(
        S.ACTIVE, S.SUSPENDUE, "Suspendre"
    ),
    (S.SUSPENDUE, S.ACTIVE): Transition(
        S.SUSPENDUE, S.ACTIVE, "Reprendre"
    ),
    (S.ACTIVE, S.CLOTUREE): Transition(
        S.ACTIVE, S.CLOTUREE, "Cloturer", effect=_effect_close
    ),
    (S.SUSPENDUE, S.CLOTUREE): Transition(
        S.SUSPENDUE, S.CLOTUREE, "Cloturer (depuis suspension)", effect=_effect_close
    ),
    (S.CLOTUREE, S.CERTIFIEE): Transition(
        S.CLOTUREE, S.CERTIFIEE, "Certifier", guard=_guard_certification
    ),
}


def allowed_targets(source: str):
    """Liste des etats cibles autorises depuis `source`."""
    return [t.target for (s, _), t in TRANSITIONS.items() if s == source]


def get_transition(source: str, target: str) -> Optional[Transition]:
    """Retourne la transition source->target si elle existe, sinon None."""
    return TRANSITIONS.get((source, target))
