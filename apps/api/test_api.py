"""Tests de l'API REST (DRF) et du endpoint GraphQL."""

import json

import pytest


# --------------------------- REST --------------------------- #
@pytest.mark.django_db
def test_api_exige_authentification(client):
    resp = client.get("/api/crafts/")
    assert resp.status_code in (401, 403)


@pytest.mark.django_db
def test_coordinateur_liste_crafts(client, coordinator, craft):
    client.force_login(coordinator)
    resp = client.get("/api/crafts/")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 1


@pytest.mark.django_db
def test_mentorships_scopes_par_role(client, mentorship, apprentice_user, coordinator):
    # L'apprenti ne voit que ses mentorats.
    client.force_login(apprentice_user)
    data = client.get("/api/mentorships/").json()
    assert data["count"] == 1
    # Le coordinateur voit tout.
    client.force_login(coordinator)
    assert client.get("/api/mentorships/").json()["count"] >= 1


@pytest.mark.django_db
def test_recommendations_reservees_coordinateur(client, apprentice_user, coordinator):
    client.force_login(apprentice_user)
    assert client.get("/api/recommendations/").status_code == 403
    client.force_login(coordinator)
    assert client.get("/api/recommendations/").status_code == 200


@pytest.mark.django_db
def test_audit_reserve_coordinateur(client, apprentice_user, coordinator):
    client.force_login(apprentice_user)
    assert client.get("/api/audit/").status_code == 403
    client.force_login(coordinator)
    assert client.get("/api/audit/").status_code == 200


# --------------------------- GraphQL --------------------------- #
def _gql(client, query):
    return client.post("/graphql/", data=json.dumps({"query": query}),
                       content_type="application/json")


@pytest.mark.django_db
def test_graphql_crafts(client, coordinator, craft):
    client.force_login(coordinator)
    resp = _gql(client, "{ crafts { id name riskLevelDisplay } }")
    assert resp.status_code == 200
    data = resp.json()["data"]["crafts"]
    assert any(c["name"] == craft.name for c in data)


@pytest.mark.django_db
def test_graphql_skill_prerequisites(client, coordinator, craft, skills):
    skills[1].prerequisites.add(skills[0])
    client.force_login(coordinator)
    resp = _gql(client, f'{{ skill(id: {skills[1].id}) {{ name prerequisites {{ id }} }} }}')
    data = resp.json()["data"]["skill"]
    assert len(data["prerequisites"]) == 1


@pytest.mark.django_db
def test_graphql_mentorships_scope(client, mentorship, apprentice_user):
    client.force_login(apprentice_user)
    resp = _gql(client, "{ mentorships { id state } }")
    assert resp.status_code == 200
    assert len(resp.json()["data"]["mentorships"]) == 1
