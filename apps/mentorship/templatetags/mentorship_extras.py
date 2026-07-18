"""Filtres de template utilitaires pour le mentorat."""

from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    """Acces a mapping[key] depuis un template (cle dynamique)."""
    if mapping is None:
        return None
    return mapping.get(key)
