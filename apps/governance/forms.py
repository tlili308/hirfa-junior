"""Formulaires de gouvernance."""

from django import forms

from apps.governance.models import MatchingConfig


class MatchingConfigForm(forms.ModelForm):
    """Edition des seuils configurables par le coordinateur (exigence 8.1)."""

    class Meta:
        model = MatchingConfig
        fields = [
            "max_distance_km",
            "w_coverage", "w_proximity", "w_availability",
            "expected_sessions_per_month", "abandon_threshold_days",
            "min_hours_certification", "min_skills_certification",
            "weight_region", "weight_craft", "weight_skills", "weight_slots",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "form-control")


class SkillImportForm(forms.Form):
    """Upload d'un CSV de competences."""

    csv_file = forms.FileField(
        label="Fichier CSV",
        help_text="Colonnes : craft, name, level, prerequisites (optionnel).",
        widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv"}),
    )
