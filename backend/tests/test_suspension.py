"""Scenario 16: suspended or deactivated organizations cannot use protected functionality."""

import pytest

from tests.helpers import PASSWORD, create_brand, marketer, org_owner, reviewer
from tests.test_platform_admin import admin  # noqa: F401  (fixture reuse)


def _set_status(client, admin_headers, org_id, status):
    response = client.patch(f"/api/v1/admin/organizations/{org_id}/status", json={"status": status}, headers=admin_headers)
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("status", ["suspended", "deactivated"])
def test_blocked_organization_cannot_use_the_app(client, admin, status):  # noqa: F811
    owner = org_owner(client, "a")
    mkt = marketer(client, "a-mkt@example.com", org="a")
    rev = reviewer(client, "a-rev@example.com", org="a")
    other_owner = org_owner(client, "b")
    org_id = client.get("/api/v1/auth/me", headers=owner).json()["organization_id"]
    create_brand(client, mkt)

    _set_status(client, admin, org_id, status)

    for headers in (owner, mkt, rev):  # existing tokens stop working at once
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 403
        assert client.get("/api/v1/dashboard", headers=headers).status_code == 403
    assert client.get("/api/v1/brands", headers=mkt).status_code == 403
    assert client.get("/api/v1/team", headers=owner).status_code == 403
    for email in ("owner-a@example.com", "a-mkt@example.com"):
        assert client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}).status_code == 403
    # other companies are unaffected
    assert client.get("/api/v1/dashboard", headers=other_owner).status_code == 200


def test_suspended_organization_cannot_issue_or_accept_invitations(client, admin):  # noqa: F811
    from tests.helpers import accept, invite, token_from_link

    owner = org_owner(client, "a")
    link = invite(client, owner, "late@example.com", "marketer").json()["invite_link"]
    org_id = client.get("/api/v1/auth/me", headers=owner).json()["organization_id"]
    _set_status(client, admin, org_id, "suspended")
    assert invite(client, owner, "x@example.com", "marketer").status_code == 403
    assert accept(client, token_from_link(link)).status_code == 410


def test_reactivating_an_organization_restores_access(client, admin):  # noqa: F811
    owner = org_owner(client, "a")
    org_id = client.get("/api/v1/auth/me", headers=owner).json()["organization_id"]
    _set_status(client, admin, org_id, "suspended")
    assert client.get("/api/v1/dashboard", headers=owner).status_code == 403
    _set_status(client, admin, org_id, "active")
    assert client.get("/api/v1/dashboard", headers=owner).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "owner-a@example.com", "password": PASSWORD}).status_code == 200
