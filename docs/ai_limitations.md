# Limites & biais du système d'aide à la décision (Track E)

Le recommandeur de maîtres (`apps/mentorship/services/recommender.py`) est un
**outil d'aide à la décision**, pas un décideur. Ce document expose ses limites,
ses biais possibles et ses conditions de désactivation — exigence Responsible AI.

## 1. Nature du système

- **Règles explicites, pas d'apprentissage** : le score est une somme pondérée
  de 3 critères (couverture des compétences manquantes 60 %, proximité 25 %,
  disponibilité 15 %). Aucun modèle statistique opaque, aucune donnée
  d'entraînement, donc pas de biais appris « caché ».
- **Décision toujours humaine** : le système **ne sélectionne jamais**
  automatiquement. Le coordinateur valide la recommandation n°1 ou exerce un
  **override humain** (choix d'un autre maître avec **raison obligatoire**,
  journalisée). Cf. `MentorshipRequest.decision_is_override`.

## 2. Biais identifiés

### Biais régional (sur-représentation de Tunis)
Les fixtures sur-représentent certains gouvernorats (Tunis, Nabeul, Sfax). Comme
la proximité pèse 25 %, un apprenti d'une région bien dotée obtient
mécaniquement de meilleurs scores. **Mitigation** : le poids de proximité est
**configurable** (le coordinateur peut le réduire), et la couverture des
compétences (60 %) reste prépondérante. Voir aussi `docs/risk_register.md`.

### Biais de disponibilité
Un maître très demandé (peu de places) est pénalisé même s'il est le plus
pertinent pédagogiquement. Choix assumé (capacité d'accueil réelle) mais le
poids est ajustable et l'override permet d'outrepasser.

### Biais du graphe de compétences
La détection des « trous » dépend de la qualité des prérequis saisis dans
`Skill.prerequisites`. Un graphe incomplet sous-estime les compétences
manquantes. **Mitigation** : import contrôlé (validation de schéma + détection
de cycle), revue par le coordinateur.

## 3. Limites de l'explicabilité

- L'explication détaille **quelles règles** et **quelles compétences** (couvertes
  / non couvertes), mais ne justifie pas le **choix des poids** eux-mêmes
  (décision de gouvernance, pas algorithmique).
- Les distances sont des approximations (centroïdes de gouvernorats, haversine),
  pas des temps de trajet réels.
- Le score est **comparatif** (classement), pas une probabilité de succès.

## 4. Conditions de désactivation

Le système doit être **désactivé ou ignoré** (sélection 100 % manuelle) si :
- le graphe de compétences n'est pas à jour ou jugé non fiable ;
- les données de régions/places sont incomplètes pour le métier visé ;
- un contexte particulier (handicap, situation sociale, sécurité) prime sur les
  critères — l'override humain est alors la voie normale ;
- un biais systématique est constaté sur le terrain (audit régulier recommandé).

Comme la décision est toujours humaine, « désactiver » revient simplement à ne
pas suivre le classement : aucune action n'est engagée sans le coordinateur.

## 5. Garde-fous techniques en place

- Override humain tracé (`decision_reason`, `decision_is_override`, `decided_by`).
- Journalisation systématique (`AuditLog`) des appariements et overrides.
- Poids et seuils **configurables** par le coordinateur (admin + page config).
- Tests automatisés du recommandeur et de l'override
  (`apps/mentorship/test_matching.py`, `test_decisions.py`).
