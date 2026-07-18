"""
Schéma GraphQL (graphene-django) — intégration avancée (Track C / critère F6).

Conception explicite des types et des resolvers, avec **autorisation par
resolver** : les données sensibles (mentorats) sont filtrées selon le rôle de
l'utilisateur authentifié ; le référentiel public (métiers, compétences) reste
consultable. Lecture seule (pas de mutations) pour rester sûr.
"""

import graphene
from graphene_django import DjangoObjectType

from apps.catalog.models import Craft, Skill
from apps.core.constants import Role
from apps.core.permissions import has_role, is_coordinator
from apps.mentorship.models import Mentorship


class CraftType(DjangoObjectType):
    risk_level_display = graphene.String()

    class Meta:
        model = Craft
        fields = ("id", "name", "region", "risk_level", "description", "skills")

    def resolve_risk_level_display(self, info):
        return self.get_risk_level_display()


class SkillType(DjangoObjectType):
    class Meta:
        model = Skill
        # `prerequisites` expose le GRAPHE de compétences via GraphQL.
        fields = ("id", "name", "craft", "level", "prerequisites")


class MentorshipType(DjangoObjectType):
    state_display = graphene.String()

    class Meta:
        model = Mentorship
        fields = ("id", "apprentice", "master", "craft", "state",
                  "total_hours", "start_date", "end_date")

    def resolve_state_display(self, info):
        return self.get_state_display()


class Query(graphene.ObjectType):
    """Requêtes en lecture. Les resolvers appliquent l'autorisation."""

    crafts = graphene.List(CraftType, description="Tous les métiers.")
    skills = graphene.List(SkillType, description="Toutes les compétences (avec prérequis).")
    skill = graphene.Field(SkillType, id=graphene.Int(required=True))
    mentorships = graphene.List(
        MentorshipType, state=graphene.String(),
        description="Mentorats visibles selon le rôle de l'utilisateur.",
    )

    def resolve_crafts(root, info):
        return Craft.objects.all().order_by("name")

    def resolve_skills(root, info):
        return Skill.objects.select_related("craft").prefetch_related("prerequisites")

    def resolve_skill(root, info, id):
        return Skill.objects.filter(pk=id).first()

    def resolve_mentorships(root, info, state=None):
        user = info.context.user
        if not user.is_authenticated:
            return Mentorship.objects.none()  # autorisation par resolver
        qs = Mentorship.objects.select_related(
            "apprentice__user", "master__user", "craft"
        )
        if is_coordinator(user):
            pass
        elif has_role(user, Role.MAITRE_ARTISAN):
            qs = qs.filter(master__user=user)
        elif has_role(user, Role.APPRENTI):
            qs = qs.filter(apprentice__user=user)
        else:
            qs = qs.none()
        if state:
            qs = qs.filter(state=state)
        return qs


schema = graphene.Schema(query=Query)
