"""
Service de transition d'etat du mentorat.

transition() est le SEUL point d'entree pour changer l'etat d'un mentorat. Il
garantit a chaque appel :
  1. que la transition source->cible existe (sinon refus) ;
  2. que la garde eventuelle passe (regle bloquante, ex : 100 h) ;
  3. l'application des effets de bord (dates) ;
  4. la journalisation dans AuditLog (SUCCESS ou BLOCKED).
"""

from apps.core.constants import AuditResult
from apps.core.services import log_action
from apps.mentorship.states import TransitionError, get_transition


def transition(mentorship, target_state, *, user, reason=""):
    """
    Fait passer `mentorship` a `target_state`.

    Retourne le mentorat mis a jour. Leve TransitionError si la transition est
    interdite ou bloquee par une garde ; dans ce cas une entree AuditLog de
    resultat BLOCKED est enregistree avant la levee.
    """
    source = mentorship.state
    spec = get_transition(source, target_state)

    # 1. Transition inexistante dans la machine a etats.
    if spec is None:
        message = f"Transition interdite : {source} -> {target_state}."
        log_action(
            user=user,
            action=f"MENTORSHIP_TRANSITION:{source}->{target_state}",
            target=mentorship,
            reason=f"{reason} | {message}".strip(" |"),
            result=AuditResult.BLOCKED,
        )
        raise TransitionError(message)

    # 2. Garde (regle metier bloquante).
    if spec.guard is not None:
        blocking_message = spec.guard(mentorship)
        if blocking_message:
            log_action(
                user=user,
                action=f"MENTORSHIP_TRANSITION:{source}->{target_state}",
                target=mentorship,
                reason=f"{reason} | {blocking_message}".strip(" |"),
                result=AuditResult.BLOCKED,
            )
            raise TransitionError(blocking_message)

    # 3. Effet de bord puis changement d'etat.
    if spec.effect is not None:
        spec.effect(mentorship)
    mentorship.state = target_state
    mentorship.save()

    # 4. Journalisation du succes.
    log_action(
        user=user,
        action=f"MENTORSHIP_TRANSITION:{source}->{target_state}",
        target=mentorship,
        reason=reason or spec.label,
        result=AuditResult.SUCCESS,
    )
    return mentorship
