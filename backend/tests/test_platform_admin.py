"""Scenario 17 and the admin boundaries: metadata yes, company content no, no public way in."""

import pytest

from app.cli import create_platform_admin
from app.models.audit import AuditLog
from tests.helpers import PASSWORD, create_brand, generate, marketer, org_owner, reviewer


@pytest.fixture()
def admin(client, db):
    create_platform_admin("Alex Admin", "admin@example.com", PASSWORD, db_session=db)
    response = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "platform_admin"
    assert response.json()["user"]["organization_id"] is None
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def two_companies(client):
    org_owner(client, "a")
    marketer(client, "a-mkt@example.com", org="a")
    reviewer(client, "a-rev@example.com", org="a")
    org_owner(client, "b")


def test_admin_sees_organizations_owner_and_employees(client, admin, two_companies):  # scenario 17
    listing = client.get("/api/v1/admin/organizations", headers=admin).json()
    assert listing["total"] == 2
    by_name = {o["name"]: o for o in listing["items"]}
    assert by_name["Org a"]["owner_email"] == "owner-a@example.com"
    assert by_name["Org a"]["member_count"] == 3 and by_name["Org b"]["member_count"] == 1

    detail = client.get(f"/api/v1/admin/organizations/{by_name['Org a']['id']}", headers=admin).json()
    assert detail["owner"]["email"] == "owner-a@example.com"
    assert {m["role"] for m in detail["members"]} == {"owner", "marketer", "reviewer"}
    assert all("created_at" in m and "is_active" in m for m in detail["members"])
    assert "password_hash" not in str(detail)


def test_admin_search_and_filter(client, admin, two_companies):
    assert client.get("/api/v1/admin/organizations?search=Org b", headers=admin).json()["total"] == 1
    assert client.get("/api/v1/admin/organizations?search=owner-a@", headers=admin).json()["total"] == 1
    assert client.get("/api/v1/admin/organizations?status=suspended", headers=admin).json()["total"] == 0


def test_admin_platform_stats(client, admin, two_companies):
    stats = client.get("/api/v1/admin/stats", headers=admin).json()
    assert stats["organizations_total"] == 2 and stats["organizations_by_status"]["active"] == 2
    assert stats["owners"] == 2 and stats["marketers"] == 1 and stats["reviewers"] == 1


def test_admin_cannot_read_company_content(client, admin):
    mkt = marketer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    for url in [
        "/api/v1/brands",
        f"/api/v1/brands/{brand['id']}",
        "/api/v1/content",
        f"/api/v1/content/{draft['id']}",
        "/api/v1/dashboard",
        "/api/v1/reviews/pending",
        "/api/v1/team",
    ]:
        assert client.get(url, headers=admin).status_code == 403, url
    detail = client.get("/api/v1/admin/organizations/1", headers=admin).json()
    assert detail["counts"]["content_items"] == 1 and detail["counts"]["brands"] == 1  # counts only
    assert "final_content" not in str(detail) and "brand_voice" not in str(detail)


def test_organization_users_cannot_use_admin_endpoints(client, two_companies):
    for h in (org_owner(client, "a"), marketer(client, "a-second-mkt@example.com", org="a")):
        assert client.get("/api/v1/admin/organizations", headers=h).status_code == 403
        assert client.get("/api/v1/admin/stats", headers=h).status_code == 403
        assert client.patch("/api/v1/admin/organizations/1/status", json={"status": "suspended"}, headers=h).status_code == 403
        assert client.get("/api/v1/admin/audit-logs", headers=h).status_code == 403
    assert client.get("/api/v1/admin/stats").status_code == 401


def test_status_changes_are_audited(client, admin, db, two_companies):
    response = client.patch(
        "/api/v1/admin/organizations/1/status", json={"status": "suspended", "reason": "unpaid"}, headers=admin
    )
    assert response.status_code == 200 and response.json()["organization"]["status"] == "suspended"
    entry = db.query(AuditLog).filter_by(action="organization.status_changed").one()
    assert entry.details == {"from": "active", "to": "suspended", "reason": "unpaid"}
    assert entry.actor_id is not None and entry.organization_id == 1
    logs = client.get("/api/v1/admin/audit-logs", headers=admin).json()
    assert any(l["action"] == "organization.status_changed" for l in logs)


def test_unknown_organization_and_bad_status(client, admin):
    assert client.get("/api/v1/admin/organizations/999", headers=admin).status_code == 404
    assert client.patch("/api/v1/admin/organizations/1/status", json={"status": "deleted"}, headers=admin).status_code == 422


def test_cli_audits_and_refuses_duplicates_and_weak_passwords(db):
    create_platform_admin("Alex Admin", "a@example.com", PASSWORD, db_session=db)
    assert db.query(AuditLog).filter_by(action="platform_admin.created").count() == 1
    with pytest.raises(SystemExit):
        create_platform_admin("Alex Admin", "a@example.com", PASSWORD, db_session=db)
    with pytest.raises(SystemExit):
        create_platform_admin("Alex Admin", "b@example.com", "weak", db_session=db)
