"""
ViewSets DRF (lecture seule) avec contrôle d'accès PAR OPÉRATION et scoping par
rôle. Chaque endpoint applique les mêmes règles de permission que l'UID web.
"""

from rest_framework import filters, permissions, viewsets

from apps.api.serializers import (
    AuditLogSerializer,
    CraftSerializer,
    MentorshipSerializer,
    RecommendationSerializer,
    SessionSerializer,
    SkillSerializer,
)
from apps.catalog.models import Craft, Skill
from apps.core.constants import Role
from apps.core.models import AuditLog
from apps.core.permissions import has_role, is_coordinator
from apps.mentorship.models import MatchingRecommendation, Mentorship, Session


class IsCoordinator(permissions.BasePermission):
    """Accès réservé au coordinateur (gouvernance)."""

    message = "Accès réservé au coordinateur."

    def has_permission(self, request, view):
        return is_coordinator(request.user)


class CraftViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Craft.objects.all().order_by("name")
    serializer_class = CraftSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "region"]
    ordering_fields = ["name", "risk_level"]


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Skill.objects.select_related("craft").prefetch_related("prerequisites").order_by("name")
    serializer_class = SkillSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name"]


class MentorshipViewSet(viewsets.ReadOnlyModelViewSet):
    """Mentorats visibles selon le rôle (apprenti/maître = les siens)."""

    serializer_class = MentorshipSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["total_hours", "state"]

    def get_queryset(self):
        qs = Mentorship.objects.select_related(
            "apprentice__user", "master__user", "craft"
        )
        user = self.request.user
        if is_coordinator(user):
            pass
        elif has_role(user, Role.MAITRE_ARTISAN):
            qs = qs.filter(master__user=user)
        elif has_role(user, Role.APPRENTI):
            qs = qs.filter(apprentice__user=user)
        else:
            qs = qs.none()
        # Filtre contractuel optionnel : ?state=ACTIVE
        state = self.request.query_params.get("state")
        if state:
            qs = qs.filter(state=state)
        return qs


class SessionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Session.objects.select_related("mentorship")
        user = self.request.user
        if is_coordinator(user):
            return qs
        if has_role(user, Role.MAITRE_ARTISAN):
            return qs.filter(mentorship__master__user=user)
        if has_role(user, Role.APPRENTI):
            return qs.filter(mentorship__apprentice__user=user)
        return qs.none()


class RecommendationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MatchingRecommendation.objects.select_related("master__user").order_by("request", "rank")
    serializer_class = RecommendationSerializer
    permission_classes = [IsCoordinator]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").order_by("-timestamp")
    serializer_class = AuditLogSerializer
    permission_classes = [IsCoordinator]
    filter_backends = [filters.SearchFilter]
    search_fields = ["action", "reason"]
