# Evidence pack — Hirfa Junior (Phase 3 finale)

Pack de preuves pour la soutenance. Régénérable :

```bash
python manage.py seed_demo --flush      # données de démo
python manage.py make_evidence          # régénère screenshots/ + logs/ + test_reports/
pytest                                   # régénère htmlcov/ et permission_coverage.json
```

Les `.html` sont **autoportants** (CSS en ligne) : ouvrez-les dans un navigateur
pour le rendu exact (équivalent capture d'écran). `make_evidence` s'exécute dans
une transaction **annulée** : la base de dev n'est pas modifiée.

## Arborescence

```
docs/evidence/
├── EVIDENCE.md                # ce fichier
├── demo_script.md            # script de démo mot-à-mot (5–10 min)
├── video_demo.md             # script vidéo + emplacement du lien
├── metrics_snapshot.md       # table des 6 métriques avec valeurs réelles
├── screenshots/
│   ├── scenario1/            # 01 recommandations explicables, 02 convention.pdf
│   ├── scenario2/            # 01 détail (sessions/validations), 02 certifié
│   ├── dashboard/            # 01 dashboard, 02 métriques, 03 journal d'audit
│   └── failures/             # 01 import schéma, 02 auto-validation, 03 certif, 04 âge
├── logs/
│   ├── audit_full.jsonl      # journal d'audit complet (structuré)
│   ├── failures_blocked.jsonl# refus contrôlés (result=BLOCKED)
│   └── mentorats_export.csv  # export CSV depuis la vue filtrée
└── test_reports/
    ├── permission_coverage.json  # couverture matrice rôle×action (12/12)
    ├── pytest_output.txt         # sortie pytest (générée en vérif finale)
    └── htmlcov/                  # rapport de couverture HTML (copié)
```

## Correspondance exigences → preuves

| Exigence | Preuve |
|---|---|
| Scénario 1 (succès) | `screenshots/scenario1/` + `02_convention.pdf` |
| Scénario 1 (échecs) | `screenshots/failures/01_import_schema.html`, `04_age_apprenti.html` |
| Scénario 2 (succès) | `screenshots/scenario2/` |
| Scénario 2 (échecs) | `screenshots/failures/02_*`, `03_certification_sans_criteres.html` |
| Track A (perf) | `../performance.md` + `test_reports/pytest_output.txt` |
| Track E (IA) | `screenshots/scenario1/01_recommandations.html` + `../ai_limitations.md` |
| Audit / failures loggés | `logs/audit_full.jsonl`, `logs/failures_blocked.jsonl` |
| Dashboard & métriques | `screenshots/dashboard/`, `metrics_snapshot.md` |
| Couverture permissions | `test_reports/permission_coverage.json` |
| Couverture de tests | `test_reports/htmlcov/index.html` |
