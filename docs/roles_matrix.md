# Matrice des rôles et permissions — Hirfa Junior

Trois rôles applicatifs (champ `CustomUser.role`, cf.
[`apps/core/constants.py`](../apps/core/constants.py)) :

| Code | Libellé | Description |
|------|---------|-------------|
| `APPRENTI` | Apprenti | Jeune 16-24 ans suivant un parcours. |
| `MAITRE_ARTISAN` | Maître artisan | Encadre des apprentis, valide des compétences. |
| `COORDINATEUR` | Coordinateur | Pilote et contrôle les parcours, certifie. |

## Matrice « qui peut quoi »

Légende : ✅ autorisé · 🟡 autorisé sur son propre périmètre · ❌ interdit.

| Action | Apprenti | Maître | Coordinateur |
|--------|:--------:|:------:|:------------:|
| S'inscrire / se connecter | ✅ | ✅ | ✅ |
| Consulter le catalogue des métiers/compétences | ✅ | ✅ | ✅ |
| Créer une **demande** de mentorat | 🟡 (le sien) | 🟡 (ses places) | ✅ |
| **Soumettre** à la revue (`DEMANDE → EN_REVUE`) | 🟡 | 🟡 | ✅ |
| **Approuver / activer** (`EN_REVUE → ACTIVE`) | ❌ | ❌ | ✅ |
| **Renvoyer** une demande (`EN_REVUE → DEMANDE`) | ❌ | ❌ | ✅ |
| Consigner une **session / évaluation** | ❌ | 🟡 (ses mentorats) | ✅ |
| Déclarer un **incident** | 🟡 | 🟡 | ✅ |
| **Suspendre / reprendre** | ❌ | 🟡 (demande) | ✅ |
| **Clôturer** (`ACTIVE → CLÔTURÉE`) | ❌ | ❌ | ✅ |
| **Certifier** (`CLÔTURÉE → CERTIFIÉE`, ≥ 100 h) | ❌ | ❌ | ✅ |
| **Valider** une compétence acquise | ❌ | ✅ | ✅ |
| Escalader (signaler au coordinateur) | ✅ | ✅ | — |
| Consulter le **journal d'audit** | ❌ | ❌ | ✅ |
| Accès **admin Django** | ❌* | ❌* | ✅ |

\* En phase 1, trois comptes de test sont superusers pour faciliter
l'évaluation (voir README). En production, seul le coordinateur serait `staff`.

## Synthèse par verbe métier

- **Créer** une demande : apprenti / maître (périmètre propre) ou coordinateur.
- **Valider** une compétence : maître ou coordinateur.
- **Escalader** un incident : tout le monde vers le coordinateur.
- **Clôturer / Certifier** : coordinateur exclusivement.

## Traduction technique

- Helpers de rôle : [`apps/core/permissions.py`](../apps/core/permissions.py)
  (`has_role`, `is_coordinator`, `RoleRequiredMixin`).
- Les transitions d'état sensibles passent toutes par
  [`apps/mentorship/services.py`](../apps/mentorship/services.py) qui journalise
  l'auteur (rôle inclus via l'utilisateur), l'horodatage et la raison.
- Les contraintes de périmètre fines (vues dédiées par rôle) seront étoffées en
  phase 2 ; la phase 1 pose les helpers et la traçabilité.
