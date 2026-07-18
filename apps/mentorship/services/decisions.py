"""
Decisions du workflow : creation de mentorat depuis une demande, decision du
maitre, demande et decision de validation de competence.

Chaque fonction applique les gardes de role/regle et journalise. Les refus
passent par services.deny() (log BLOCKED + RuleViolation lisible). C'est ici que
vivent plusieurs CAS D'ECHEC INJECTES (Scenarios 1 et 2).
"""

from django.utils import timezone

from apps.core.constants import (
    MentorshipState,
    RequestStatus,
    Role,
    ValidationStatus,
)
from apps.core.permissions import is_coordinator
from apps.core.services import deny, log_action
from apps.mentorship.models import (
    Mentorship,
    MentorshipRequest,
    SkillValidationRequest,
)
from apps.mentorship.services.lifecycle import transition
from apps.skills.models import SkillAcquisition


def create_mentorship_from_request(request: MentorshipRequest, master, *, actor,
                                   reason="", chosen_rank=None):
    """
    Cree un Mentorship a partir d'une demande + un maitre choisi, et le place
    en EN_REVUE. Reserve au coordinateur. La decision est TOUJOURS humaine.

    Override humain (Track E) : si le maitre retenu n'est pas la recommandation
    #1 (rang > 1, ou maitre hors liste), une RAISON est OBLIGATOIRE ; la
    decision est marquee comme override et journalisee.

    CAS D'ECHEC :
      - actor non coordinateur => refus ;
      - auto-mentorat (apprenti = maitre) => refus + log ;
      - override sans raison => refus + log.
    """
    if not is_coordinator(actor):
        deny(
            user=actor, action="MENTORSHIP_CREATE", target=request,
            message="Seul un coordinateur peut apparier une demande.",
        )

    # Garde anti auto-mentorat : un apprenti ne peut etre son propre maitre.
    if master.user_id == request.apprentice.user_id:
        deny(
            user=actor, action="MENTORSHIP_CREATE", target=request,
            message="Un apprenti ne peut pas etre son propre maitre.",
        )

    is_override = (chosen_rank is None) or (chosen_rank > 1)
    if is_override and not reason.strip():
        deny(
            user=actor, action="MENTORSHIP_OVERRIDE", target=request,
            message=(
                "Override humain : une raison est obligatoire pour retenir un "
                "maitre qui n'est pas la recommandation n°1."
            ),
        )

    mentorship = Mentorship.objects.create(
        apprentice=request.apprentice, master=master, craft=request.craft,
    )
    action = "MENTORSHIP_OVERRIDE" if is_override else "MENTORSHIP_CREATE"
    log_action(
        user=actor, action=action, target=mentorship,
        reason=(
            f"Demande #{request.id}, maitre {master}"
            + (f" (override, rang {chosen_rank}) : {reason}" if is_override
               else f" (recommandation #1){(' : ' + reason) if reason else ''}")
        ),
    )
    # Passage immediat en revue (le maitre devra ensuite accepter).
    transition(mentorship, MentorshipState.EN_REVUE, user=actor,
               reason="Appariement valide par le coordinateur")

    request.resulting_mentorship = mentorship
    request.status = RequestStatus.APPARIEE
    request.decided_by = actor
    request.decision_reason = reason
    request.decision_is_override = is_override
    request.save(update_fields=[
        "resulting_mentorship", "status", "decided_by", "decision_reason",
        "decision_is_override", "updated_at",
    ])
    return mentorship


def master_decision(mentorship: Mentorship, *, accept: bool, actor):
    """
    Le maitre accepte (=> ACTIVE) ou refuse (=> retour DEMANDE) un mentorat en
    revue. Reserve au maitre concerne (ou coordinateur).

    CAS D'ECHEC : un utilisateur qui n'est ni le maitre du mentorat ni
    coordinateur => refus + log.
    """
    is_the_master = (
        actor.role == Role.MAITRE_ARTISAN and actor.id == mentorship.master.user_id
    )
    if not (is_the_master or is_coordinator(actor)):
        deny(
            user=actor, action="MASTER_DECISION", target=mentorship,
            message="Seul le maitre concerne peut accepter ou refuser ce mentorat.",
        )

    if accept:
        transition(mentorship, MentorshipState.ACTIVE, user=actor,
                   reason="Maitre : accepte")
    else:
        transition(mentorship, MentorshipState.DEMANDE, user=actor,
                   reason="Maitre : refuse (retour en demande)")
    return mentorship


def request_skill_validation(mentorship: Mentorship, skill, *, actor):
    """
    L'apprenti demande la validation d'une competence travaillee.
    Reserve a l'apprenti du mentorat.
    """
    if not (actor.role == Role.APPRENTI and actor.id == mentorship.apprentice.user_id):
        deny(
            user=actor, action="SKILL_VALIDATION_REQUEST", target=mentorship,
            message="Seul l'apprenti concerne peut demander la validation d'une competence.",
        )

    validation, created = SkillValidationRequest.objects.get_or_create(
        mentorship=mentorship, skill=skill,
        defaults={"requested_by": actor, "status": ValidationStatus.EN_ATTENTE},
    )
    if not created:
        deny(
            user=actor, action="SKILL_VALIDATION_REQUEST", target=mentorship,
            message="Une demande existe deja pour cette competence.",
        )
    log_action(
        user=actor, action="SKILL_VALIDATION_REQUEST", target=mentorship,
        reason=f"Demande de validation : {skill}",
    )
    return validation


def decide_skill_validation(validation: SkillValidationRequest, *, approve: bool,
                            actor, note=""):
    """
    Le maitre (ou coordinateur) approuve/rejette une demande de validation.
    Une approbation cree la SkillAcquisition correspondante.

    CAS D'ECHEC INJECTE : l'apprenti tente de valider ses propres competences
    (actor apprenti ou actor == demandeur) => refus + log.
    """
    mentorship = validation.mentorship
    is_the_master = (
        actor.role == Role.MAITRE_ARTISAN and actor.id == mentorship.master.user_id
    )
    actor_is_requester = validation.requested_by_id == actor.id

    if actor.role == Role.APPRENTI or actor_is_requester or not (
        is_the_master or is_coordinator(actor)
    ):
        deny(
            user=actor, action="SKILL_VALIDATION_DECIDE", target=mentorship,
            message=(
                "Un apprenti ne peut pas valider ses propres competences : "
                "seul le maitre (ou le coordinateur) le peut."
            ),
        )

    if validation.status != ValidationStatus.EN_ATTENTE:
        deny(
            user=actor, action="SKILL_VALIDATION_DECIDE", target=mentorship,
            message="Cette demande de validation a deja ete traitee.",
        )

    validation.validated_by = actor
    validation.decided_at = timezone.now()
    validation.decision_note = note
    validation.status = (
        ValidationStatus.APPROUVEE if approve else ValidationStatus.REJETEE
    )
    validation.save()

    if approve:
        SkillAcquisition.objects.get_or_create(
            apprentice=mentorship.apprentice, skill=validation.skill,
            defaults={"acquired_on": timezone.now().date(), "validated_by": actor},
        )

    log_action(
        user=actor, action="SKILL_VALIDATION_DECIDE", target=mentorship,
        reason=f"{validation.skill} -> {validation.get_status_display()}",
    )
    return validation
