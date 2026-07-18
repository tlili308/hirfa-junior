# Dictionnaire de données — Hirfa Junior

Sensibilité : **Publique** (référentiel), **Interne** (données de gestion),
**Personnelle** (rattachée à une personne, ici 100 % synthétique).
Aucune donnée médicale ni confidentielle réelle (cf.
[ethics_notes.md](ethics_notes.md)).

## `accounts.CustomUser` (extension de `AbstractUser`)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `username` | CharField | unique, requis | Personnelle |
| `password` | (hash) | hashé (PBKDF2) | Personnelle |
| `email` | EmailField | optionnel | Personnelle |
| `first_name` / `last_name` | CharField | optionnels | Personnelle |
| `role` | CharField(choices) | requis : `APPRENTI` / `MAITRE_ARTISAN` / `COORDINATEUR` | Interne |
| `birth_date` | DateField | requis si `role=APPRENTI`, validé **16-24 ans** | Personnelle |
| `region` | CharField(choices) | gouvernorat tunisien | Personnelle |
| `phone` | CharField | optionnel | Personnelle |

## `catalog.Craft` (métier)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `name` | CharField | **unique** | Publique |
| `region` | CharField(choices) | requis | Publique |
| `description` | TextField | optionnel | Publique |
| `risk_level` | CharField(choices) | `FAIBLE`/`MOYEN`/`ELEVE` | Publique |

## `catalog.Skill` (compétence — nœud du graphe)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `name` | CharField | unique **par métier** (`unique_skill_per_craft`) | Publique |
| `craft` | FK→Craft | `PROTECT` | Publique |
| `level` | CharField(choices) | `DEBUTANT`/`INTERMEDIAIRE`/`AVANCE` | Publique |
| `prerequisites` | M2M→self | non symétrique, **acyclique** (détection de cycle) | Publique |

## `skills.Apprentice`

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `user` | OneToOne→CustomUser | `role=APPRENTI` | Personnelle |
| `region` | CharField(choices) | requis | Personnelle |
| `bio` | TextField | optionnel | Personnelle |
| `acquired_skills` | M2M→Skill (through `SkillAcquisition`) | — | Interne |

## `skills.Master`

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `user` | OneToOne→CustomUser | `role=MAITRE_ARTISAN` | Personnelle |
| `crafts` | M2M→Craft | métiers maîtrisés | Interne |
| `region` | CharField(choices) | requis | Personnelle |
| `available_slots` | PositiveInteger | **CheckConstraint ≥ 0** | Interne |
| `years_experience` | PositiveInteger | ≥ 0 | Interne |

## `skills.SkillAcquisition` (table d'association enrichie)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `apprentice` | FK→Apprentice | `CASCADE` | Interne |
| `skill` | FK→Skill | `PROTECT` | Interne |
| `acquired_on` | DateField | requis | Interne |
| `validated_by` | FK→CustomUser | `SET_NULL` (maître/coordinateur) | Interne |
| — | — | **unique** (`apprentice`, `skill`) | — |

## `mentorship.Mentorship`

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `apprentice` | FK→Apprentice | `PROTECT` | Interne |
| `master` | FK→Master | `PROTECT` | Interne |
| `craft` | FK→Craft | `PROTECT` | Interne |
| `state` | CharField(choices) | piloté par la **machine à états** | Interne |
| `start_date` | DateField | rempli à l'activation | Interne |
| `end_date` | DateField | rempli à la clôture | Interne |
| `total_hours` | Decimal(6,1) | **CheckConstraint ≥ 0** ; seuil 100 h pour certifier | Interne |

## `mentorship.MentorshipEvent` (journal immuable)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `mentorship` | FK→Mentorship | `CASCADE` | Interne |
| `event_type` | CharField(choices) | `SESSION`/`EVALUATION`/`INCIDENT`/`CERTIFICATION` | Interne |
| `date` | DateTimeField | requis | Interne |
| `content` | TextField | requis | Interne |
| `created_by` | FK→CustomUser | `SET_NULL` | Interne |
| `immutable_hash` | CharField(64) | **non éditable**, SHA-256 scellé à la création | Interne |

## `core.AuditLog` (journal d'audit générique)

| Champ | Type | Contrainte | Sensibilité |
|-------|------|-----------|-------------|
| `user` | FK→CustomUser | `SET_NULL` | Interne |
| `action` | CharField | requis | Interne |
| `target_type` / `target_id` | ContentType + Int | GenericForeignKey | Interne |
| `timestamp` | DateTimeField | auto, immuable | Interne |
| `reason` | TextField | motif | Interne |
| `result` | CharField(choices) | `SUCCESS` / `BLOCKED` | Interne |

## Champs transverses

Tous les modèles métier héritent de `core.TimeStampedModel` :
`created_at` / `updated_at` (horodatage automatique, Interne).
