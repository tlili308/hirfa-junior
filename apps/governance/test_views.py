"""Tests des vues de gouvernance (dashboard, audit, config, exports) et import."""

import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_dashboard_affiche_kpis(client, mentorship, coordinator):
    client.force_login(coordinator)
    resp = client.get(reverse("governance:dashboard"))
    assert resp.status_code == 200
    assert b"Tableau de bord" in resp.content
    assert b"abandon" in resp.content.lower()
    # Les graphiques sont alimentes (donnees JSON + Chart.js).
    assert b'id="charts-data"' in resp.content
    assert b"chart.umd.min.js" in resp.content


@pytest.mark.django_db
def test_dashboard_refuse_non_coordinateur(client, apprentice_user):
    client.force_login(apprentice_user)
    resp = client.get(reverse("governance:dashboard"))
    assert resp.status_code == 302  # redirige (acces refuse)


@pytest.mark.django_db
def test_audit_log_et_export(client, mentorship, coordinator):
    client.force_login(coordinator)
    assert client.get(reverse("governance:audit_log")).status_code == 200
    csv = client.get(reverse("governance:audit_export_csv"))
    assert csv["Content-Type"].startswith("text/csv")


@pytest.mark.django_db
def test_mentorships_export_csv(client, mentorship, coordinator):
    client.force_login(coordinator)
    resp = client.get(reverse("governance:mentorships_export_csv"))
    assert resp["Content-Type"].startswith("text/csv")
    assert b"Apprenti" in resp.content


@pytest.mark.django_db
def test_matching_config_modifiable(client, coordinator):
    client.force_login(coordinator)
    assert client.get(reverse("governance:matching_config")).status_code == 200
    resp = client.post(reverse("governance:matching_config"), {
        "max_distance_km": 200,
        "w_coverage": 60, "w_proximity": 25, "w_availability": 15,
        "weight_region": 40, "weight_craft": 30,
        "weight_skills": 20, "weight_slots": 10, "expected_sessions_per_month": 4,
        "abandon_threshold_days": 21, "min_hours_certification": 100,
        "min_skills_certification": 3,
    })
    assert resp.status_code == 302
    from apps.governance.models import MatchingConfig
    assert MatchingConfig.load().max_distance_km == 200


@pytest.mark.django_db
def test_import_csv_valide_via_vue(client, craft, coordinator):
    import io
    client.force_login(coordinator)
    content = ("craft,name,level,prerequisites\n"
               f"{craft.name},Preparation,DEBUTANT,\n").encode("utf-8")
    upload = io.BytesIO(content)
    upload.name = "skills.csv"
    resp = client.post(reverse("catalog:skills_import"), {"csv_file": upload})
    assert resp.status_code == 200
    assert b"importee" in resp.content


@pytest.mark.django_db
def test_import_csv_schema_invalide_via_vue(client, craft, coordinator):
    import io
    client.force_login(coordinator)
    upload = io.BytesIO(b"colonne_fausse\nvaleur\n")
    upload.name = "bad.csv"
    resp = client.post(reverse("catalog:skills_import"), {"csv_file": upload})
    assert resp.status_code == 200
    assert b"Schema invalide" in resp.content or b"refus" in resp.content.lower()
