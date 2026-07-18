# Énoncé du problème — Hirfa Junior

> Plateforme de mentorat artisanal tunisien mettant en relation des apprentis
> 16-24 ans avec des maîtres artisans, pour la transmission des métiers
> (poterie, tissage, ferronnerie, vannerie, mosaïque, maroquinerie…).
>
> Thème imposé : *« Tunisian Hope and Future for Children and Youth »*.

## Population concernée

- **Apprentis (16-24 ans)** : jeunes en recherche d'insertion par un métier
  artisanal. Population centrale du thème (« children and youth »).
- **Maîtres artisans** : détenteurs d'un savoir-faire menacé de disparition,
  disposant de places d'accueil limitées.
- **Coordinateurs** : agents d'un programme public/associatif qui orchestrent
  et contrôlent les parcours.

## Problème adressé

Le savoir-faire artisanal tunisien se transmet de façon informelle et non
tracée. Les jeunes peinent à :
1. **identifier** un maître disponible dans leur région et leur métier ;
2. **faire reconnaître** les compétences acquises (aucune trace fiable) ;
3. **sécuriser** le parcours (encadrement, suivi des heures, incidents).

Côté institution, il n'existe pas de **suivi auditable** des parcours
(qui valide quoi, quand, pourquoi), ce qui empêche toute certification crédible.

## Décideur

Le **coordinateur de programme** est le décideur principal : il approuve les
parcours, arbitre les suspensions, et **prononce la certification finale**.
La plateforme lui fournit une vision tracée et des règles bloquantes qui
fiabilisent ses décisions.

## Workflow cible

1. Un apprenti (ou un coordinateur) **crée une demande** de mentorat
   (apprenti + maître + métier).
2. La demande passe **EN_REVUE** ; le coordinateur vérifie l'éligibilité.
3. Si validée, le parcours devient **ACTIF** : sessions, évaluations et
   éventuels incidents sont **consignés** (journal immuable), les heures
   cumulées progressent.
4. Le parcours peut être **SUSPENDU** puis repris.
5. À l'atteinte des objectifs, il est **CLÔTURÉ**.
6. Le coordinateur peut alors **CERTIFIER** — **uniquement si ≥ 100 h cumulées**.

## Valeur attendue

- **Pour le jeune** : un parcours lisible, des compétences reconnues, une
  certification crédible → meilleure employabilité.
- **Pour le maître** : visibilité, gestion de ses places, valorisation.
- **Pour l'institution** : traçabilité auditable de bout en bout, règles
  homogènes, base d'une certification officielle.

## Règle de validation phare

> **Un parcours ne peut être certifié que si l'apprenti a cumulé au moins
> 100 heures de mentorat.**

Cette règle est implémentée comme **garde bloquante** de la transition
`CLÔTURÉE → CERTIFIÉE` (voir [state_machine.md](state_machine.md)) et couverte
par des tests automatisés. Toute tentative non conforme est **refusée** et
**journalisée** dans l'`AuditLog` avec le résultat `BLOCKED`.
