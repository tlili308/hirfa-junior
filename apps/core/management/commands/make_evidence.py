"""
Genere les preuves (docs/evidence/) en rejouant les 2 scenarios et les cas
d'echec via le client de test, puis en sauvegardant des artefacts persistants :
pages HTML autoportantes (CSS en ligne), PDF de convention, CSV d'export,
rapport d'import et JSON de couverture des permissions.

Usage : python manage.py make_evidence

Tout se deroule dans une transaction ANNULEE a la fin : la base de dev n'est
pas modifiee. Les fichiers ecrits, eux, persistent.
"""

import shutil
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.test import Client
from django.urls import reverse

from apps.accounts.models import CustomUser
from apps.catalog.models import Craft, Skill
from apps.core.constants import (
    MentorshipState,
    RiskLevel,
    Role,
    SkillLevel,
    TunisianRegion,
)
from apps.mentorship.models import Mentorship, MentorshipRequest
from apps.mentorship.services import transition
from apps.skills.models import Apprentice, Master

EVIDENCE_DIR = settings.BASE_DIR / "docs" / "evidence"


class Command(BaseCommand):
    help = "Genere les artefacts de preuve dans docs/evidence/."

    def handle(self, *args, **options):
        for sub in ("screenshots", "logs", "test_reports"):
            (EVIDENCE_DIR / sub).mkdir(parents=True, exist_ok=True)
        with transaction.atomic():
            self._run()
            transaction.set_rollback(True)  # ne pas polluer la base de dev
        self.stdout.write(self.style.SUCCESS(
            f"Preuves generees dans {EVIDENCE_DIR}"
        ))

    # ------------------------------------------------------------------ #
    def _save(self, name, content):
        path = EVIDENCE_DIR / name
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = "wb" if isinstance(content, (bytes, bytearray)) else "w"
        kwargs = {} if mode == "wb" else {"encoding": "utf-8"}
        with open(path, mode, **kwargs) as fh:
            fh.write(content)
        self.stdout.write(f"  + {name}")

    def _html(self, resp):
        """Retourne le HTML en INLINANT la CSS externe (preuve auto-portante)."""
        import re

        html = resp.content.decode("utf-8")
        css_path = settings.BASE_DIR / "static" / "css" / "main.css"
        try:
            css = css_path.read_text(encoding="utf-8")
            # Lambda en remplacement : evite l'interpretation des \echappements.
            html = re.sub(r"<link[^>]+main\.css[^>]*>",
                          lambda _m: f"<style>{css}</style>", html)
        except OSError:
            pass
        # Inline Chart.js pour que les graphiques du dashboard fonctionnent hors ligne.
        js_path = settings.BASE_DIR / "static" / "js" / "chart.umd.min.js"
        try:
            js = js_path.read_text(encoding="utf-8")
            html = re.sub(r'<script[^>]+chart\.umd\.min\.js[^>]*></script>',
                          lambda _m: f"<script>{js}</script>", html)
        except OSError:
            pass
        return html

    def _run(self):
        c = Client(HTTP_HOST="localhost")

        # --- Acteurs + referentiel isoles ---
        coord = CustomUser.objects.create_user(
            username="ev_coord", password="pw", role=Role.COORDINATEUR,
            is_staff=True, is_superuser=True,
        )
        mu = CustomUser.objects.create_user(
            username="ev_master", password="pw", role=Role.MAITRE_ARTISAN,
            region=TunisianRegion.NABEUL,
        )
        au = CustomUser.objects.create_user(
            username="ev_appr", password="pw", role=Role.APPRENTI,
            region=TunisianRegion.NABEUL,
            birth_date=date.today() - timedelta(days=18 * 365),
        )
        craft = Craft.objects.create(
            name="Poterie (preuve)", region=TunisianRegion.NABEUL,
            risk_level=RiskLevel.MOYEN,
        )
        skills = [
            Skill.objects.create(name=f"Competence {i}", craft=craft,
                                 level=SkillLevel.DEBUTANT)
            for i in range(1, 5)
        ]
        master = Master.objects.create(
            user=mu, region=TunisianRegion.NABEUL, available_slots=2,
            years_experience=12,
        )
        master.crafts.set([craft])
        appr = Apprentice.objects.create(user=au, region=TunisianRegion.NABEUL)

        # ============================================================== #
        # SCENARIO 1 (succes)
        # ============================================================== #
        c.force_login(au)
        c.post(reverse("mentorship:request_create"), {
            "craft": craft.id, "region": appr.region, "availability": "week-ends",
        })
        req = MentorshipRequest.objects.filter(apprentice=appr).latest("id")

        c.force_login(coord)
        self._save("screenshots/scenario1/01_recommandations.html",
                   self._html(c.get(reverse("mentorship:request_detail", args=[req.id]))))

        # Override humain : on retient explicitement la reco #1 (validation tracee).
        c.post(reverse("mentorship:request_choose_master", args=[req.id, master.id]),
               {"reason": "Validation du coordinateur"})
        m = Mentorship.objects.filter(apprentice=appr).latest("id")
        c.force_login(mu)
        c.post(reverse("mentorship:master_decision", args=[m.id]), {"decision": "accept"})

        self._save("screenshots/scenario1/02_convention.pdf",
                   c.get(reverse("mentorship:convention_pdf", args=[m.id])).content)

        # ============================================================== #
        # SCENARIO 2 (succes) : sessions + validations + certification
        # ============================================================== #
        c.force_login(mu)
        c.post(reverse("mentorship:session_create", args=[m.id]), {
            "date": date.today().isoformat(), "hours": "100",
            "skills_worked": [skills[0].id], "notes": "Session intensive",
        })
        c.force_login(au)
        for sk in skills[:3]:
            c.post(reverse("mentorship:skill_validation_request", args=[m.id, sk.id]))
        c.force_login(mu)
        from apps.mentorship.models import SkillValidationRequest
        for val in SkillValidationRequest.objects.filter(mentorship=m):
            c.post(reverse("mentorship:skill_validation_decide", args=[val.id]),
                   {"decision": "approve"})

        c.force_login(coord)
        self._save("screenshots/scenario2/01_mentorat_detail.html",
                   self._html(c.get(reverse("mentorship:mentorship_detail", args=[m.id]))))

        # Cloture puis certification (criteres remplis).
        c.post(reverse("mentorship:transition", args=[m.id]),
               {"target": MentorshipState.CLOTUREE})
        c.post(reverse("mentorship:transition", args=[m.id]),
               {"target": MentorshipState.CERTIFIEE})
        self._save("screenshots/scenario2/02_mentorat_certifie.html",
                   self._html(c.get(reverse("mentorship:mentorship_detail", args=[m.id]))))

        # Dashboard + metriques + audit + export CSV.
        self._save("screenshots/dashboard/01_dashboard.html",
                   self._html(c.get(reverse("governance:dashboard"))))
        self._save("screenshots/dashboard/02_metriques.html",
                   self._html(c.get(reverse("governance:project_metrics"))))
        self._save("screenshots/dashboard/03_journal_audit.html",
                   self._html(c.get(reverse("governance:audit_log"))))
        self._save("logs/mentorats_export.csv",
                   c.get(reverse("governance:mentorships_export_csv")).content.decode("utf-8-sig"))

        # API REST + GraphQL (interfaces machine, criteres F4/F6).
        self._save("api/rest_mentorships.json",
                   c.get("/api/mentorships/").content.decode("utf-8"))
        self._save("api/rest_crafts.json",
                   c.get("/api/crafts/").content.decode("utf-8"))
        import json as _json
        gql = c.post("/graphql/",
                     data=_json.dumps({"query": "{ crafts { id name riskLevelDisplay } "
                                                "mentorships { id state totalHours } }"}),
                     content_type="application/json")
        self._save("api/graphql_query.json", gql.content.decode("utf-8"))

        # ============================================================== #
        # CAS D'ECHEC (refus propres + messages UI)
        # ============================================================== #
        # E1 : import CSV au schema invalide.
        c.force_login(coord)
        import io
        bad = io.BytesIO(b"colonne_fausse,autre\nx,y\n")
        bad.name = "mauvais.csv"
        self._save("screenshots/failures/01_import_schema.html",
                   self._html(c.post(reverse("catalog:skills_import"), {"csv_file": bad})))

        # E2 : apprenti tente de valider sa propre competence.
        new_val = SkillValidationRequest.objects.create(
            mentorship=m, skill=skills[3], requested_by=au,
        )
        c.force_login(au)
        resp = c.post(reverse("mentorship:skill_validation_decide", args=[new_val.id]),
                      {"decision": "approve"}, follow=True)
        self._save("screenshots/failures/02_apprenti_auto_validation.html", self._html(resp))

        # E3 : certification sans criteres (nouveau mentorat clos a 0 h).
        m2 = Mentorship.objects.create(apprentice=appr, master=master, craft=craft)
        transition(m2, MentorshipState.EN_REVUE, user=coord)
        transition(m2, MentorshipState.ACTIVE, user=coord)
        c.force_login(coord)
        c.post(reverse("mentorship:transition", args=[m2.id]),
               {"target": MentorshipState.CLOTUREE})
        resp = c.post(reverse("mentorship:transition", args=[m2.id]),
                      {"target": MentorshipState.CERTIFIEE}, follow=True)
        self._save("screenshots/failures/03_certification_sans_criteres.html", self._html(resp))

        # E4 : inscription d'un apprenti hors tranche d'age (refus + message).
        anon = Client(HTTP_HOST="localhost")
        resp = anon.post(reverse("accounts:register"), {
            "username": "trop_jeune", "email": "x@x.tn",
            "password1": "Hirfa2026!", "password2": "Hirfa2026!",
            "role": Role.APPRENTI, "region": TunisianRegion.TUNIS,
            "birth_date": (date.today() - timedelta(days=10 * 365)).isoformat(),
        })
        self._save("screenshots/failures/04_age_apprenti.html", self._html(resp))

        # ============================================================== #
        # LOGS structures (audit) — exportes AVANT le rollback
        # ============================================================== #
        self._export_logs()

        # Copie du JSON de couverture des permissions (ecrit par les tests).
        cov = settings.BASE_DIR / "permission_coverage.json"
        if cov.exists():
            shutil.copy(cov, EVIDENCE_DIR / "test_reports" / "permission_coverage.json")
            self.stdout.write("  + test_reports/permission_coverage.json")

    def _export_logs(self):
        """Exporte des extraits de logs structures (audit + refus) en JSONL."""
        import json

        from apps.core.constants import AuditResult
        from apps.core.models import AuditLog

        def dump(qs):
            return "\n".join(json.dumps({
                "timestamp": l.timestamp.isoformat(),
                "user": l.user.username if l.user else None,
                "role": l.user.get_role_display() if l.user else None,
                "action": l.action,
                "result": l.result,
                "reason": l.reason,
            }, ensure_ascii=False) for l in qs)

        all_logs = AuditLog.objects.select_related("user").order_by("timestamp")
        self._save("logs/audit_full.jsonl", dump(all_logs))
        self._save("logs/failures_blocked.jsonl",
                   dump(all_logs.filter(result=AuditResult.BLOCKED)))
