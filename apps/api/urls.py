"""Routage de l'API REST (DRF DefaultRouter → endpoints + API navigable)."""

from rest_framework.routers import DefaultRouter

from apps.api import views

app_name = "api"

router = DefaultRouter()
router.register("crafts", views.CraftViewSet, basename="craft")
router.register("skills", views.SkillViewSet, basename="skill")
router.register("mentorships", views.MentorshipViewSet, basename="mentorship")
router.register("sessions", views.SessionViewSet, basename="session")
router.register("recommendations", views.RecommendationViewSet, basename="recommendation")
router.register("audit", views.AuditLogViewSet, basename="audit")

urlpatterns = router.urls
