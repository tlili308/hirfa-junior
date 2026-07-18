"""
Vues d'authentification : connexion, deconnexion, inscription, profil.
"""

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView

from apps.accounts.forms import CustomAuthenticationForm, SignUpForm
from apps.core.constants import AuditResult
from apps.core.services import log_action


class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = CustomAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(user=self.request.user, action="LOGIN", target=self.request.user)
        return response


class CustomLogoutView(LogoutView):
    next_page = reverse_lazy("accounts:login")


class SignUpView(CreateView):
    """Inscription d'un nouvel utilisateur, puis connexion automatique."""

    form_class = SignUpForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        log_action(
            user=self.object,
            action="REGISTER",
            target=self.object,
            reason=f"Inscription role={self.object.role}",
            result=AuditResult.SUCCESS,
        )
        return response


@login_required
def profile_view(request):
    """Page de profil minimale (preuve que l'auth fonctionne pour chaque role)."""
    return render(request, "accounts/profile.html", {"user_obj": request.user})


def home_redirect(request):
    """Racine du site : profil si connecte, sinon page de connexion."""
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    return redirect("accounts:login")
