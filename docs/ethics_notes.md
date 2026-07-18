# Notes éthiques — Hirfa Junior

Projet académique (SESAME University, 2025-2026), thème *« Tunisian Hope and
Future for Children and Youth »*. Ces notes documentent les précautions prises
et les limites assumées.

## 1. Données 100 % synthétiques

- **Aucune donnée réelle** n'est utilisée. Tous les noms, comptes, régions,
  dates de naissance et parcours sont **inventés** (voir
  [`apps/core/management/commands/seed_demo.py`](../apps/core/management/commands/seed_demo.py)).
- **Aucune donnée médicale, biométrique ou confidentielle** n'est collectée ni
  modélisée. Le champ le plus sensible est la **date de naissance**, présente
  uniquement pour appliquer la règle d'âge des apprentis.
- Les mots de passe de démonstration sont volontairement publics dans le README
  car ils ne protègent **aucune donnée réelle**.

## 2. Population mineure / jeune

- La cible inclut des **mineurs (16-17 ans)**. La plateforme applique une
  **validation stricte d'âge (16-24 ans)** à l'inscription et au niveau du
  modèle, refusant tout profil hors bornes.
- Le champ `risk_level` des métiers (ex. ferronnerie = `ELEVE`) matérialise la
  nécessité d'un **encadrement renforcé** pour la sécurité des jeunes.
- En contexte réel, l'inscription d'un mineur supposerait un **consentement du
  représentant légal** : voir hypothèses ci-dessous.

## 3. Hypothèses de consentement (contexte réel simulé)

Hors de ce cadre académique, le déploiement supposerait :
- consentement éclairé de l'apprenti **et** de son représentant légal si mineur ;
- information claire sur les données collectées et leur finalité (transparence) ;
- droit d'accès, de rectification et d'effacement (RGPD / loi tunisienne
  n° 2004-63 sur la protection des données personnelles).

Ces mécanismes ne sont **pas** implémentés en phase 1 (hors périmètre).

## 4. Traçabilité et responsabilité

- Les décisions sensibles (transitions d'état, validations) sont **journalisées**
  dans l'`AuditLog` (auteur, horodatage, raison, résultat).
- Les événements de parcours sont **scellés par hash SHA-256** : ils ne peuvent
  être altérés a posteriori, ce qui protège l'apprenti d'une réécriture abusive
  de son historique.
- La traçabilité sert la **redevabilité** de l'institution, pas la surveillance
  des individus : seules les actions de gestion sont tracées.

## 5. Minimisation et anonymisation

- Le modèle applique la **minimisation** : on ne stocke que ce qui est utile au
  parcours (pas d'adresse précise, pas d'identifiant national, pas de revenu).
- Pour un usage statistique, les données pourraient être **agrégées par région
  et métier** sans réidentification (piste pour la phase analytique).

## 6. Limitations assumées (phase 1)

- Pas de gestion réelle du consentement parental ni de cycle de vie RGPD.
- Permissions fines par périmètre encore partielles (helpers posés, vues
  dédiées à venir).
- Sécurité de production non durcie (settings `prod.py` fournis à titre
  documentaire, non déployés).
- Le modèle d'immuabilité est une **preuve d'intégrité par hash**, non un
  registre distribué : il détecte l'altération, il ne l'empêche pas
  physiquement au niveau base.

## 7. Finalité bénéfique

L'objectif est l'**émancipation des jeunes** par la reconnaissance d'un
savoir-faire, en cohérence avec le thème. Aucune finalité de notation sociale,
de profilage commercial ou de discrimination n'est poursuivie.
