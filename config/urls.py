"""
Routage racine du projet Hirfa Junior.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView

from apps.accounts.views import home_redirect

# En-tetes de l'admin Django (identite du projet).
admin.site.site_header = "Hirfa Junior - Administration"
admin.site.site_title = "Hirfa Junior"
admin.site.index_title = "Gestion de la plateforme"

urlpatterns = [
    path("", home_redirect, name="home"),
    path("admin/", admin.site.urls),
    path("comptes/", include("apps.accounts.urls")),
    path("mentorat/", include("apps.mentorship.urls")),
    path("gouvernance/", include("apps.governance.urls")),
    path("catalogue/", include("apps.catalog.urls")),
    # API REST (DRF) + API navigable
    path("api/", include("apps.api.urls")),
    path("api-auth/", include("rest_framework.urls")),  # login pour l'API navigable
    # GraphQL (graphene-django) + interface GraphiQL
    path("graphql/", csrf_exempt(GraphQLView.as_view(graphiql=True))),
]
