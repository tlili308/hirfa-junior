"""
Settings de production (durcis).

Placeholder volontairement non deploye dans le cadre de l'examen : il documente
la separation des environnements et les bonnes pratiques de durcissement.
Toutes les valeurs sensibles DOIVENT venir du fichier .env (aucun secret en
clair dans le code).
"""

from .base import *  # noqa: F401,F403

DEBUG = False

# SECRET_KEY et ALLOWED_HOSTS sont obligatoires en prod : ils viennent de .env
# (cf. base.py). Aucune valeur par defaut permissive ici.

# Durcissement HTTPS / cookies.
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
