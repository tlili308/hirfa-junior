"""
Commande de peuplement : genere des donnees synthetiques realistes (Tunisie).

Usage :
    python manage.py seed_demo            # cree les donnees si absentes
    python manage.py seed_demo --flush    # vide d'abord les tables metier

Cette commande sert AUSSI a regenerer les fixtures JSON : on seed une base
fraiche puis on `dumpdata`. Les mots de passe sont hashes correctement (via
create_user), donc les credentials documentes dans le README fonctionnent.

DONNEES 100% SYNTHETIQUES : aucun individu reel, aucune donnee sensible.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Craft, Skill
from apps.core.constants import (
    EventType,
    MentorshipState,
    RequestStatus,
    RiskLevel,
    Role,
    SkillLevel,
    TunisianRegion,
    ValidationStatus,
)
from apps.governance.models import MatchingConfig
from apps.mentorship.services.matching import recommend_and_store
from apps.mentorship.models import (
    Mentorship,
    MentorshipEvent,
    MentorshipRequest,
    Session,
    SkillValidationRequest,
)
from apps.mentorship.services import transition
from apps.mentorship.services.tracking import record_session
from apps.skills.models import Apprentice, Master, SkillAcquisition

User = get_user_model()

DEMO_PASSWORD = "Hirfa2026!"

# (cle, nom, region, risque)
CRAFTS = [
    ("poterie", "Poterie", TunisianRegion.NABEUL, RiskLevel.MOYEN),
    ("tissage", "Tissage", TunisianRegion.KAIROUAN, RiskLevel.FAIBLE),
    ("ferronnerie", "Ferronnerie", TunisianRegion.SFAX, RiskLevel.ELEVE),
    ("vannerie", "Vannerie", TunisianRegion.GABES, RiskLevel.FAIBLE),
    ("mosaique", "Mosaique", TunisianRegion.SOUSSE, RiskLevel.MOYEN),
    ("maroquinerie", "Maroquinerie", TunisianRegion.TUNIS, RiskLevel.FAIBLE),
]

# craft_key -> liste de (nom, niveau, [prerequis par nom])  => 25 competences
SKILLS = {
    "poterie": [
        ("Preparation de l'argile", SkillLevel.DEBUTANT, []),
        ("Tournage de base", SkillLevel.DEBUTANT, ["Preparation de l'argile"]),
        ("Tournage avance", SkillLevel.INTERMEDIAIRE, ["Tournage de base"]),
        ("Emaillage", SkillLevel.INTERMEDIAIRE, ["Tournage de base"]),
        ("Cuisson au four traditionnel", SkillLevel.AVANCE, ["Emaillage", "Tournage avance"]),
    ],
    "tissage": [
        ("Cardage de la laine", SkillLevel.DEBUTANT, []),
        ("Montage du metier", SkillLevel.DEBUTANT, ["Cardage de la laine"]),
        ("Tissage de motifs", SkillLevel.INTERMEDIAIRE, ["Montage du metier"]),
        ("Teinture naturelle", SkillLevel.AVANCE, ["Tissage de motifs"]),
    ],
    "ferronnerie": [
        ("Securite atelier", SkillLevel.DEBUTANT, []),
        ("Forge a chaud", SkillLevel.DEBUTANT, ["Securite atelier"]),
        ("Soudure", SkillLevel.INTERMEDIAIRE, ["Forge a chaud"]),
        ("Ferronnerie decorative", SkillLevel.INTERMEDIAIRE, ["Soudure"]),
        ("Restauration de pieces anciennes", SkillLevel.AVANCE, ["Ferronnerie decorative"]),
    ],
    "vannerie": [
        ("Recolte et sechage", SkillLevel.DEBUTANT, []),
        ("Tressage simple", SkillLevel.DEBUTANT, ["Recolte et sechage"]),
        ("Tressage de paniers", SkillLevel.INTERMEDIAIRE, ["Tressage simple"]),
    ],
    "mosaique": [
        ("Decoupe des tesselles", SkillLevel.DEBUTANT, []),
        ("Composition geometrique", SkillLevel.INTERMEDIAIRE, ["Decoupe des tesselles"]),
        ("Pose sur support", SkillLevel.INTERMEDIAIRE, ["Decoupe des tesselles"]),
        ("Restauration de mosaiques", SkillLevel.AVANCE, ["Composition geometrique", "Pose sur support"]),
    ],
    "maroquinerie": [
        ("Choix et coupe du cuir", SkillLevel.DEBUTANT, []),
        ("Couture a la main", SkillLevel.DEBUTANT, ["Choix et coupe du cuir"]),
        ("Teinture et finition", SkillLevel.INTERMEDIAIRE, ["Couture a la main"]),
        ("Maroquinerie fine", SkillLevel.AVANCE, ["Teinture et finition"]),
    ],
}

# 8 maitres : (username, prenom, nom, region, [craft_keys], slots, experience)
MASTERS = [
    ("m_ben_amor", "Slim", "Ben Amor", TunisianRegion.NABEUL, ["poterie"], 3, 22),
    ("m_trabelsi", "Faten", "Trabelsi", TunisianRegion.KAIROUAN, ["tissage"], 2, 18),
    ("m_gharbi", "Mongi", "Gharbi", TunisianRegion.SFAX, ["ferronnerie"], 2, 30),
    ("m_jelassi", "Hedi", "Jelassi", TunisianRegion.GABES, ["vannerie"], 4, 12),
    ("m_bouzid", "Najet", "Bouzid", TunisianRegion.SOUSSE, ["mosaique"], 3, 15),
    ("m_khelifi", "Ridha", "Khelifi", TunisianRegion.TUNIS, ["maroquinerie"], 2, 20),
    ("m_sassi", "Leila", "Sassi", TunisianRegion.NABEUL, ["poterie", "mosaique"], 1, 25),
    ("m_chaabane", "Tahar", "Chaabane", TunisianRegion.SFAX, ["ferronnerie", "vannerie"], 2, 28),
]

# 15 apprentis : (username, prenom, nom, region, age)
APPRENTICES = [
    ("a_amira", "Amira", "Saidi", TunisianRegion.NABEUL, 17),
    ("a_youssef", "Youssef", "Mejri", TunisianRegion.KAIROUAN, 19),
    ("a_ines", "Ines", "Hamdi", TunisianRegion.SFAX, 21),
    ("a_bilel", "Bilel", "Aouadi", TunisianRegion.GABES, 16),
    ("a_sara", "Sara", "Nasri", TunisianRegion.SOUSSE, 23),
    ("a_oussama", "Oussama", "Ferchichi", TunisianRegion.TUNIS, 20),
    ("a_maryem", "Maryem", "Belhaj", TunisianRegion.NABEUL, 18),
    ("a_hamza", "Hamza", "Dridi", TunisianRegion.SFAX, 22),
    ("a_nour", "Nour", "Guesmi", TunisianRegion.KAIROUAN, 17),
    ("a_aziz", "Aziz", "Mansour", TunisianRegion.GABES, 24),
    ("a_rania", "Rania", "Toumi", TunisianRegion.SOUSSE, 19),
    ("a_skander", "Skander", "Riahi", TunisianRegion.TUNIS, 20),
    ("a_emna", "Emna", "Brahmi", TunisianRegion.NABEUL, 16),
    ("a_wael", "Wael", "Kacem", TunisianRegion.SFAX, 21),
    ("a_dorra", "Dorra", "Salhi", TunisianRegion.SOUSSE, 18),
]


class Command(BaseCommand):
    help = "Peuple la base avec des donnees synthetiques de demonstration."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Vide les tables metier avant de reinserer.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            self._flush()

        MatchingConfig.load()  # garantit l'existence de la configuration
        coordinator = self._create_superusers()
        crafts = self._create_crafts()
        skills = self._create_skills(crafts)
        masters = self._create_masters(crafts)
        apprentices = self._create_apprentices()
        self._create_acquisitions(apprentices, skills, coordinator)
        self._create_mentorships(apprentices, masters, crafts, coordinator)
        self._create_requests(apprentices, crafts)

        self.stdout.write(self.style.SUCCESS("Donnees de demonstration creees."))
        self.stdout.write(f"  Mot de passe commun : {DEMO_PASSWORD}")

    # ----------------------------------------------------------------- #
    def _flush(self):
        self.stdout.write("Purge des donnees metier...")
        SkillValidationRequest.objects.all().delete()
        Session.objects.all().delete()
        MentorshipRequest.objects.all().delete()
        MentorshipEvent.objects.all().delete()
        Mentorship.objects.all().delete()
        SkillAcquisition.objects.all().delete()
        Apprentice.objects.all().delete()
        Master.objects.all().delete()
        Skill.objects.all().delete()
        Craft.objects.all().delete()
        User.objects.exclude(is_superuser=True).delete()

    def _create_superusers(self):
        """3 comptes de test (un par role). Le coordinateur est superuser."""
        # Coordinateur (superuser complet).
        coordinator, created = User.objects.get_or_create(
            username="coordinateur",
            defaults=dict(
                email="coordinateur@hirfa.tn",
                first_name="Coordina",
                last_name="Teur",
                role=Role.COORDINATEUR,
                region=TunisianRegion.TUNIS,
                is_staff=True,
                is_superuser=True,
            ),
        )
        if created:
            coordinator.set_password(DEMO_PASSWORD)
            coordinator.save()

        # Maitre de test (acces admin staff pour la demo).
        master_user, created = User.objects.get_or_create(
            username="maitre_demo",
            defaults=dict(
                email="maitre@hirfa.tn",
                first_name="Maitre",
                last_name="Demo",
                role=Role.MAITRE_ARTISAN,
                region=TunisianRegion.NABEUL,
                is_staff=True,
                is_superuser=True,
            ),
        )
        if created:
            master_user.set_password(DEMO_PASSWORD)
            master_user.save()

        # Apprenti de test.
        appr_user, created = User.objects.get_or_create(
            username="apprenti_demo",
            defaults=dict(
                email="apprenti@hirfa.tn",
                first_name="Apprenti",
                last_name="Demo",
                role=Role.APPRENTI,
                region=TunisianRegion.SFAX,
                birth_date=date.today() - timedelta(days=19 * 365),
                is_staff=True,
                is_superuser=True,
            ),
        )
        if created:
            appr_user.set_password(DEMO_PASSWORD)
            appr_user.save()

        return coordinator

    def _create_crafts(self):
        crafts = {}
        for key, name, region, risk in CRAFTS:
            craft, _ = Craft.objects.get_or_create(
                name=name,
                defaults=dict(
                    region=region,
                    risk_level=risk,
                    description=f"Metier traditionnel : {name} ({region}).",
                ),
            )
            crafts[key] = craft
        return crafts

    def _create_skills(self, crafts):
        skills = {}
        # 1er passage : creation des competences.
        for craft_key, items in SKILLS.items():
            for name, level, _prereqs in items:
                skill, _ = Skill.objects.get_or_create(
                    craft=crafts[craft_key],
                    name=name,
                    defaults=dict(level=level),
                )
                skills[name] = skill
        # 2e passage : cablage des prerequis (graphe acyclique).
        for craft_key, items in SKILLS.items():
            for name, _level, prereqs in items:
                if prereqs:
                    skills[name].prerequisites.set([skills[p] for p in prereqs])
        return skills

    def _create_masters(self, crafts):
        masters = []
        for username, first, last, region, craft_keys, slots, exp in MASTERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults=dict(
                    email=f"{username}@hirfa.tn",
                    first_name=first,
                    last_name=last,
                    role=Role.MAITRE_ARTISAN,
                    region=region,
                ),
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            master, _ = Master.objects.get_or_create(
                user=user,
                defaults=dict(region=region, available_slots=slots, years_experience=exp),
            )
            master.crafts.set([crafts[k] for k in craft_keys])
            masters.append(master)
        return masters

    def _create_apprentices(self):
        apprentices = []
        for username, first, last, region, age in APPRENTICES:
            user, created = User.objects.get_or_create(
                username=username,
                defaults=dict(
                    email=f"{username}@hirfa.tn",
                    first_name=first,
                    last_name=last,
                    role=Role.APPRENTI,
                    region=region,
                    birth_date=date.today() - timedelta(days=age * 365 + 100),
                ),
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            appr, _ = Apprentice.objects.get_or_create(
                user=user,
                defaults=dict(region=region, bio=f"Apprenti(e) en region {region}."),
            )
            apprentices.append(appr)
        return apprentices

    def _create_acquisitions(self, apprentices, skills, validator):
        """Quelques competences deja acquises (debutant) pour des apprentis."""
        debutant_skills = [s for s in skills.values() if s.level == SkillLevel.DEBUTANT]
        for i, appr in enumerate(apprentices[:6]):
            skill = debutant_skills[i % len(debutant_skills)]
            SkillAcquisition.objects.get_or_create(
                apprentice=appr,
                skill=skill,
                defaults=dict(
                    acquired_on=date.today() - timedelta(days=30),
                    validated_by=validator,
                ),
            )

    def _add_sessions(self, mentorship, specs, actor):
        """Cree des sessions (specs = liste de (jours_ecoules, heures))."""
        today = date.today()
        for days_ago, hours in specs:
            record_session(
                mentorship,
                date=today - timedelta(days=days_ago),
                hours=Decimal(str(hours)),
                skills=list(Skill.objects.filter(craft=mentorship.craft)[:2]),
                notes="Session de demonstration.",
                user=actor,
            )

    def _approve_skills(self, mentorship, count, actor):
        """Cree `count` validations de competence APPROUVEES (+ acquisitions)."""
        craft_skills = list(Skill.objects.filter(craft=mentorship.craft)[:count])
        for skill in craft_skills:
            SkillValidationRequest.objects.create(
                mentorship=mentorship, skill=skill,
                requested_by=mentorship.apprentice.user,
                validated_by=actor, status=ValidationStatus.APPROUVEE,
                decided_at=timezone.now(),
            )
            SkillAcquisition.objects.get_or_create(
                apprentice=mentorship.apprentice, skill=skill,
                defaults=dict(acquired_on=date.today(), validated_by=actor),
            )

    def _create_mentorships(self, apprentices, masters, crafts, actor):
        """
        Cree des mentorats dans differents etats via la machine a etats (audit +
        dates coherents). Les heures derivent des SESSIONS ; la certification
        exige heures >= seuil ET competences validees >= seuil.
        """
        if Mentorship.objects.exists():
            return

        now = timezone.now()

        # 1. Mentorat CERTIFIE : sessions (120 h) + 3 competences validees.
        m1 = Mentorship.objects.create(
            apprentice=apprentices[0], master=masters[0], craft=crafts["poterie"],
        )
        transition(m1, MentorshipState.EN_REVUE, user=actor, reason="Dossier complet")
        transition(m1, MentorshipState.ACTIVE, user=actor, reason="Profil valide")
        self._add_sessions(m1, [(70, 40), (50, 40), (30, 40)], actor)
        self._approve_skills(m1, 3, actor)
        transition(m1, MentorshipState.CLOTUREE, user=actor, reason="Objectifs atteints")
        transition(m1, MentorshipState.CERTIFIEE, user=actor,
                   reason="120 h + 3 competences validees")

        # 2. Mentorat ACTIF en cours (sessions recentes, 45 h, 1 competence).
        m2 = Mentorship.objects.create(
            apprentice=apprentices[1], master=masters[1], craft=crafts["tissage"],
        )
        transition(m2, MentorshipState.EN_REVUE, user=actor)
        transition(m2, MentorshipState.ACTIVE, user=actor)
        self._add_sessions(m2, [(20, 15), (10, 15), (3, 15)], actor)
        self._approve_skills(m2, 1, actor)
        MentorshipEvent.objects.create(
            mentorship=m2, event_type=EventType.EVALUATION, date=now - timedelta(days=5),
            content="Evaluation intermediaire : bonne progression.", created_by=actor,
        )

        # 3. Mentorat SUSPENDU (30 h).
        m3 = Mentorship.objects.create(
            apprentice=apprentices[2], master=masters[2], craft=crafts["ferronnerie"],
        )
        transition(m3, MentorshipState.EN_REVUE, user=actor)
        transition(m3, MentorshipState.ACTIVE, user=actor)
        self._add_sessions(m3, [(40, 15), (35, 15)], actor)
        transition(m3, MentorshipState.SUSPENDUE, user=actor, reason="Pause estivale")

        # 4. Mentorat en DEMANDE (nouveau).
        Mentorship.objects.create(
            apprentice=apprentices[3], master=masters[3], craft=crafts["vannerie"],
        )

        # 5. Mentorat EN_REVUE.
        m5 = Mentorship.objects.create(
            apprentice=apprentices[4], master=masters[4], craft=crafts["mosaique"],
        )
        transition(m5, MentorshipState.EN_REVUE, user=actor, reason="A examiner")

        # 6. Mentorat ACTIF en ABANDON (derniere session > seuil jours).
        m6 = Mentorship.objects.create(
            apprentice=apprentices[5], master=masters[5], craft=crafts["maroquinerie"],
        )
        transition(m6, MentorshipState.EN_REVUE, user=actor)
        transition(m6, MentorshipState.ACTIVE, user=actor)
        self._add_sessions(m6, [(40, 10)], actor)  # inactif depuis 40 jours

    def _create_requests(self, apprentices, crafts):
        """Cree des demandes d'intake avec recommandations explicables (Scenario 1)."""
        if MentorshipRequest.objects.exists():
            return
        specs = [
            (apprentices[6], crafts["poterie"], TunisianRegion.NABEUL),
            (apprentices[7], crafts["ferronnerie"], TunisianRegion.SFAX),
        ]
        for apprentice, craft, region in specs:
            req = MentorshipRequest.objects.create(
                apprentice=apprentice, craft=craft, region=region,
                availability="Week-ends", status=RequestStatus.OUVERTE,
            )
            recommend_and_store(req)
