"""
Taches asynchrones legeres (Track A) : execution dans un thread, statut
interrogeable via le modele ExportJob. Aucune infrastructure externe (broker,
worker) : suffisant pour la demonstration et concurrence-safe.

Concurrence-safe : les mises a jour de statut utilisent QuerySet.update()
(ecriture atomique au niveau ligne), chaque job est isole (sa propre ligne), et
chaque thread libere sa connexion DB en fin d'execution.
"""

import threading

from django.db import connection
from django.utils import timezone

from apps.core.constants import JobStatus
from apps.core.models import ExportJob


def run_export_job(job_id: int) -> None:
    """
    Worker : genere le document de l'ExportJob et met a jour son statut.

    Appelable directement (tests, synchrone) ou via un thread (start_export).
    """
    try:
        job = ExportJob.objects.get(pk=job_id)
        ExportJob.objects.filter(pk=job_id).update(status=JobStatus.RUNNING)

        # Pour l'instant un seul type : convention de mentorat en PDF.
        from apps.core.exports import convention_pdf_bytes
        from apps.mentorship.models import Mentorship

        mentorship = Mentorship.objects.get(pk=job.object_id)
        data = convention_pdf_bytes(mentorship)

        ExportJob.objects.filter(pk=job_id).update(
            status=JobStatus.DONE,
            result=data,
            finished_at=timezone.now(),
        )
    except Exception as exc:  # echec controle : jamais d'echec silencieux
        ExportJob.objects.filter(pk=job_id).update(
            status=JobStatus.FAILED,
            error=str(exc),
            finished_at=timezone.now(),
        )
    finally:
        # Libere la connexion DB ouverte par le thread (hors thread principal).
        if threading.current_thread() is not threading.main_thread():
            connection.close()


def start_export(*, user, mentorship, job_type="CONVENTION_PDF") -> ExportJob:
    """Cree un ExportJob (PENDING) et lance le worker en arriere-plan."""
    job = ExportJob.objects.create(
        user=user,
        job_type=job_type,
        object_id=mentorship.id,
        filename=f"convention_mentorat_{mentorship.id}.pdf",
    )
    thread = threading.Thread(target=run_export_job, args=(job.id,), daemon=True)
    thread.start()
    return job
