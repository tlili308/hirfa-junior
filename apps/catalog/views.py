"""Vues du catalogue : import CSV de competences (coordinateur)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.catalog.services.imports import import_skills_csv
from apps.core.permissions import is_coordinator
from apps.core.services import log_action
from apps.governance.forms import SkillImportForm


@login_required
def skills_import(request):
    """
    Import CSV de competences avec validation de schema et rapport des lignes
    rejetees (CAS D'ECHEC : schema invalide -> refus + rapport).
    """
    if not is_coordinator(request.user):
        messages.error(request, "Acces reserve au coordinateur.")
        return redirect("mentorship:mentorship_list")

    report = None
    if request.method == "POST":
        form = SkillImportForm(request.POST, request.FILES)
        if form.is_valid():
            report = import_skills_csv(form.cleaned_data["csv_file"])
            if report["schema_error"]:
                log_action(
                    user=request.user, action="SKILL_IMPORT",
                    reason=report["schema_error"], result="BLOCKED",
                )
                messages.error(request, report["schema_error"])
            else:
                log_action(
                    user=request.user, action="SKILL_IMPORT",
                    reason=(f"{report['created']} creees, "
                            f"{len(report['rejected'])} rejetees / {report['total']}"),
                )
                messages.success(
                    request,
                    f"{report['created']} competence(s) importee(s), "
                    f"{len(report['rejected'])} ligne(s) rejetee(s).",
                )
    else:
        form = SkillImportForm()
    return render(request, "catalog/skills_import.html", {"form": form, "report": report})
