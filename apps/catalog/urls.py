from django.urls import path

from apps.catalog import views

app_name = "catalog"

urlpatterns = [
    path("competences/import/", views.skills_import, name="skills_import"),
]
