"""
Admin du mentorat.

Les transitions d'etat sont exposees comme ACTIONS d'admin : selectionner un ou
plusieurs mentorats puis choisir l'action. Chaque action passe par le service
transition() (validation + journalisation), donc les regles bloquantes (ex : 100 h
avant certification) s'appliquent aussi depuis l'admin. C'est le moyen de tester
les transitions manuellement (livrable Phase 1).
"""

from django.contrib import admin, messages

from apps.core.constants import MentorshipState
from apps.mentorship.models import (
    MatchingRecommendation,
    Mentorship,
    MentorshipEvent,
    MentorshipRequest,
    Session,
    SkillValidationRequest,
)
from apps.mentorship.services import transition
from apps.mentorship.states import TransitionError


class MentorshipEventInline(admin.TabularInline):
    model = MentorshipEvent
    extra = 0
    can_delete = False
    fields = ("event_type", "date", "content", "created_by", "immutable_hash")
    readonly_fields = ("immutable_hash",)

    def has_change_permission(self, request, obj=None):
        return False  # evenements immuables


def _make_transition_action(target_state, short_description):
    """Fabrique une action d'admin qui transite les mentorats vers target_state."""

    def action(modeladmin, request, queryset):
        ok, ko = 0, 0
        for mentorship in queryset:
            try:
                transition(
                    mentorship,
                    target_state,
                    user=request.user,
                    reason="Transition via admin",
                )
                ok += 1
            except TransitionError as exc:
                ko += 1
                messages.warning(request, f"{mentorship} : {exc}")
        if ok:
            messages.success(request, f"{ok} mentorat(s) transite(s) vers {target_state}.")
        if ko:
            messages.error(request, f"{ko} transition(s) refusee(s) (voir details).")

    action.short_description = short_description
    action.__name__ = f"transition_to_{target_state.lower()}"
    return action


@admin.register(Mentorship)
class MentorshipAdmin(admin.ModelAdmin):
    list_display = ("apprentice", "master", "craft", "state", "total_hours", "start_date", "end_date")
    list_filter = ("state", "craft")
    search_fields = ("apprentice__user__username", "master__user__username")
    autocomplete_fields = ("apprentice", "master", "craft")
    readonly_fields = ("state",)  # l'etat ne se modifie que via les actions
    inlines = [MentorshipEventInline]

    actions = [
        _make_transition_action(MentorshipState.EN_REVUE, "1. Soumettre a la revue (-> EN_REVUE)"),
        _make_transition_action(MentorshipState.ACTIVE, "2. Approuver / Reprendre (-> ACTIVE)"),
        _make_transition_action(MentorshipState.SUSPENDUE, "3. Suspendre (-> SUSPENDUE)"),
        _make_transition_action(MentorshipState.CLOTUREE, "4. Cloturer (-> CLOTUREE)"),
        _make_transition_action(MentorshipState.CERTIFIEE, "5. Certifier (-> CERTIFIEE, >= 100h)"),
    ]


@admin.register(MentorshipEvent)
class MentorshipEventAdmin(admin.ModelAdmin):
    list_display = ("mentorship", "event_type", "date", "created_by", "integrity_ok")
    list_filter = ("event_type", "date")
    search_fields = ("content",)
    autocomplete_fields = ("mentorship", "created_by")
    readonly_fields = ("immutable_hash",)

    @admin.display(boolean=True, description="integrite")
    def integrity_ok(self, obj):
        return obj.verify_integrity()

    def has_change_permission(self, request, obj=None):
        # On autorise la consultation/ajout mais pas la modification (immuable).
        return obj is None


@admin.register(MentorshipRequest)
class MentorshipRequestAdmin(admin.ModelAdmin):
    list_display = ("apprentice", "craft", "region", "status", "resulting_mentorship")
    list_filter = ("status", "region", "craft")
    search_fields = ("apprentice__user__username",)
    autocomplete_fields = ("apprentice", "craft", "resulting_mentorship")


@admin.register(MatchingRecommendation)
class MatchingRecommendationAdmin(admin.ModelAdmin):
    list_display = ("request", "rank", "master", "score", "distance_km")
    list_filter = ("master",)
    search_fields = ("master__user__username",)


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("mentorship", "date", "hours", "created_by", "is_locked")
    list_filter = ("date",)
    autocomplete_fields = ("mentorship", "created_by")
    filter_horizontal = ("skills_worked",)

    @admin.display(boolean=True, description="figee (>7j)")
    def is_locked(self, obj):
        return obj.is_locked


@admin.register(SkillValidationRequest)
class SkillValidationRequestAdmin(admin.ModelAdmin):
    list_display = ("mentorship", "skill", "status", "requested_by", "validated_by")
    list_filter = ("status",)
    autocomplete_fields = ("mentorship", "skill", "requested_by", "validated_by")
