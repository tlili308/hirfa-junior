# Déclaration éthique — Hirfa Junior

Complète [ethics_notes.md](ethics_notes.md) (notes initiales) avec les
engagements formels de consentement, pseudonymisation et droit à l'effacement.

## 1. Données synthétiques & consentement présumé

- Le projet n'utilise **que des données synthétiques** générées par
  `seed_demo` : noms, comptes, régions, dates de naissance et parcours sont
  **fictifs**. Aucune personne réelle n'est représentée.
- **Consentement présumé pour les fixtures** : les profils de démonstration
  étant fictifs, aucun consentement réel n'est requis. Le code et les fixtures
  documentent ce caractère synthétique de façon explicite (en-têtes de
  `seed_demo.py`, README, ce document).
- En **contexte réel**, l'inscription supposerait un consentement éclairé de
  l'apprenti **et** de son représentant légal s'il est mineur (16-17 ans),
  avec information claire sur les finalités et les destinataires.

## 2. Pseudonymisation & minimisation

- **Minimisation** : seules les données utiles au parcours sont stockées
  (rôle, région, date de naissance pour le contrôle d'âge, métier, heures,
  compétences). Pas d'adresse précise, pas d'identifiant national, pas de
  donnée médicale ou sensible.
- **Pseudonymisation** : l'identité opérationnelle repose sur un `username` ;
  pour un usage statistique (dashboard, métriques), les données sont
  **agrégées** (par région, par état) sans réidentification individuelle.
- La date de naissance n'est utilisée que pour appliquer la règle d'âge
  16-24 ans ; elle pourrait être remplacée par un simple booléen « éligible »
  en production pour réduire encore la sensibilité.

## 3. Droit à l'effacement & rectification

- **Rectification** : les profils sont modifiables (admin / formulaires) ; les
  données vivantes (sessions récentes) sont éditables dans une fenêtre de
  7 jours, puis figées pour préserver l'intégrité.
- **Effacement** : un compte peut être supprimé ; les `ForeignKey` sensibles
  utilisent `SET_NULL` (ex. `AuditLog.user`, `created_by`) afin que la
  suppression d'un utilisateur **n'efface pas** la trace d'audit mais
  l'anonymise (l'action reste, l'auteur devient « système »).
- **Limite assumée** : les **événements scellés** (hash d'intégrité) et le
  journal d'audit sont volontairement **append-only** pour garantir la
  redevabilité ; un effacement complet supposerait une procédure encadrée
  (cf. rétention dans [governance.md](governance.md)).

## 4. Équité & non-discrimination

- L'aide à la décision est **explicable** et **non automatique** : le
  coordinateur valide toujours (override humain tracé). Voir
  [ai_limitations.md](ai_limitations.md).
- Les biais possibles (régional, disponibilité) sont **documentés** et
  **atténuables** (poids configurables, audit de répartition).
- Vocabulaire **non stigmatisant** : on parle de « relance » et non de
  « décrocheur » ; les alertes d'abandon sont internes et orientées soutien.

## 5. Finalité

Hirfa Junior vise l'**émancipation des jeunes** par la reconnaissance d'un
savoir-faire artisanal et la valorisation des maîtres. Aucune finalité de
notation sociale, de profilage commercial ou de surveillance individuelle n'est
poursuivie.

## 6. Conformité (cadre réel visé)

En production, le traitement s'alignerait sur la **loi tunisienne n° 2004-63**
relative à la protection des données personnelles et, le cas échéant, le
**RGPD** : base légale, information, durées de conservation, droits des
personnes, et déclaration/registre de traitement.
