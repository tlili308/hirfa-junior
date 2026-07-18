from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Admin de l'utilisateur a roles, etendant l'admin Django standard."""

    list_display = ("username", "get_full_name", "role", "region", "is_staff", "is_active")
    list_filter = ("role", "region", "is_staff", "is_active")
    search_fields = ("username", "first_name", "last_name", "email")

    # Ajoute le bloc "Profil Hirfa" aux fieldsets herites d'UserAdmin.
    fieldsets = UserAdmin.fieldsets + (
        ("Profil Hirfa Junior", {"fields": ("role", "birth_date", "region", "phone")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Profil Hirfa Junior", {"fields": ("role", "birth_date", "region", "phone")}),
    )
