"""Owner team management inside one organization."""

from app.models.user import User
from tests.helpers import PASSWORD, marketer, org_owner, register, reviewer


def test_owner_sees_team_and_stats(client):
    owner = org_owner(client)
    marketer(client)
    reviewer(client)
    team = client.get("/api/v1/team", headers=owner).json()
    assert team["organization"]["status"] == "active"
    assert team["stats"]["members"] == 3 and team["stats"]["owners"] == 1
    assert team["stats"]["marketers"] == 1 and team["stats"]["reviewers"] == 1
    assert {m["role"] for m in team["members"]} == {"owner", "marketer", "reviewer"}
    assert all("password" not in m and "password_hash" not in m for m in team["members"])


def test_deactivated_employee_loses_access_immediately_and_can_return(client, db):
    owner = org_owner(client)
    mkt = marketer(client)
    member_id = db.query(User).filter_by(email="marketer@example.com").one().id
    assert client.get("/api/v1/brands", headers=mkt).status_code == 200

    assert client.post(f"/api/v1/team/members/{member_id}/deactivate", headers=owner).status_code == 200
    assert client.get("/api/v1/brands", headers=mkt).status_code == 403  # token issued earlier no longer works
    login = client.post("/api/v1/auth/login", json={"email": "marketer@example.com", "password": PASSWORD})
    assert login.status_code == 403

    assert client.post(f"/api/v1/team/members/{member_id}/reactivate", headers=owner).status_code == 200
    assert client.get("/api/v1/brands", headers=mkt).status_code == 200


def test_owner_cannot_deactivate_themselves(client, db):
    owner = org_owner(client)
    owner_id = db.query(User).filter_by(role="owner").one().id
    assert client.post(f"/api/v1/team/members/{owner_id}/deactivate", headers=owner).status_code == 409


def test_employee_cannot_change_own_role_or_organization(client, db):
    mkt = marketer(client)
    me = client.get("/api/v1/auth/me", headers=mkt).json()
    for method, url in [("patch", "/api/v1/auth/me"), ("put", "/api/v1/auth/me")]:
        assert getattr(client, method)(url, json={"role": "owner", "organization_id": 999}, headers=mkt).status_code in (404, 405)
    db.expire_all()
    user = db.query(User).filter_by(email="marketer@example.com").one()
    assert user.role == "marketer" and user.organization_id == me["organization_id"]
    # and the team endpoints stay closed to them
    assert client.post("/api/v1/team/members/1/deactivate", headers=mkt).status_code == 403


def test_owner_can_use_the_content_features_of_a_marketer(client):
    owner = org_owner(client)
    from tests.helpers import create_brand, generate

    brand = create_brand(client, owner)
    assert generate(client, owner, brand["id"])["status"] == "DRAFT"
    assert client.get("/api/v1/dashboard", headers=owner).json()["role"] == "owner"


def test_owner_cannot_review(client):
    owner = org_owner(client)
    assert client.get("/api/v1/reviews/pending", headers=owner).status_code == 403


def test_users_from_register_helper_are_in_same_org(client):
    a = register(client, "x1@example.com", "marketer")
    b = register(client, "x2@example.com", "reviewer")
    assert (
        client.get("/api/v1/auth/me", headers=a).json()["organization_id"]
        == client.get("/api/v1/auth/me", headers=b).json()["organization_id"]
    )
