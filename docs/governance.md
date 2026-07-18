# Gouvernance — Hirfa Junior

Politique d'accès, processus d'escalade et rétention des données.
Complète [roles_matrix.md](roles_matrix.md) et [risk_register.md](risk_register.md).

## 1. Politique d'accès

| Ressource | Apprenti | Maître | Coordinateur |
|-----------|----------|--------|--------------|
| Son profil / ses mentorats | ✅ | ✅ (les siens) | ✅ (tous) |
| Créer une demande | ✅ | — | ✅ |
| Recommandations + appariement | — | — | ✅ |
| Sessions | — | ✅ (les siens) | ✅ |
| Validation de compétences | demander | décider | décider |
| Transitions de cycle de vie | — | accepter/refuser | toutes |
| Dashboard / Métriques / Audit / Config | — | — | ✅ |
| Admin Django | — | — | ✅ |

Principes : **moindre privilège** (chacun voit son périmètre), **séparation des
pouvoirs** (le maître ne s'auto-attribue pas d'apprenti ; l'apprenti ne valide
pas ses compétences), **traçabilité** (toute action sensible journalisée).

Mise en œuvre : `apps/core/permissions.py` (helpers de rôle), gardes dans la
couche `services/`, refus via `core.services.deny()` (log `BLOCKED`).

## 2. Processus d'escalade

1. **Incident détecté** (abandon, action refusée, anomalie) → consigné
   automatiquement (`AuditLog`, `MentorshipEvent` type INCIDENT).
2. **Niveau 1 — Maître** : gère les incidents pédagogiques de ses mentorats
   (sessions, évaluations, signalement).
3. **Niveau 2 — Coordinateur** : alerté pour abandon (> seuil jours),
   suspensions, litiges ; décide des suspensions/clôtures ; valide les
   certifications.
4. **Niveau 3 — Responsable de programme** (hors périmètre applicatif) :
   saisi pour les cas graves (sécurité d'un mineur, conflit). Le journal d'audit
   fournit la chronologie complète (qui/quand/quoi).

Toute action d'escalade laisse une trace dans le journal d'audit (filtrable par
rôle, action, période) et est exportable (CSV) pour instruction.

## 3. Rétention des données

| Donnée | Durée de conservation (cible) | Justification |
|--------|-------------------------------|---------------|
| Profils & mentorats actifs | Durée du programme | Suivi pédagogique |
| Mentorats clôturés / certifiés | Archivés (ex. 3 ans) | Preuve de certification |
| Journal d'audit | Conservation longue (ex. 5 ans) | Redevabilité, conformité |
| Événements scellés (hash) | Idem mentorat | Intégrité historique |
| Tâches d'export (PDF) | Éphémère (purge après téléchargement) | Donnée recalculable |
| Données synthétiques de démo | Non applicable (jetables) | Aucune donnée réelle |

> Dans ce cadre académique, les durées sont **indicatives** ; aucune donnée
> réelle n'est conservée. En production, ces durées seraient alignées sur la loi
> tunisienne n° 2004-63 et le RGPD (cf. [ethics_statement.md](ethics_statement.md)).

## 4. Responsabilités

- **Coordinateur** : responsable de traitement de fait (décisions, accès, config).
- **Maître** : responsable du suivi pédagogique de ses apprentis.
- **Équipe technique** : intégrité du système, sauvegardes, mises à jour de
  sécurité, revue du registre des risques.

## 5. Revue & amélioration continue

- Revue du [registre des risques](risk_register.md) à chaque évolution majeure.
- Audit périodique de la **répartition régionale** (biais) et de la **précision
  des alertes** (page Métriques projet).
- Tests automatisés (permissions, gardes, performance) exécutés avant toute
  mise à jour.
