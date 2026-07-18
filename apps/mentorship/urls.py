from django.urls import path

from apps.mentorship import views

app_name = "mentorship"

urlpatterns = [
    # Scenario 1 : intake & matching
    path("demande/nouvelle/", views.request_create, name="request_create"),
    path("demandes/", views.request_list, name="request_list"),
    path("demande/<int:pk>/", views.request_detail, name="request_detail"),
    path("demande/<int:pk>/choisir/<int:master_id>/",
         views.request_choose_master, name="request_choose_master"),

    # Cycle de vie
    path("", views.mentorship_list, name="mentorship_list"),
    path("<int:pk>/", views.mentorship_detail, name="mentorship_detail"),
    path("<int:pk>/transition/", views.mentorship_transition, name="transition"),
    path("<int:pk>/decision-maitre/", views.master_decision_view, name="master_decision"),
    path("<int:pk>/convention.pdf", views.convention_pdf, name="convention_pdf"),
    path("<int:pk>/convention/async/", views.convention_async_start, name="convention_async"),
    path("export/<int:job_id>/", views.export_status, name="export_status"),
    path("export/<int:job_id>/status.json", views.export_status_json, name="export_status_json"),
    path("export/<int:job_id>/download/", views.export_download, name="export_download"),

    # Scenario 2 : sessions & validation
    path("<int:pk>/session/nouvelle/", views.session_create, name="session_create"),
    path("session/<int:pk>/modifier/", views.session_edit, name="session_edit"),
    path("<int:pk>/competence/<int:skill_id>/demander/",
         views.skill_validation_request, name="skill_validation_request"),
    path("validation/<int:validation_id>/decider/",
         views.skill_validation_decide, name="skill_validation_decide"),
]
