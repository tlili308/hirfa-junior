# Plan de slides — soutenance Hirfa Junior

Structure prête à convertir en PowerPoint (1 section = 1 à 2 slides).

---

## Slide 1 — Titre & contexte
- **Hirfa Junior** — plateforme de mentorat artisanal tunisien.
- Thème : *Tunisian Hope and Future for Children and Youth*.
- Contexte : les savoir-faire artisanaux (poterie, tissage, ferronnerie…) se
  transmettent de façon informelle et **non tracée** → risque de disparition,
  jeunes sans reconnaissance de compétences.
- Projet d'examen Django, SESAME 2025-2026, **individuel**, données synthétiques.

## Slide 2 — Population, décideur, valeur
- **Population** : apprentis 16-24 ans, maîtres artisans, coordinateurs.
- **Décideur** : le **coordinateur** (approuve, suspend, certifie).
- **Valeur** : parcours lisible + compétences reconnues (jeunes), visibilité
  (maîtres), **traçabilité auditable** + certification crédible (institution).
- **Règle phare** : certification si **≥ 100 h ET compétences validées**.

## Slide 3 — Architecture
- 6 apps : `accounts` (rôles), `catalog` (métiers + **graphe de compétences**),
  `skills` (profils), `mentorship` (FSM + recommandeur + sessions),
  `governance` (KPIs, config, métriques), `core` (audit, jobs, exports).
- **Couche de services** (`services/`) : logique métier isolée, vues fines.
- Machine à états centralisée (transition unique, validée, **journalisée**).
- SQLite (dev), settings séparés base/dev/prod, Django 5.2 / Python 3.11+.
- _(Diagramme : Utilisateur → Vues → Services → Modèles → DB + AuditLog transverse.)_

## Slide 4 — Démo des 2 scénarios
- **Scénario 1** : intake → **recommandation explicable** → appariement
  (override humain) → acceptation maître → **convention PDF**.
- **Scénario 2** : sessions → adhérence → **détection d'abandon** → validation
  de compétences → **certification** sous garde.
- Montrer : badges d'état, distinction **FAITS vs RECOMMANDATIONS**, timeline.

## Slide 5 — Tracks avancés + preuves
- **Track A — Architecture & Performance** : couche services ; **N+1 corrigés**
  (16→5, 31→4) prouvés par `assertNumQueries` ; **3 index** ; **export PDF
  asynchrone** (thread + statut pollable, concurrence-safe). → `docs/performance.md`.
- **Track E — Responsible AI** : recommandeur **graphe de compétences**
  (couverture 60 % / proximité 25 % / dispo 15 %, poids configurables),
  explicabilité (couvertes/non couvertes), **override humain** obligatoire,
  **aucune décision automatique**. → `docs/ai_limitations.md`.

## Slide 6 — Gouvernance & éthique
- **Registre des risques** (données / décision / opérationnel / éthique) avec
  mitigations technique + humaine.
- **Gouvernance** : accès (moindre privilège), escalade, rétention.
- **Éthique** : données synthétiques, pseudonymisation, droit à l'effacement,
  vocabulaire non stigmatisant, biais régional documenté.
- **6 métriques projet** calculées en live.

## Slide 7 — Qualité & limites
- **62 tests** (unitaires, intégration end-to-end, permissions, cas d'échec),
  **couverture ~82 %** ; cas d'échec **gérés proprement + loggés**.
- **Limites** : SQLite/dev, async par thread (pas de broker), distances
  approximées, graphe dépendant de la saisie.
- **Next steps** : Django-Q en prod, API REST, notifications réelles, i18n AR.

## Slide 8 — Conclusion & Q&A
- Fondations + 2 scénarios + 2 tracks + gouvernance = périmètre complet.
- Démo rejouable (`loaddata` + `make_evidence`), evidence pack fourni.

---

## Q&A préparé (10 questions probables)

1. **Pourquoi une machine à états explicite ?**
   Garantir des transitions valides, atomiques et **toutes journalisées** ; une
   seule porte d'entrée (`services.transition`) → pas d'état incohérent.
2. **Comment garantissez-vous l'absence de boîte noire (Track E) ?**
   Le score est une somme de règles nommées avec points + détail, et les
   compétences couvertes/non couvertes sont affichées ; règles, pas ML.
3. **Que se passe-t-il si le système recommande un mauvais maître ?**
   Rien d'automatique : le coordinateur valide ou fait un **override** justifié
   (raison obligatoire, loggée) ; le maître peut aussi refuser.
4. **Comment évitez-vous le biais régional ?**
   Couverture compétences prioritaire (60 %), poids de proximité **réductible**,
   audit de répartition (métriques). Documenté dans `ai_limitations.md`.
5. **Vos preuves de performance sont-elles fiables ?**
   Oui : mesurées par `CaptureQueriesContext` et **verrouillées par des tests**
   `assertNumQueries` (échec CI si régression N+1).
6. **Pourquoi un thread et pas Celery/Django-Q ?**
   Légèreté et reproductibilité (pas de broker/worker à déployer) ; statut
   pollable via `ExportJob`, concurrence-safe (updates atomiques). Django-Q
   serait le pas suivant en production.
7. **Comment l'intégrité des événements est-elle assurée ?**
   Hash SHA-256 scellé à la création, modification refusée (append-only) ;
   vérifiable via `verify_integrity()`.
8. **Comment un apprenti est-il empêché de tricher (auto-validation) ?**
   Garde de rôle : un apprenti ne peut pas valider ses compétences ni être son
   propre maître → **refus + log BLOCKED** ; couvert par des tests.
9. **Que contient le journal d'audit et qui y accède ?**
   Auteur, action, cible, horodatage, raison, résultat (SUCCESS/BLOCKED) ;
   accès **coordinateur**, filtrable et exportable (CSV).
10. **Les données sont-elles réelles ?**
    Non, **100 % synthétiques** (commande `seed_demo`) ; aucune donnée réelle,
    médicale ou confidentielle. Voir `ethics_statement.md`.
