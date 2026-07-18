# Script de démo — soutenance (5–10 min)

Pré-requis : `loaddata demo` puis `runserver`. Comptes (mot de passe
`Hirfa2026!`) : `coordinateur`, `maitre_demo`, `apprenti_demo` + maîtres `m_*`,
apprentis `a_*`.

> Astuce : ouvrir 3 onglets (un par rôle) pour enchaîner sans se reconnecter.

---

## 0. Intro (30 s)
« Hirfa Junior met en relation des jeunes 16-24 ans avec des maîtres artisans
pour transmettre des métiers menacés. 3 rôles, machine à états, aide à la
décision explicable, gouvernance complète. »

## 1. Scénario 1 — Matching explicable (2 min)
1. **apprenti_demo** → *Nouvelle demande* : métier **Poterie**, région
   **Nabeul**, dispo « week-ends » → **Créer**.
   → « Le système calcule des recommandations. »
2. **coordinateur** → *Demandes* → ouvrir la demande.
   → Montrer le bloc **RECOMMANDATIONS** (orange) vs **FAITS** (bleu) :
   chaque maître a un **score décomposé** (couverture 60 %, proximité 25 %,
   disponibilité 15 %) + **compétences couvertes / non couvertes** (graphe).
3. Insister : « **aucune sélection automatique** ». Cliquer **Valider la reco n°1**
   (ou saisir une raison et faire un **Override humain** sur un autre maître).
4. **maitre_*** (le maître retenu) → ouvrir le mentorat → **Accepter** → ACTIVE.
5. **Convention PDF (async)** → page de statut qui se rafraîchit → **Télécharger**.

## 2. Scénario 2 — Suivi & certification (2 min)
1. **maitre_*** → sur le mentorat ACTIVE → **Enregistrer une session**
   (date, 100 h, compétences). → heures cumulées mises à jour, **adhérence** affichée.
2. **apprenti** → *Demander la validation* de 3 compétences.
3. **maitre** → **Approuver** les 3.
4. **coordinateur** → **Clôturer** puis **Certifier** → état **CERTIFIEE**
   (montrer que la garde exige heures **ET** compétences).
5. Montrer la **timeline** (qui/quand/quoi) et les **badges** d'état.

## 3. Cas d'échec (1 min, choisir 2)
- **coordinateur** → *Import compétences* → fichier au mauvais schéma →
  **refus + rapport des lignes rejetées**.
- **apprenti** → tenter d'approuver sa propre compétence → **refus loggé**.
- (ou) Certifier sans les heures → **bloqué avec raison**.
→ Ouvrir le **Journal d'audit** : montrer les entrées `BLOCKED` avec raison.

## 4. Tracks avancés (2 min)
- **Track A** : `docs/performance.md` (N+1 16→5, 31→4, index) ; bouton
  **Convention PDF async** (statut pollable) ; couche `services/`.
- **Track E** : recommandeur **graphe de compétences** + **override humain** +
  `docs/ai_limitations.md` (biais régional, désactivation).

## 5. Gouvernance & métriques (1 min)
- **Métriques projet** : 6 indicateurs live (completion, validation, alert
  precision, recovery, security coverage, reproducibility).
- Citer `docs/risk_register.md`, `governance.md`, `ethics_statement.md`.

## 6. Clôture (30 s)
« Fondations solides (3 rôles, FSM, audit), 2 scénarios démontrés, 2 tracks
avancés avec preuves, gouvernance et éthique documentées, ~80 % de couverture
de tests. »
