"""Scenarios 9-13: one company can never reach another company's data or people.

Company A and Company B each have an owner, a marketer and a reviewer. B's data is created first,
then every A user tries to reach it by id. Cross-organization access must look like "not found"."""

import pytest

from tests.helpers import (
    BRAND,
    approved_draft,
    create_brand,
    future,
    generate,
    invite,
    org_owner,
    register,
    review,
    submit,
)


@pytest.fixture()
def world(client):
    people = {
        "a_owner": org_owner(client, "a"),
        "a_marketer": register(client, "a-mkt@example.com", "marketer", org="a"),
        "a_reviewer": register(client, "a-rev@example.com", "reviewer", org="a"),
        "b_owner": org_owner(client, "b"),
        "b_marketer": register(client, "b-mkt@example.com", "marketer", org="b"),
        "b_reviewer": register(client, "b-rev@example.com", "reviewer", org="b"),
    }
    brand = create_brand(client, people["b_marketer"])
    draft = generate(client, people["b_marketer"], brand["id"])
    people_b = {"brand": brand, "draft": draft}
    return {**people, **people_b}


def test_a_marketer_cannot_access_b_brands(client, world):  # scenario 9
    brand_id = world["brand"]["id"]
    for who in ("a_marketer", "a_owner"):
        h = world[who]
        assert client.get(f"/api/v1/brands/{brand_id}", headers=h).status_code == 404
        assert client.patch(f"/api/v1/brands/{brand_id}", json={"industry": "x"}, headers=h).status_code == 404
        assert client.delete(f"/api/v1/brands/{brand_id}", headers=h).status_code == 404
        assert client.get("/api/v1/brands", headers=h).json() == []
    # B's brand is untouched
    assert client.get(f"/api/v1/brands/{brand_id}", headers=world["b_marketer"]).json()["industry"] == "Technology"


def test_a_marketer_cannot_generate_with_b_brand(client, world):  # scenario 9
    payload = {"brand_id": world["brand"]["id"], "content_type": "blog", "tone": "formal", "topic": "Anything here"}
    assert client.post("/api/v1/content/generate", json=payload, headers=world["a_marketer"]).status_code == 404


def test_same_brand_name_is_allowed_in_different_companies(client, world):
    assert client.post("/api/v1/brands", json=BRAND, headers=world["a_marketer"]).status_code == 201


def test_a_marketer_cannot_access_b_content(client, world):  # scenario 10
    draft_id = world["draft"]["id"]
    for who in ("a_marketer", "a_owner"):
        h = world[who]
        assert client.get(f"/api/v1/content/{draft_id}", headers=h).status_code == 404
        assert client.patch(f"/api/v1/content/{draft_id}", json={"title": "hacked"}, headers=h).status_code == 404
        assert client.post(f"/api/v1/content/{draft_id}/submit-review", headers=h).status_code == 404
        assert client.get(f"/api/v1/content/{draft_id}/reviews", headers=h).status_code == 404
        assert client.get("/api/v1/content", headers=h).json()["total"] == 0


def test_a_reviewer_cannot_review_b_content(client, world):  # scenario 11
    draft_id = world["draft"]["id"]
    submit(client, world["b_marketer"], draft_id)
    a_rev = world["a_reviewer"]
    assert client.get(f"/api/v1/content/{draft_id}", headers=a_rev).status_code == 404
    assert review(client, a_rev, draft_id, "APPROVED").status_code == 404
    assert client.get("/api/v1/reviews/pending", headers=a_rev).json()["total"] == 0
    assert client.get(f"/api/v1/content/{draft_id}/reviews", headers=a_rev).status_code == 404
    # B's own reviewer sees it, and the draft is still waiting for review
    assert client.get("/api/v1/reviews/pending", headers=world["b_reviewer"]).json()["total"] == 1
    assert client.get(f"/api/v1/content/{draft_id}", headers=world["b_marketer"]).json()["status"] == "IN_REVIEW"


def test_a_user_cannot_access_b_calendar_or_exports(client, world):  # scenario 12
    draft = generate(client, world["b_marketer"], world["brand"]["id"])
    submit(client, world["b_marketer"], draft["id"])

    approval = review(
        client, world["b_reviewer"], draft["id"], "APPROVED"
    )
    assert approval.status_code == 200, approval.text

    approved = approval.json()["draft"]

    event = client.post(
        "/api/v1/calendar", json={"draft_id": approved["id"], "scheduled_at": future()}, headers=world["b_marketer"]
    ).json()
    export = client.post(
        "/api/v1/exports", json={"draft_id": approved["id"], "file_format": "txt"}, headers=world["b_marketer"]
    ).json()

    for who in ("a_marketer", "a_owner"):
        h = world[who]
        # cannot schedule / export B's draft
        assert client.post("/api/v1/calendar", json={"draft_id": approved["id"], "scheduled_at": future()}, headers=h).status_code == 404
        assert client.post("/api/v1/exports", json={"draft_id": approved["id"], "file_format": "txt"}, headers=h).status_code == 404
        # cannot touch B's schedule or download B's export
        assert client.patch(f"/api/v1/calendar/{event['id']}", json={"scheduled_at": future(9)}, headers=h).status_code == 404
        assert client.delete(f"/api/v1/calendar/{event['id']}", headers=h).status_code == 404
        assert client.get(f"/api/v1/exports/{export['id']}/download", headers=h).status_code == 404
        listing = client.get("/api/v1/calendar?start=2020-01-01T00:00:00Z&end=2020-03-01T00:00:00Z", headers=h)
        assert listing.json() == []
    # the reviewer role cannot reach calendar/exports at all
    assert client.get(f"/api/v1/exports/{export['id']}/download", headers=world["a_reviewer"]).status_code == 403
    # B can still download its own file
    assert client.get(f"/api/v1/exports/{export['id']}/download", headers=world["b_marketer"]).status_code == 200


def test_dashboards_only_count_own_organization(client, world):
    body = client.get("/api/v1/dashboard", headers=world["a_marketer"]).json()
    assert body["stats"]["total_content"] == 0 and body["stats"]["brands"] == 0
    assert body["recent_content"] == []
    assert client.get("/api/v1/dashboard", headers=world["a_reviewer"]).json()["stats"]["pending_reviews"] == 0


def test_owner_cannot_manage_other_organizations_employees(client, world, db):  # scenario 13
    from app.models.user import User

    b_marketer_id = db.query(User).filter_by(email="b-mkt@example.com").one().id
    b_owner_id = db.query(User).filter_by(email="owner-b@example.com").one().id
    a_owner = world["a_owner"]
    assert client.post(f"/api/v1/team/members/{b_marketer_id}/deactivate", headers=a_owner).status_code == 404
    assert client.post(f"/api/v1/team/members/{b_owner_id}/deactivate", headers=a_owner).status_code == 404
    db.expire_all()
    assert db.get(User, b_marketer_id).is_active is True
    team = client.get("/api/v1/team", headers=a_owner).json()
    assert {m["email"] for m in team["members"]} == {"owner-a@example.com", "a-mkt@example.com", "a-rev@example.com"}


def test_owner_cannot_revoke_or_resend_other_organizations_invitations(client, world):  # scenario 13
    created = invite(client, world["b_owner"], "pending@example.com", "marketer").json()
    invitation_id = created["invitation"]["id"]

    assert client.delete(
        f"/api/v1/team/invitations/{invitation_id}",
        headers=world["a_owner"]
    ).status_code == 404

    assert client.post(
        f"/api/v1/team/invitations/{invitation_id}/resend",
        headers=world["a_owner"]
    ).status_code == 404

    team_a = client.get("/api/v1/team", headers=world["a_owner"]).json()

    assert all(
        invitation["email"] != "pending@example.com"
        for invitation in team_a["invitations"]
    )


def test_client_supplied_organization_id_is_ignored(client, world):
    """Even if a client sneaks organization_id into a request body, it is not used."""
    org_b = client.get("/api/v1/auth/me", headers=world["b_owner"]).json()["organization_id"]
    response = client.post("/api/v1/brands", json={**BRAND, "organization_id": org_b}, headers=world["a_marketer"])
    assert response.status_code == 201
    a_org = client.get("/api/v1/auth/me", headers=world["a_marketer"]).json()["organization_id"]
    assert a_org != org_b
    assert client.get("/api/v1/brands", headers=world["b_marketer"]).json()[0]["id"] == world["brand"]["id"]
    assert len(client.get("/api/v1/brands", headers=world["b_marketer"]).json()) == 1
