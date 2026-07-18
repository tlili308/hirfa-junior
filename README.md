# Hirfa Junior — plateforme de mentorat artisanal tunisien

> Projet d'examen Django — **SESAME University 2025-2026**
> Thème imposé : *« Tunisian Hope and Future for Children and Youth »*
> Travail **individuel** · Données **100 % synthétiques**

Hirfa Junior met en relation des **apprentis (16-24 ans)** avec des **maîtres
artisans** pour transmettre des métiers menacés (poterie, tissage, ferronnerie,
vannerie, mosaïque, maroquinerie). La plateforme gère le cycle de vie complet du
mentorat avec une machine à états tracée, une aide à la décision **explicable**,
un tableau de bord et une gouvernance documentée.

---

## 1. Vue d'ensemble

| Capacité | Description |
|----------|-------------|
| **3 rôles** | Apprenti · Maître artisan · Coordinateur (permissions granulaires) |
| **Scénario 1** | Matching apprenti↔maître **explicable** (graphe de compétences) → convention PDF |
| **Scénario 2** | Suivi (sessions, adhérence, abandon) → validation → **certification** sous garde |
| **Machine à états** | `DEMANDE → EN_REVUE → ACTIVE ⇄ SUSPENDUE → CLOTUREE → CERTIFIEE`, transitions journalisées |
| **Dashboard** | 5 KPIs + **graphiques Chart.js** (états, régions, validation, risque) + page **Métriques projet** (6 indicateurs) + journal d'audit + exports CSV/PDF |
| **Tracks avancés** | A (perf/ORM/async) + E (Responsible AI, override humain) |
| **Gouvernance** | Registre des risques, politique d'accès, éthique |

## 2. Stack technique

- **Python 3.11+** (testé 3.14), **Django 5.2 LTS**, **SQLite** (dev)
- **Django REST Framework** (API REST) + **graphene-django** (GraphQL)
- **ReportLab** (PDF), **python-decouple** (config), **pandas**
- **pytest / pytest-django / pytest-cov** (tests + couverture)
- Settings séparés `config/settings/{base,dev,prod}.py`

## 3. Installation (5 commandes)

> Prérequis : Python 3.11+.

```bash
python -m venv .venv && .venv\Scripts\activate   # (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo
python manage.py runserver
```

- Application : http://127.0.0.1:8000/
- Administration : http://127.0.0.1:8000/admin/

## 4. Comptes de test

Mot de passe commun : **`Hirfa2026!`**

| Rôle | Identifiant |
|------|-------------|
| Coordinateur | `coordinateur` |
| Maître artisan | `maitre_demo` (+ `m_ben_amor`, `m_gharbi`, …) |
| Apprenti | `apprenti_demo` (+ `a_amira`, `a_youssef`, …) |

## 5. Démontrer chaque scénario (pas-à-pas)

Script complet : [docs/evidence/demo_script.md](docs/evidence/demo_script.md).

### Scénario 1 — Matching explicable
1. `apprenti_demo` → **Nouvelle demande** (métier, région, dispo).
2. `coordinateur` → **Demandes** → ouvrir : liste priorisée avec **score décomposé**
   et **compétences couvertes / non couvertes**.
3. **Valider la reco n°1** ou **Override humain** (autre maître + raison obligatoire).
4. Le maître retenu → **Accepter** → mentorat **ACTIVE**.
5. **Convention PDF (async)** → statut pollable → téléchargement.

### Scénario 2 — Suivi & certification
1. Maître → **Enregistrer une session** (heures, compétences).
2. Apprenti → **Demander la validation** de compétences ; maître → **Approuver**.
3. `python manage.py detect_abandon` → relance auto si > 21 j sans session.
4. Coordinateur → **Clôturer** puis **Certifier** (garde : heures **ET** compétences).

## 6. Reproduire chaque cas d'échec

| Cas | Comment | Résultat |
|-----|---------|----------|
| Import CSV schéma invalide | Coordinateur → **Import compétences** → fichier sans `craft,name,level` | Refus + rapport des lignes rejetées |
| Apprenti hors 16-24 ans | **Inscription** avec date de naissance hors bornes | Blocage + message |
| Apprenti = son propre maître | (testé) appariement apprenti==maître | Refus + log `BLOCKED` |
| Apprenti valide ses compétences | Apprenti tente d'approuver sa validation | Refus + log |
| Certification sans critères | Coordinateur certifie un mentorat < seuils | Bloqué avec raison |
| Modifier une session > 7 j | Éditer une session figée | Refus (immuabilité partielle) |

Tous les refus apparaissent dans le **Journal d'audit** (`/gouvernance/audit/`)
avec le résultat `BLOCKED` et la raison.

## 7. Tests & couverture

```bash
pytest                                  # exécute toute la suite + couverture
pytest apps/mentorship/test_performance.py   # preuves anti-N+1 (assertNumQueries)
```

74 tests (unitaires, intégration end-to-end des 2 scénarios, permissions,
cas d'échec, **API REST + GraphQL**, performance). Couverture **≈ 83 %**
(seuil exigé 70 %). Rapport HTML : `htmlcov/`. La matrice de permissions écrit
`permission_coverage.json` (KPI du dashboard).

## 7bis. API REST & GraphQL (interfaces machine)

Le projet expose ses données via **deux interfaces contractuelles**, avec le
**même contrôle d'accès par rôle** que l'UI web (lecture seule).

**API REST (DRF)** — racine `/api/`, API navigable + login `/api-auth/` :

| Endpoint | Accès |
|----------|-------|
| `GET /api/crafts/` · `/api/skills/` | tout utilisateur authentifié (recherche `?search=`) |
| `GET /api/mentorships/?state=ACTIVE` | **scopé par rôle** (apprenti/maître = les siens) |
| `GET /api/sessions/` | scopé par rôle |
| `GET /api/recommendations/` · `/api/audit/` | **coordinateur uniquement** |

**GraphQL (graphene-django)** — endpoint + **GraphiQL** sur `/graphql/` :

```graphql
{ crafts { id name riskLevelDisplay } }
{ skill(id: 1) { name prerequisites { id name } } }   # graphe de compétences
{ mentorships(state: "ACTIVE") { id state totalHours } }  # filtré par rôle
```

> Les resolvers appliquent l'**autorisation par opération** (les mentorats sont
> filtrés selon l'utilisateur connecté ; le référentiel public reste lisible).

## 8. Datasets / fixtures

- `fixtures/demo.json` — jeu synthétique complet (utilisateurs, 6 métiers,
  25 compétences avec prérequis, profils, mentorats, sessions, recommandations,
  configuration). Chargé par `loaddata demo`.
- Régénération : `python manage.py seed_demo --flush` puis
  `python manage.py dumpdata accounts.CustomUser catalog skills mentorship governance.MatchingConfig --indent 2 -o fixtures/demo.json`
  (sous Windows : préfixer par `set PYTHONUTF8=1`).

## 9. Documentation (docs/)

| Document | Contenu |
|----------|---------|
| [problem_statement.md](docs/problem_statement.md) | Population, problème, décideur, valeur, règle de validation |
| [roles_matrix.md](docs/roles_matrix.md) | Qui peut créer / valider / escalader / clôturer |
| [state_machine.md](docs/state_machine.md) | États, transitions, blocages (Mermaid) |
| [data_dictionary.md](docs/data_dictionary.md) | Champs : type, contrainte, sensibilité |
| [performance.md](docs/performance.md) | **Track A** : N+1, index, mesures avant/après |
| [ai_limitations.md](docs/ai_limitations.md) | **Track E** : biais, explicabilité, désactivation |
| [risk_register.md](docs/risk_register.md) | Registre des risques (4 catégories) |
| [governance.md](docs/governance.md) | Accès, escalade, rétention |
| [ethics_notes.md](docs/ethics_notes.md) · [ethics_statement.md](docs/ethics_statement.md) | Éthique, consentement, effacement |
| [slides_outline.md](docs/slides_outline.md) | Plan de soutenance + Q&A |
| [submission_check.md](docs/submission_check.md) | Checklist finale |
| [evidence/](docs/evidence/) | Pack de preuves (screenshots, logs, métriques) |

## 10. Architecture

```
config/                  # projet (settings base/dev/prod)
apps/
├── core/                # AuditLog, ExportJob, services (hash, deny, exports), jobs async
├── accounts/            # CustomUser (3 rôles), auth, validation d'âge
├── catalog/             # Craft, Skill (graphe), services/imports (CSV)
├── skills/              # Apprentice, Master, SkillAcquisition
├── mentorship/          # Mentorship, Session, recommandeur, FSM
│   └── services/        # lifecycle, recommender, tracking, decisions, matching
└── governance/          # MatchingConfig, KPIs, métriques, dashboard, audit
```

Principe : **couche de services** (logique métier) ; les vues orchestrent et
restent fines ; toute action sensible passe par un point unique journalisé.

## 11. Éthique (résumé)

Données **100 % synthétiques**, aucune donnée réelle/médicale. Minimisation,
pseudonymisation (agrégats), traçabilité au service de la redevabilité (non de la
surveillance). Aide à la décision **explicable** et **jamais automatique** :
le coordinateur valide toujours. Détails : [ethics_statement.md](docs/ethics_statement.md).

## 12. Limites & next steps

- SQLite et serveur de dev (non durci) ; async par **thread** (pas de broker).
- Distances inter-régions approximées (haversine sur centroïdes).
- Qualité du recommandeur dépendante du graphe de compétences saisi.
- **Next** : Django-Q en production, API REST publique, notifications réelles,
  internationalisation (arabe), durcissement `prod.py` + déploiement.
