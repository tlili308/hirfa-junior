# Performance & optimisation ORM — Hirfa Junior (Track A)

Objectif : éliminer les requêtes N+1 et indexer les colonnes filtrées/triées.
Toutes les mesures sont **reproductibles** via la capture de requêtes
(`django.test.utils.CaptureQueriesContext`) et **verrouillées par des tests**
(`apps/mentorship/test_performance.py`, `assertNumQueries`).

## Méthode de mesure

```python
from django.test.utils import CaptureQueriesContext
from django.db import connection
with CaptureQueriesContext(connection) as ctx:
    ...  # code mesuré
print(len(ctx.captured_queries))
```

Jeu de données : fixtures de démonstration (`loaddata demo` → 8 maîtres,
6 mentorats). Mesures effectuées le sur la base de dev SQLite.

## Les 3 cas de N+1 corrigés

### 1. Recommandation de maîtres (`services/matching.py` → `compute_recommendations`)

- **Avant** : `Master.objects.all()` puis, dans la boucle, `master.crafts.filter(...)`
  et `master.user` déclenchaient 1 requête par maître.
- **Après** : `select_related("user").prefetch_related("crafts")` + test
  d'appartenance du métier **en Python** sur les crafts préchargés.

| | Requêtes |
|---|---|
| Avant (naïf) | **16** |
| Après (optimisé) | **5** |

Le coût devient **constant** (indépendant du nombre de maîtres).

### 2. Liste des mentorats (`mentorship_list`)

- **Avant** : accès `m.apprentice.user`, `m.master.user`, `m.craft` par ligne.
- **Après** : `select_related("apprentice__user", "master__user", "craft")`.

| (6 mentorats) | Requêtes |
|---|---|
| Avant (naïf) | **31** |
| Après (optimisé) | **4** |

À N mentorats, le naïf croît en `1 + 5N` ; l'optimisé reste **constant**.

### 3. Timeline d'audit de la vue détail (`mentorship_detail` → `_audit_for`)

- **Avant** : `log.user` accédé par entrée → 1 requête par ligne.
- **Après** : `AuditLog.objects.filter(...).select_related("user")`.

| | Requêtes |
|---|---|
| Avant (naïf) | **4** |
| Après (optimisé) | **1** |

(Les vues détail préchargent aussi `events` (`select_related`) et `sessions`
(`prefetch_related("skills_worked")`).)

## Index ajoutés (migration)

| Modèle.champ | Index | Justification |
|---|---|---|
| `Mentorship.state` | `mentorship_state_idx` | Filtrage récurrent par état (listes, dashboard, KPIs). |
| `AuditLog.timestamp` | `auditlog_timestamp_idx` | Filtre par période + tri du journal d'audit, exports. |
| `SkillAcquisition.apprentice` | `acquisition_apprentice_idx` | Accès fréquent aux compétences acquises d'un apprenti. |

Migrations : `core.0002`, `mentorship.0003`, `skills.0002`.
(Les clés étrangères sont déjà indexées automatiquement par Django ; ces index
explicites ciblent des accès non couverts par les FK.)

## Verrouillage par tests

`apps/mentorship/test_performance.py` garantit que le nombre de requêtes reste
**borné et constant** quand le volume de données augmente — toute régression
N+1 fait échouer la CI.

```bash
pytest apps/mentorship/test_performance.py -v
```
