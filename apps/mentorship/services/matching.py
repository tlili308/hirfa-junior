"""
Compatibilite : le « matching » de l'intake delegue desormais au recommandeur
base sur le graphe de competences (Track E). Ce module reste comme point
d'entree stable (`from apps.mentorship.services.matching import ...`).
"""

from apps.mentorship.services.recommender import (  # noqa: F401
    compute_recommendations,
    recommend_and_store,
)
