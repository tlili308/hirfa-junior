"""Tests de l'export asynchrone (Track A) : worker, statut, telechargement."""

import pytest
from django.urls import reverse

from apps.core.constants import JobStatus
from apps.core.jobs import run_export_job
from apps.core.models import ExportJob


@pytest.mark.django_db
def test_worker_genere_pdf_et_passe_a_done(mentorship, coordinator):
    job = ExportJob.objects.create(
        user=coordinator, job_type="CONVENTION_PDF", object_id=mentorship.id
    )
    run_export_job(job.id)
    job.refresh_from_db()
    assert job.status == JobStatus.DONE
    assert bytes(job.result)[:4] == b"%PDF"
    assert job.finished_at is not None


@pytest.mark.django_db
def test_worker_echoue_proprement(coordinator):
    """Cible inexistante -> FAILED + message, jamais d'echec silencieux."""
    job = ExportJob.objects.create(
        user=coordinator, job_type="CONVENTION_PDF", object_id=999999
    )
    run_export_job(job.id)
    job.refresh_from_db()
    assert job.status == JobStatus.FAILED
    assert job.error


@pytest.mark.django_db
def test_statut_json_pollable(client, mentorship, coordinator):
    job = ExportJob.objects.create(
        user=coordinator, job_type="CONVENTION_PDF", object_id=mentorship.id,
        status=JobStatus.RUNNING,
    )
    client.force_login(coordinator)
    resp = client.get(reverse("mentorship:export_status_json", args=[job.id]))
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == JobStatus.RUNNING
    assert data["finished"] is False


@pytest.mark.django_db
def test_telechargement_apres_done(client, mentorship, coordinator):
    job = ExportJob.objects.create(
        user=coordinator, job_type="CONVENTION_PDF", object_id=mentorship.id
    )
    run_export_job(job.id)
    client.force_login(coordinator)
    resp = client.get(reverse("mentorship:export_download", args=[job.id]))
    assert resp.status_code == 200
    assert resp["Content-Type"] == "application/pdf"
    assert resp.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_deux_jobs_isoles(mentorship, coordinator):
    """Concurrence-safe : deux jobs evoluent independamment vers DONE."""
    j1 = ExportJob.objects.create(user=coordinator, object_id=mentorship.id)
    j2 = ExportJob.objects.create(user=coordinator, object_id=mentorship.id)
    run_export_job(j1.id)
    run_export_job(j2.id)
    j1.refresh_from_db(); j2.refresh_from_db()
    assert j1.status == JobStatus.DONE and j2.status == JobStatus.DONE
