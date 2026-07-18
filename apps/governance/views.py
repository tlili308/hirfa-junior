"""
Vues de gouvernance : dashboard (5 KPIs), journal d'audit filtrable,
configuration du matching, exports CSV.
Toutes reservees au coordinateur.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.core.constants import MentorshipState, RiskLevel, Role, TunisianRegion
from apps.core.exports import audit_csv_response, mentorships_csv_response
from apps.core.models import AuditLog
from apps.core.permissions import is_coordinator
from apps.catalog.models import Craft
from apps.governance import kpis, metrics
from apps.governance.forms import MatchingConfigForm
from apps.governance.models import MatchingConfig
from apps.mentorship.models import Mentorship


def _coordinator_required(request):
    if not is_coordinator(request.user):
        messages.error(request, "Acces reserve au coordinateur.")
        return False
    return True


@login_required
def dashboard(request):
    """Tableau de bord : 5 KPIs calcules depuis la base."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    return render(request, "governance/dashboard.html", {
        "kpis": kpis.all_kpis(),
        "charts": kpis.dashboard_charts(),
    })


@login_required
def project_metrics(request):
    """Page « Metriques projet » : 6 metriques d'evaluation live (PDF section 10)."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    return render(request, "governance/metrics.html", {"metrics": metrics.all_metrics()})


def _filtered_mentorships(request):
    qs = Mentorship.objects.select_related("apprentice__user", "master__user", "craft")
    f = {k: request.GET.get(k, "") for k in ("state", "region", "craft", "risk")}
    if f["state"]:
        qs = qs.filter(state=f["state"])
    if f["region"]:
        qs = qs.filter(apprentice__region=f["region"])
    if f["craft"]:
        qs = qs.filter(craft_id=f["craft"])
    if f["risk"]:
        qs = qs.filter(craft__risk_level=f["risk"])
    return qs, f


@login_required
def mentorships_export_csv(request):
    """Export CSV des mentorats filtres (depuis le dashboard / la liste)."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    qs, _ = _filtered_mentorships(request)
    return mentorships_csv_response(qs)


@login_required
def audit_log(request):
    """Journal d'audit filtrable par role, action et periode."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    qs = AuditLog.objects.select_related("user")

    f_role = request.GET.get("role", "")
    f_action = request.GET.get("action", "")
    f_from = request.GET.get("from", "")
    f_to = request.GET.get("to", "")
    if f_role:
        qs = qs.filter(user__role=f_role)
    if f_action:
        qs = qs.filter(action__icontains=f_action)
    if f_from:
        qs = qs.filter(timestamp__date__gte=f_from)
    if f_to:
        qs = qs.filter(timestamp__date__lte=f_to)

    context = {
        "logs": qs[:300],
        "roles": Role.choices,
        "filters": {"role": f_role, "action": f_action, "from": f_from, "to": f_to},
    }
    return render(request, "governance/audit_log.html", context)


@login_required
def audit_export_csv(request):
    """Export CSV du journal d'audit filtre."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    qs = AuditLog.objects.select_related("user")
    f_role = request.GET.get("role", "")
    f_action = request.GET.get("action", "")
    f_from = request.GET.get("from", "")
    f_to = request.GET.get("to", "")
    if f_role:
        qs = qs.filter(user__role=f_role)
    if f_action:
        qs = qs.filter(action__icontains=f_action)
    if f_from:
        qs = qs.filter(timestamp__date__gte=f_from)
    if f_to:
        qs = qs.filter(timestamp__date__lte=f_to)
    return audit_csv_response(qs)


@login_required
def matching_config(request):
    """Edition des seuils du matching (distance max, poids, seuils certif.)."""
    if not _coordinator_required(request):
        return redirect("mentorship:mentorship_list")
    config = MatchingConfig.load()
    if request.method == "POST":
        form = MatchingConfigForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, "Configuration du matching mise a jour.")
            return redirect("governance:matching_config")
    else:
        form = MatchingConfigForm(instance=config)
    return render(request, "governance/matching_config.html", {"form": form})
