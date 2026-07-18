# Registre des risques — Hirfa Junior (PDF section 16)

Échelles : Probabilité / Impact = Faible · Moyen · Élevé.
Chaque risque a une **mitigation technique** (dans le code) et une **mitigation
humaine** (processus / gouvernance, cf. [governance.md](governance.md)).

## Risques de données

| Risque | Prob. | Impact | Mitigation technique | Mitigation humaine |
|--------|-------|--------|----------------------|--------------------|
| Fuite de données personnelles (apprentis mineurs) | Faible | Élevé | Données 100 % synthétiques ; aucun identifiant national/médical ; mots de passe hashés (PBKDF2) ; `prod.py` durci (HTTPS, cookies sécurisés) | Accès admin réservé au coordinateur ; revue d'accès périodique |
| Mauvaise qualité des données (compétences, prérequis) | Moyen | Moyen | Import CSV avec **validation de schéma** + rapport des lignes rejetées ; **détection de cycle** du graphe ; contraintes (`Unique/Check`) | Revue du catalogue par le coordinateur avant ouverture |
| Contexte manquant (graphe de compétences incomplet) | Moyen | Moyen | Recommandeur expose les compétences **non couvertes** ; `ai_limitations.md` | Override humain + audit régulier du graphe |
| Perte de données (corruption SQLite) | Faible | Moyen | Migrations versionnées ; fixtures reproductibles (`seed_demo`/`loaddata`) | Sauvegardes (procédure d'exploitation) |

## Risques de décision

| Risque | Prob. | Impact | Mitigation technique | Mitigation humaine |
|--------|-------|--------|----------------------|--------------------|
| Faux positifs de matching (mauvais maître recommandé) | Moyen | Moyen | Score **explicable** règle par règle ; jamais de sélection automatique ; **override humain** tracé | Le coordinateur valide chaque appariement ; le maître peut refuser |
| Faux négatifs d'abandon (abandon non détecté) | Moyen | Élevé | Détection automatique > seuil **configurable** ; métrique *alert precision* | Suivi manuel par le coordinateur ; relance possible à la main |
| Faux positifs d'abandon (relance injustifiée) | Faible | Faible | Idempotence (une relance par période d'inactivité) | Le coordinateur juge la pertinence avant action |
| Certification indue | Faible | Élevé | Garde bloquante (heures **ET** compétences validées) ; transition unique journalisée | Décision finale humaine du coordinateur |

## Risques opérationnels

| Risque | Prob. | Impact | Mitigation technique | Mitigation humaine |
|--------|-------|--------|----------------------|--------------------|
| Panne / export bloquant l'UI | Faible | Moyen | Export PDF **asynchrone** (thread) avec statut pollable ; pas de blocage requête | Relancer la tâche depuis l'UI |
| Action non autorisée par un rôle | Moyen | Élevé | Gardes de rôle centralisées (`core.permissions`, `deny()`) ; **refus + log BLOCKED** ; tests de permissions | Escalade au coordinateur (cf. governance) |
| Échec silencieux | Faible | Élevé | Tout refus passe par `deny()` (journalisé) ; worker async met le job en **FAILED** avec message ; aucun `except: pass` | Revue du journal d'audit |
| Régression de performance (N+1) | Moyen | Moyen | Tests `assertNumQueries` ; index DB ; cf. `performance.md` | Revue de code |

## Risques éthiques

| Risque | Prob. | Impact | Mitigation technique | Mitigation humaine |
|--------|-------|--------|----------------------|--------------------|
| Stigmatisation d'apprentis (étiquette « en abandon ») | Moyen | Élevé | Vocabulaire neutre (« relance », pas « décrocheur ») ; alerte **interne** au coordinateur, non publique | Communication bienveillante ; pas de sanction automatique |
| Biais régional (sur-représentation Tunis) | Moyen | Moyen | Poids de proximité **réduit-able** ; couverture compétences prioritaire (60 %) | Audit de répartition ; ajustement des poids |
| Paternalisme envers les artisans (maître réduit à des « places ») | Faible | Moyen | Le maître **accepte/refuse** ; années d'expérience valorisées | Co-construction du programme avec les maîtres |
| Sur-confiance dans le score (automatisation perçue) | Moyen | Moyen | Distinction visuelle **FAITS vs RECOMMANDATIONS** ; explicabilité obligatoire ; `ai_limitations.md` | Formation du coordinateur ; override encouragé |

## Suivi

Les risques « Impact Élevé » sont couverts par des **tests automatisés** (gardes,
certification, permissions) et par le **journal d'audit** (traçabilité). Une revue
du registre est recommandée à chaque évolution majeure.
