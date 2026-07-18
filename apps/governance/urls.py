from django.urls import path

from apps.governance import views

app_name = "governance"

urlpatterns = [
    path("tableau-de-bord/", views.dashboard, name="dashboard"),
    path("metriques/", views.project_metrics, name="project_metrics"),
    path("tableau-de-bord/export.csv", views.mentorships_export_csv,
         name="mentorships_export_csv"),
    path("audit/", views.audit_log, name="audit_log"),
    path("audit/export.csv", views.audit_export_csv, name="audit_export_csv"),
    path("config/matching/", views.matching_config, name="matching_config"),
]
