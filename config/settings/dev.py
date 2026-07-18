"""
Settings de developpement.

Active par defaut (cf. manage.py / wsgi.py / asgi.py). DEBUG force a True et
hotes locaux autorises, pour que l'evaluateur puisse lancer le projet sans
configurer de .env.
"""

from .base import *  # noqa: F401,F403

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

# Emails affiches dans la console en dev (aucun envoi reel).
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
