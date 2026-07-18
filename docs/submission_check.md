# Checklist finale de submission (PDF section 22)

| # | Critère | État | Preuve / emplacement |
|---|---------|------|----------------------|
| 1 | Problem statement explicite | ✅ | [problem_statement.md](problem_statement.md) |
| 2 | Definition of done satisfaite | ✅ | Livrables Phases 1-3 (ce dépôt) + tests verts |
| 3 | Scénario 1 implémenté + evidence d'échec | ✅ | `mentorship/` ; `evidence/screenshots/scenario1/`, `failures/01,04` |
| 4 | Scénario 2 implémenté + evidence d'échec | ✅ | `evidence/screenshots/scenario2/`, `failures/02,03` |
| 5 | 2 tracks avancés (Track A + Track E) | ✅ | [performance.md](performance.md), [ai_limitations.md](ai_limitations.md) |
| 6 | Rôles / permissions validés par tests | ✅ | `mentorship/test_permissions.py` → `permission_coverage.json` (12/12) |
| 7 | Dashboard et reports opérationnels | ✅ | `/gouvernance/tableau-de-bord/`, `/metriques/`, `/audit/` + exports CSV |
| 8 | README et commandes vérifiés | ✅ | [../README.md](../README.md), démarrage en 5 commandes |
| 9 | Éthique et limites documentées | ✅ | [ethics_statement.md](ethics_statement.md), [risk_register.md](risk_register.md), [ai_limitations.md](ai_limitations.md) |
| 10 | Travail individuel respecté | ✅ | Auteur unique ; aucune contribution externe |

## Vérifications techniques (rejouables)

| Vérification | Commande | Attendu |
|---|---|---|
| Migrations à jour | `python manage.py makemigrations --check --dry-run` | `No changes detected` |
| Système | `python manage.py check` | `0 issues` |
| Tests + couverture | `pytest` | 100 % verts, couverture ≥ 70 % |
| Démarrage | `migrate` + `loaddata demo` + `runserver` | App opérationnelle |
| Preuves | `python manage.py make_evidence` | `docs/evidence/` régénéré |

## Documents fournis (docs/)

problem_statement · roles_matrix · state_machine · data_dictionary ·
ethics_notes · performance · ai_limitations · risk_register · governance ·
ethics_statement · slides_outline · submission_check · evidence/ (pack complet).

## Inventaire des datasets / fixtures

- `fixtures/demo.json` — jeu synthétique complet (utilisateurs, métiers,
  compétences, profils, mentorats, sessions, recommandations, config).
- Régénération : `python manage.py seed_demo --flush` (+ `dumpdata`).
