"""
Enumerations centralisees du domaine Hirfa Junior.

Centraliser les choix (TextChoices) ici evite la duplication entre apps et
garantit que fixtures, modeles, forms et serializers parlent le meme langage.
"""

from django.db import models


class Role(models.TextChoices):
    """Roles applicatifs (exigence : minimum 3 roles)."""

    APPRENTI = "APPRENTI", "Apprenti"
    MAITRE_ARTISAN = "MAITRE_ARTISAN", "Maitre artisan"
    COORDINATEUR = "COORDINATEUR", "Coordinateur"


class RiskLevel(models.TextChoices):
    """Niveau de risque d'un metier artisanal (securite des apprentis)."""

    FAIBLE = "FAIBLE", "Faible"
    MOYEN = "MOYEN", "Moyen"
    ELEVE = "ELEVE", "Eleve"


class SkillLevel(models.TextChoices):
    """Niveau d'une competence dans le graphe de competences."""

    DEBUTANT = "DEBUTANT", "Debutant"
    INTERMEDIAIRE = "INTERMEDIAIRE", "Intermediaire"
    AVANCE = "AVANCE", "Avance"


class TunisianRegion(models.TextChoices):
    """Gouvernorats tunisiens utilises pour la localisation (synthetique)."""

    TUNIS = "TUNIS", "Tunis"
    NABEUL = "NABEUL", "Nabeul"
    SFAX = "SFAX", "Sfax"
    KAIROUAN = "KAIROUAN", "Kairouan"
    BIZERTE = "BIZERTE", "Bizerte"
    GABES = "GABES", "Gabes"
    SOUSSE = "SOUSSE", "Sousse"
    GAFSA = "GAFSA", "Gafsa"
    MEDENINE = "MEDENINE", "Medenine"
    TOZEUR = "TOZEUR", "Tozeur"


class MentorshipState(models.TextChoices):
    """Etats du parcours de mentorat (machine a etats, cf. mentorship/states.py)."""

    DEMANDE = "DEMANDE", "Demande"
    EN_REVUE = "EN_REVUE", "En revue"
    ACTIVE = "ACTIVE", "Active"
    SUSPENDUE = "SUSPENDUE", "Suspendue"
    CLOTUREE = "CLOTUREE", "Cloturee"
    CERTIFIEE = "CERTIFIEE", "Certifiee"


class EventType(models.TextChoices):
    """Types d'evenements consignes dans le journal d'un mentorat."""

    SESSION = "SESSION", "Session de travail"
    EVALUATION = "EVALUATION", "Evaluation"
    INCIDENT = "INCIDENT", "Incident"
    CERTIFICATION = "CERTIFICATION", "Certification"


class AuditResult(models.TextChoices):
    """Resultat d'une action auditee."""

    SUCCESS = "SUCCESS", "Succes"
    BLOCKED = "BLOCKED", "Bloquee"


class JobStatus(models.TextChoices):
    """Etats d'une tache asynchrone (export PDF)."""

    PENDING = "PENDING", "En attente"
    RUNNING = "RUNNING", "En cours"
    DONE = "DONE", "Termine"
    FAILED = "FAILED", "Echoue"


class RequestStatus(models.TextChoices):
    """Etats d'une demande de mentorat (intake, Scenario 1)."""

    OUVERTE = "OUVERTE", "Ouverte"
    APPARIEE = "APPARIEE", "Appariee"
    CLOTUREE = "CLOTUREE", "Cloturee"


class ValidationStatus(models.TextChoices):
    """Etats d'une demande de validation de competence (Scenario 2)."""

    EN_ATTENTE = "EN_ATTENTE", "En attente"
    APPROUVEE = "APPROUVEE", "Approuvee"
    REJETEE = "REJETEE", "Rejetee"


# --------------------------------------------------------------------------- #
# Seuils metier
# --------------------------------------------------------------------------- #
# Seuil reglementaire : heures cumulees minimales avant certification.
HEURES_MIN_CERTIFICATION = 100

# Nombre minimal de competences validees avant certification (Scenario 2).
MIN_SKILLS_CERTIFICATION = 3

# Bornes d'age pour l'inscription d'un apprenti (inclusives).
AGE_MIN_APPRENTI = 16
AGE_MAX_APPRENTI = 24

# Fenetre d'editabilite d'une session (jours) : au-dela, la session est figee.
SESSION_EDIT_WINDOW_DAYS = 7

# Valeurs par defaut de configuration du matching (surchargees via MatchingConfig).
DEFAULT_MAX_DISTANCE_KM = 150
DEFAULT_EXPECTED_SESSIONS_PER_MONTH = 4
DEFAULT_ABANDON_THRESHOLD_DAYS = 21

# --------------------------------------------------------------------------- #
# Coordonnees synthetiques (lat, lon) des gouvernorats, pour la distance
# haversine du matching. Valeurs approchees, suffisantes et explicables.
# --------------------------------------------------------------------------- #
REGION_COORDS = {
    TunisianRegion.TUNIS: (36.806, 10.181),
    TunisianRegion.NABEUL: (36.451, 10.735),
    TunisianRegion.SFAX: (34.740, 10.760),
    TunisianRegion.KAIROUAN: (35.678, 10.096),
    TunisianRegion.BIZERTE: (37.274, 9.873),
    TunisianRegion.GABES: (33.881, 10.098),
    TunisianRegion.SOUSSE: (35.825, 10.636),
    TunisianRegion.GAFSA: (34.425, 8.784),
    TunisianRegion.MEDENINE: (33.354, 10.505),
    TunisianRegion.TOZEUR: (33.919, 8.134),
}
