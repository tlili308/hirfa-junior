"""
Vues du mentorat (Django Templates, pas de SPA).

Scenario 1 : intake -> recommandations explicables -> appariement -> decision
maitre -> convention PDF.
Scenario 2 : sessions -> adherence -> validation de competences -> certification.

Les refus controles (RuleViolation, TransitionError) sont transformes en
messages UI lisibles ; ils ont deja ete journalises cote service.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Craft, Skill
from apps.core.constants import JobStatus, MentorshipState, RiskLevel, TunisianRegion
from apps.core.exceptions import RuleViolation
from apps.core.exports import convention_pdf_response
from apps.core.jobs import start_export
from apps.core.models import AuditLog, ExportJob
from apps.core.permissions import has_role, is_apprentice, is_coordinator
from apps.core.constants import Role
from apps.mentorship.forms import MentorshipRequestForm, SessionForm
from apps.mentorship.services import decisions, tracking
from apps.mentorship.services.matching import recommend_and_store
from apps.mentorship.models import (
    Mentorship,
    MentorshipRequest,
    Session,
    SkillValidationRequest,
)
from apps.mentorship.services import transition
from apps.mentorship.states import TransitionError, get_transition


def _audit_for(obj):
    """Journal d'audit cible sur un objet (via GenericForeignKey)."""
    ct = ContentType.objects.get_for_model(type(obj))
    return AuditLog.objects.filter(target_type=ct, target_id=obj.id)


# ======================================================================= #
# SCENARIO 1 — intake & matching
# ======================================================================= #
@login_required
def request_create(request):
    """Un apprenti cree une demande de mentorat (intake)."""
    if not is_apprentice(request.user):
        messages.error(request, "Seul un apprenti peut creer une demande de mentorat.")
        return redirect("mentorship:mentorship_list")

    apprentice = request.user.apprentice_profile
    if request.method == "POST":
        form = MentorshipRequestForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.apprentice = apprentice
            req.save()
            recs = recommend_and_store(req)
            messages.success(
                request,
                f"Demande creee. {len(recs)} maitre(s) recommande(s).",
            )
            return redirect("mentorship:request_detail", pk=req.pk)
    else:
        form = MentorshipRequestForm(initial={"region": apprentice.region})
    return render(request, "mentorship/request_form.html", {"form": form})


@login_required
def request_list(request):
    """Liste des demandes (coordinateur)."""
    if not is_coordinator(request.user):
        messages.error(request, "Acces reserve au coordinateur.")
        return redirect("mentorship:mentorship_list")
    requests = MentorshipRequest.objects.select_related("apprentice__user", "craft")
    return render(request, "mentorship/request_list.html", {"requests": requests})


@login_required
def request_detail(request, pk):
    """Detail d'une demande + recommandations priorisees et explicables."""
    req = get_object_or_404(
        MentorshipRequest.objects.select_related("apprentice__user", "craft"), pk=pk
    )
    if not (is_coordinator(request.user) or req.apprentice.user_id == request.user.id):
        messages.error(request, "Acces non autorise a cette demande.")
        return redirect("mentorship:mentorship_list")
    recommendations = req.recommendations.select_related("master__user")
    return render(request, "mentorship/request_detail.html", {
        "req": req,
        "recommendations": recommendations,
        "can_choose": is_coordinator(request.user),
    })


@login_required
@require_POST
def request_choose_master(request, pk, master_id):
    """Le coordinateur retient un maitre -> cree le mentorat (EN_REVUE)."""
    req = get_object_or_404(MentorshipRequest, pk=pk)
    from apps.skills.models import Master

    master = get_object_or_404(Master, pk=master_id)
    rec = req.recommendations.filter(master=master).first()
    chosen_rank = rec.rank if rec else None
    reason = request.POST.get("reason", "")
    try:
        mentorship = decisions.create_mentorship_from_request(
            req, master, actor=request.user, reason=reason, chosen_rank=chosen_rank,
        )
    except (RuleViolation, TransitionError) as exc:
        messages.error(request, f"Action refusee : {exc}")
        return redirect("mentorship:request_detail", pk=pk)
    messages.success(request, "Mentorat cree et place en revue.")
    return redirect("mentorship:mentorship_detail", pk=mentorship.pk)


# ======================================================================= #
# Cycle de vie & liste
# ======================================================================= #
@login_required
def mentorship_list(request):
    """Liste filtrable : statut, region, metier, niveau de risque."""
    qs = Mentorship.objects.select_related(
        "apprentice__user", "master__user", "craft"
    )

    # Restriction de perimetre selon le role.
    if is_apprentice(request.user):
        qs = qs.filter(apprentice__user=request.user)
    elif has_role(request.user, Role.MAITRE_ARTISAN):
        qs = qs.filter(master__user=request.user)

    f_state = request.GET.get("state", "")
    f_region = request.GET.get("region", "")
    f_craft = request.GET.get("craft", "")
    f_risk = request.GET.get("risk", "")
    if f_state:
        qs = qs.filter(state=f_state)
    if f_region:
        qs = qs.filter(apprentice__region=f_region)
    if f_craft:
        qs = qs.filter(craft_id=f_craft)
    if f_risk:
        qs = qs.filter(craft__risk_level=f_risk)

    context = {
        "mentorships": qs,
        "states": MentorshipState.choices,
        "regions": TunisianRegion.choices,
        "crafts": Craft.objects.all(),
        "risks": RiskLevel.choices,
        "filters": {"state": f_state, "region": f_region, "craft": f_craft, "risk": f_risk},
    }
    return render(request, "mentorship/mentorship_list.html", context)


@login_required
def mentorship_detail(request, pk):
    """Detail + timeline complete (qui/quand/quoi) + adherence + eligibilite."""
    m = get_object_or_404(
        Mentorship.objects.select_related("apprentice__user", "master__user", "craft"),
        pk=pk,
    )
    audit = _audit_for(m).select_related("user")[:100]
    eligibility = tracking.certification_eligibility(m)
    adherence = tracking.compute_adherence(m)

    # Competences du metier + statut de validation pour l'apprenti.
    craft_skills = Skill.objects.filter(craft=m.craft)
    validations = {v.skill_id: v for v in m.skill_validations.all()}

    context = {
        "m": m,
        "audit": audit,
        "events": m.events.select_related("created_by"),
        "sessions": m.sessions.prefetch_related("skills_worked"),
        "allowed_targets": m.allowed_targets(),
        "eligibility": eligibility,
        "adherence": adherence,
        "craft_skills": craft_skills,
        "validations": validations,
        "is_the_master": (
            request.user.is_authenticated
            and request.user.id == m.master.user_id
        ),
        "is_the_apprentice": (
            request.user.is_authenticated
            and request.user.id == m.apprentice.user_id
        ),
        "is_coordinator": is_coordinator(request.user),
    }
    return render(request, "mentorship/mentorship_detail.html", context)


@login_required
@require_POST
def mentorship_transition(request, pk):
    """Applique une transition d'etat (cible passee en POST 'target')."""
    m = get_object_or_404(Mentorship, pk=pk)
    target = request.POST.get("target", "")
    reason = request.POST.get("reason", "") or "Transition via UI"

    # Garde de role minimale : seul le coordinateur pilote les transitions de
    # cycle de vie depuis cette vue (l'acceptation maitre a sa propre vue).
    if not is_coordinator(request.user):
        messages.error(request, "Seul le coordinateur peut effectuer cette transition.")
        return redirect("mentorship:mentorship_detail", pk=pk)

    if get_transition(m.state, target) is None:
        messages.error(request, f"Transition {m.state} -> {target} inexistante.")
        return redirect("mentorship:mentorship_detail", pk=pk)

    try:
        transition(m, target, user=request.user, reason=reason)
        messages.success(request, f"Transition vers {target} effectuee.")
    except TransitionError as exc:
        messages.error(request, f"Transition refusee : {exc}")
    return redirect("mentorship:mentorship_detail", pk=pk)


@login_required
@require_POST
def master_decision_view(request, pk):
    """Le maitre accepte ou refuse un mentorat en revue."""
    m = get_object_or_404(Mentorship, pk=pk)
    accept = request.POST.get("decision") == "accept"
    try:
        decisions.master_decision(m, accept=accept, actor=request.user)
        messages.success(
            request, "Mentorat active." if accept else "Mentorat renvoye en demande."
        )
    except (RuleViolation, TransitionError) as exc:
        messages.error(request, f"Action refusee : {exc}")
    return redirect("mentorship:mentorship_detail", pk=pk)


@login_required
def convention_pdf(request, pk):
    """Telecharge la convention de mentorat en PDF."""
    m = get_object_or_404(Mentorship, pk=pk)
    if not (
        is_coordinator(request.user)
        or request.user.id in (m.master.user_id, m.apprentice.user_id)
    ):
        messages.error(request, "Acces non autorise a ce document.")
        return redirect("mentorship:mentorship_detail", pk=pk)
    return convention_pdf_response(m)


def _can_access_mentorship_doc(user, m):
    return is_coordinator(user) or user.id in (m.master.user_id, m.apprentice.user_id)


@login_required
@require_POST
def convention_async_start(request, pk):
    """Lance la generation PDF de la convention en arriere-plan (Track A)."""
    m = get_object_or_404(Mentorship, pk=pk)
    if not _can_access_mentorship_doc(request.user, m):
        messages.error(request, "Acces non autorise a ce document.")
        return redirect("mentorship:mentorship_detail", pk=pk)
    job = start_export(user=request.user, mentorship=m)
    messages.success(request, "Generation de la convention lancee en arriere-plan.")
    return redirect("mentorship:export_status", job_id=job.id)


@login_required
def export_status(request, job_id):
    """Page de statut d'un export, auto-rafraichie jusqu'a la fin (pollable)."""
    job = get_object_or_404(ExportJob, pk=job_id)
    if not (is_coordinator(request.user) or job.user_id == request.user.id):
        messages.error(request, "Acces non autorise a cette tache.")
        return redirect("mentorship:mentorship_list")
    return render(request, "mentorship/export_status.html", {"job": job})


@login_required
def export_status_json(request, job_id):
    """API JSON de statut (pollable par un client)."""
    job = get_object_or_404(ExportJob, pk=job_id)
    if not (is_coordinator(request.user) or job.user_id == request.user.id):
        return JsonResponse({"error": "forbidden"}, status=403)
    return JsonResponse({
        "id": job.id,
        "status": job.status,
        "finished": job.is_finished,
        "error": job.error,
    })


@login_required
def export_download(request, job_id):
    """Telecharge le resultat d'un export termine."""
    job = get_object_or_404(ExportJob, pk=job_id)
    if not (is_coordinator(request.user) or job.user_id == request.user.id):
        messages.error(request, "Acces non autorise a ce document.")
        return redirect("mentorship:mentorship_list")
    if job.status != JobStatus.DONE or not job.result:
        messages.error(request, "Export non disponible (en cours ou echoue).")
        return redirect("mentorship:export_status", job_id=job.id)
    response = HttpResponse(bytes(job.result), content_type=job.content_type)
    response["Content-Disposition"] = f'attachment; filename="{job.filename}"'
    return response


# ======================================================================= #
# SCENARIO 2 — sessions & validation de competences
# ======================================================================= #
@login_required
def session_create(request, pk):
    """Le maitre enregistre une session."""
    m = get_object_or_404(Mentorship, pk=pk)
    if not (request.user.id == m.master.user_id or is_coordinator(request.user)):
        messages.error(request, "Seul le maitre concerne peut enregistrer une session.")
        return redirect("mentorship:mentorship_detail", pk=pk)

    if request.method == "POST":
        form = SessionForm(request.POST, mentorship=m)
        if form.is_valid():
            tracking.record_session(
                m,
                date=form.cleaned_data["date"],
                hours=form.cleaned_data["hours"],
                skills=form.cleaned_data["skills_worked"],
                notes=form.cleaned_data["notes"],
                user=request.user,
            )
            messages.success(request, "Session enregistree.")
            return redirect("mentorship:mentorship_detail", pk=pk)
    else:
        form = SessionForm(mentorship=m)
    return render(request, "mentorship/session_form.html", {"form": form, "m": m})


@login_required
def session_edit(request, pk):
    """Modifie une session (refuse si figee, > 7 jours)."""
    session = get_object_or_404(Session.objects.select_related("mentorship"), pk=pk)
    m = session.mentorship
    if not (request.user.id == m.master.user_id or is_coordinator(request.user)):
        messages.error(request, "Seul le maitre concerne peut modifier cette session.")
        return redirect("mentorship:mentorship_detail", pk=m.pk)

    if session.is_locked:
        messages.error(
            request,
            "Session figee (creee il y a plus de 7 jours) : modification refusee.",
        )
        return redirect("mentorship:mentorship_detail", pk=m.pk)

    if request.method == "POST":
        form = SessionForm(request.POST, instance=session, mentorship=m)
        if form.is_valid():
            try:
                form.save()
                m.recompute_hours()
                m.save(update_fields=["total_hours", "updated_at"])
                messages.success(request, "Session modifiee.")
            except Exception as exc:
                messages.error(request, f"Modification refusee : {exc}")
            return redirect("mentorship:mentorship_detail", pk=m.pk)
    else:
        form = SessionForm(instance=session, mentorship=m)
    return render(request, "mentorship/session_form.html",
                  {"form": form, "m": m, "editing": True})


@login_required
@require_POST
def skill_validation_request(request, pk, skill_id):
    """L'apprenti demande la validation d'une competence."""
    m = get_object_or_404(Mentorship, pk=pk)
    skill = get_object_or_404(Skill, pk=skill_id)
    try:
        decisions.request_skill_validation(m, skill, actor=request.user)
        messages.success(request, f"Validation demandee pour « {skill} ».")
    except RuleViolation as exc:
        messages.error(request, f"Demande refusee : {exc}")
    return redirect("mentorship:mentorship_detail", pk=pk)


@login_required
@require_POST
def skill_validation_decide(request, validation_id):
    """Le maitre approuve ou rejette une demande de validation."""
    validation = get_object_or_404(
        SkillValidationRequest.objects.select_related("mentorship"), pk=validation_id
    )
    approve = request.POST.get("decision") == "approve"
    note = request.POST.get("note", "")
    try:
        decisions.decide_skill_validation(
            validation, approve=approve, actor=request.user, note=note
        )
        messages.success(request, "Decision enregistree.")
    except RuleViolation as exc:
        messages.error(request, f"Action refusee : {exc}")
    return redirect("mentorship:mentorship_detail", pk=validation.mentorship_id)
