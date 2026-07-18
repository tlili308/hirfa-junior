"""
Formulaires d'authentification et d'inscription.

La validation d'age des apprentis est appliquee a deux niveaux :
- ici (form) pour un message immediat et lisible a l'utilisateur ;
- dans CustomUser.clean() (modele) pour la robustesse cote serveur.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.accounts.validators import validate_apprentice_age
from apps.core.constants import Role


class CustomAuthenticationForm(AuthenticationForm):
    """Formulaire de connexion (username + mot de passe)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class SignUpForm(UserCreationForm):
    """
    Inscription publique. Le role est choisi a l'inscription ; si l'utilisateur
    s'inscrit comme apprenti, sa date de naissance est obligatoire et validee
    contre les bornes 16-24 ans.
    """

    email = forms.EmailField(required=True, label="Adresse e-mail")

    class Meta(UserCreationForm.Meta):
        from apps.accounts.models import CustomUser

        model = CustomUser
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "birth_date",
            "region",
            "phone",
        )
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["birth_date"].help_text = (
            "Requis pour les apprentis (16-24 ans)."
        )

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        birth_date = cleaned.get("birth_date")
        if role == Role.APPRENTI:
            try:
                validate_apprentice_age(birth_date)
            except forms.ValidationError as exc:
                # Rattache l'erreur au champ concerne pour un retour clair.
                self.add_error("birth_date", exc)
        return cleaned
