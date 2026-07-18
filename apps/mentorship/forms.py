"""Formulaires du mentorat (intake, sessions)."""

from django import forms

from apps.mentorship.models import MentorshipRequest, Session


class MentorshipRequestForm(forms.ModelForm):
    """Demande de mentorat creee par un apprenti (intake, Scenario 1)."""

    class Meta:
        model = MentorshipRequest
        fields = ["craft", "region", "availability"]
        widgets = {
            "availability": forms.TextInput(
                attrs={"placeholder": "ex : week-ends, apres-midi en semaine"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "form-control")


class SessionForm(forms.ModelForm):
    """Enregistrement d'une session par le maitre (Scenario 2)."""

    class Meta:
        model = Session
        fields = ["date", "hours", "skills_worked", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, mentorship=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Limite les competences proposees a celles du metier du mentorat.
        if mentorship is not None:
            self.fields["skills_worked"].queryset = (
                self.fields["skills_worked"].queryset.filter(craft=mentorship.craft)
            )
        for name, f in self.fields.items():
            if name != "skills_worked":
                f.widget.attrs.setdefault("class", "form-control")
