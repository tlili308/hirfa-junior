"""
Couche de services du domaine « mentorship ».

Toute la logique metier vit ici ; les vues restent fines (orchestration + I/O).
Sous-modules :
- lifecycle  : machine a etats (transition unique, validee et journalisee)
- recommender: recommandation de maitres basee sur le graphe de competences (Track E)
- matching   : compatibilite (delegue au recommander)
- tracking   : sessions, adherence, detection d'abandon, eligibilite
- decisions  : creation de mentorat, decision maitre, validation de competences
- exports    : exports asynchrones (PDF) avec statut pollable

Les noms publics sont re-exportes pour un import stable :
    from apps.mentorship.services import transition, record_session, ...
"""

from apps.mentorship.services.lifecycle import transition

__all__ = ["transition"]
