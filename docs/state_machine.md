# Machine à états — Mentorship

Implémentation : [`apps/mentorship/states.py`](../apps/mentorship/states.py)
(définition déclarative) et
[`apps/mentorship/services.py`](../apps/mentorship/services.py) (exécution :
validation + effets de bord + journalisation).

## États

| État | Signification |
|------|---------------|
| `DEMANDE` | Demande créée, non encore examinée. |
| `EN_REVUE` | En cours d'examen par le coordinateur. |
| `ACTIVE` | Parcours en cours (sessions, heures cumulées). |
| `SUSPENDUE` | Parcours interrompu temporairement. |
| `CLOTUREE` | Parcours terminé. |
| `CERTIFIEE` | Parcours validé et certifié (état terminal). |

## Diagramme

```mermaid
stateDiagram-v2
    [*] --> DEMANDE
    DEMANDE --> EN_REVUE : Soumettre à la revue
    EN_REVUE --> ACTIVE : Approuver / activer (set start_date)
    EN_REVUE --> DEMANDE : Renvoyer pour complément
    ACTIVE --> SUSPENDUE : Suspendre
    SUSPENDUE --> ACTIVE : Reprendre
    ACTIVE --> CLOTUREE : Clôturer (set end_date)
    SUSPENDUE --> CLOTUREE : Clôturer
    CLOTUREE --> CERTIFIEE : Certifier [≥ 100 h]
    CERTIFIEE --> [*]
```

## Transitions autorisées

| Source | Cible | Action | Garde / effet |
|--------|-------|--------|---------------|
| `DEMANDE` | `EN_REVUE` | Soumettre | — |
| `EN_REVUE` | `ACTIVE` | Approuver | **effet** : renseigne `start_date` |
| `EN_REVUE` | `DEMANDE` | Renvoyer | — |
| `ACTIVE` | `SUSPENDUE` | Suspendre | — |
| `SUSPENDUE` | `ACTIVE` | Reprendre | — |
| `ACTIVE` | `CLOTUREE` | Clôturer | **effet** : renseigne `end_date` |
| `SUSPENDUE` | `CLOTUREE` | Clôturer | **effet** : renseigne `end_date` |
| `CLOTUREE` | `CERTIFIEE` | Certifier | **garde** : `total_hours ≥ seuil` **ET** compétences validées ≥ seuil (seuils configurables, cf. `MatchingConfig`) |

## Transitions BLOQUÉES (exemples)

| Tentative | Pourquoi elle est refusée |
|-----------|---------------------------|
| `DEMANDE → ACTIVE` | Saute l'étape obligatoire de revue. |
| `CLOTUREE → ACTIVE` | Un parcours clôturé ne se rouvre pas. |
| `CLOTUREE → CERTIFIEE` avec `< 100 h` ou trop peu de compétences validées | Garde métier : seuils (heures + compétences) non atteints. |
| `CERTIFIEE → *` | État terminal : aucune sortie. |
| `DEMANDE → CERTIFIEE` | Transition inexistante. |

## Garanties d'exécution

À **chaque** appel de `transition()` :
1. la transition source→cible doit exister, sinon **refus** ;
2. la **garde** éventuelle est évaluée (ex. seuil 100 h) ;
3. l'**effet de bord** est appliqué (dates) ;
4. une entrée **`AuditLog`** est écrite avec l'auteur, l'horodatage, la raison
   et le résultat (`SUCCESS` ou `BLOCKED`).

Les cas de blocage produisent une entrée `BLOCKED` **avant** la levée de
`TransitionError` : aucune tentative n'échappe à l'audit.
