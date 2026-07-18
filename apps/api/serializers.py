"""
Serializers DRF (contrats d'API explicites). Lecture seule : l'API expose les
données de façon contractuelle pour les intégrations et le monitoring.
"""

from rest_framework import serializers

from apps.catalog.models import Craft, Skill
from apps.core.models import AuditLog
from apps.mentorship.models import MatchingRecommendation, Mentorship, Session


class CraftSerializer(serializers.ModelSerializer):
    risk_level_display = serializers.CharField(source="get_risk_level_display", read_only=True)
    region_display = serializers.CharField(source="get_region_display", read_only=True)

    class Meta:
        model = Craft
        fields = ["id", "name", "region", "region_display", "risk_level",
                  "risk_level_display", "description"]


class SkillSerializer(serializers.ModelSerializer):
    craft_name = serializers.CharField(source="craft.name", read_only=True)
    prerequisites = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    class Meta:
        model = Skill
        fields = ["id", "name", "craft", "craft_name", "level", "prerequisites"]


class MentorshipSerializer(serializers.ModelSerializer):
    apprentice = serializers.StringRelatedField()
    master = serializers.StringRelatedField()
    craft = serializers.StringRelatedField()
    state_display = serializers.CharField(source="get_state_display", read_only=True)

    class Meta:
        model = Mentorship
        fields = ["id", "apprentice", "master", "craft", "state", "state_display",
                  "total_hours", "start_date", "end_date"]


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ["id", "mentorship", "date", "hours", "notes", "is_locked"]


class RecommendationSerializer(serializers.ModelSerializer):
    master = serializers.StringRelatedField()

    class Meta:
        model = MatchingRecommendation
        fields = ["id", "request", "rank", "master", "score", "distance_km",
                  "covered_skills", "uncovered_skills", "rule_breakdown", "explanation"]


class AuditLogSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField()
    role = serializers.CharField(source="user.get_role_display", read_only=True, default="")

    class Meta:
        model = AuditLog
        fields = ["id", "timestamp", "user", "role", "action", "result", "reason"]
