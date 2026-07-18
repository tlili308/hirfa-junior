"""Tests des metriques projet (PDF section 10)."""

import pytest
from django.urls import reverse

from apps.governance import metrics


@pytest.mark.django_db
def test_all_metrics_retourne_six(mentorship):
    result = metrics.all_metrics()
    assert len(result) == 6
    keys = {m["key"] for m in result}
    assert keys == {
        "workflow_completion", "data_validation", "alert_precision",
        "recovery", "security_coverage", "reproducibility",
    }


@pytest.mark.django_db
def test_reproducibility_inclut_checklist(mentorship):
    repro = next(m for m in metrics.all_metrics() if m["key"] == "reproducibility")
    assert "checks" in repro
    assert repro["value"] is not None


@pytest.mark.django_db
def test_recovery_effectiveness_100_si_refus_explicites(mentorship, coordinator):
    from apps.core.services import deny
    from apps.core.exceptions import RuleViolation
    try:
        deny(user=coordinator, action="TEST", message="raison explicite")
    except RuleViolation:
        pass
    rec = next(m for m in metrics.all_metrics() if m["key"] == "recovery")
    assert rec["value"] == 100.0


@pytest.mark.django_db
def test_page_metriques_accessible(client, coordinator, mentorship):
    client.force_login(coordinator)
    resp = client.get(reverse("governance:project_metrics"))
    assert resp.status_code == 200
    assert b"Workflow completion" in resp.content
