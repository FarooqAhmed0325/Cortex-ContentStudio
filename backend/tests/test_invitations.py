"""Scenarios 4-8: invitations (create, accept, expiry, single use) and their security rules."""

from datetime import timedelta

from app.core.security import hash_token
from app.core.time import utcnow
from app.models.invitation import OrganizationInvitation
from app.models.user import User
from tests.helpers import PASSWORD, accept, invite, org_owner, token_from_link


def test_owner_invites_marketer_and_reviewer_in_both_companies(client, emails):  # scenarios 4 and 5
    for org in ("a", "b"):
        owner = org_owner(client, org)
        for role in ("marketer", "reviewer"):
            response = invite(client, owner, f"{role}-{org}@example.com", role)
            assert response.status_code == 201, response.text
            body = response.json()
            assert body["invitation"]["role"] == role and body["invitation"]["status"] == "pending"
            assert body["email_sent"] is True
    assert len(emails.sent) == 4


def test_email_contains_link_but_database_stores_only_a_hash(client, emails, db):
    body = invite(client, org_owner(client), "new@example.com", "marketer").json()
    token = token_from_link(body["invite_link"])
    assert token in emails.sent[0]["body"]
    stored = db.query(OrganizationInvitation).one()
    assert stored.token_hash == hash_token(token) and token not in stored.token_hash
    assert len(token) >= 40


def test_email_not_configured_is_reported_honestly(client):
    from app.services.email_service import DisabledEmailProvider, get_email_provider

    client.app.dependency_overrides[get_email_provider] = lambda: DisabledEmailProvider()
    body = invite(client, org_owner(client), "new@example.com", "reviewer").json()
    assert body["email_sent"] is False and body["email_error"]
    assert body["invite_link"]  # the owner can still share it manually


def test_email_failure_keeps_the_invitation(client, emails, db):
    emails.fail = True
    response = invite(client, org_owner(client), "new@example.com", "reviewer")
    assert response.status_code == 201
    assert response.json()["email_sent"] is False
    assert db.query(OrganizationInvitation).count() == 1


def test_acceptance_assigns_the_invited_organization_and_role(client, db):  # scenario 6
    owner_a, owner_b = org_owner(client, "a"), org_owner(client, "b")
    link_a = invite(client, owner_a, "mkt@example.com", "marketer").json()["invite_link"]
    link_b = invite(client, owner_b, "rev@example.com", "reviewer").json()["invite_link"]
    user_a = accept(client, token_from_link(link_a)).json()["user"]
    user_b = accept(client, token_from_link(link_b)).json()["user"]
    assert (user_a["role"], user_a["organization_name"]) == ("marketer", "Org a")
    assert (user_b["role"], user_b["organization_name"]) == ("reviewer", "Org b")
    assert user_a["email"] == "mkt@example.com"
    # and the new person can log in with the password they chose
    login = client.post("/api/v1/auth/login", json={"email": "mkt@example.com", "password": PASSWORD})
    assert login.status_code == 200


def test_lookup_shows_org_email_and_role_without_secrets(client):
    link = invite(client, org_owner(client, "a"), "mkt@example.com", "marketer").json()["invite_link"]
    response = client.post("/api/v1/invitations/lookup", json={"token": token_from_link(link)})
    assert response.status_code == 200
    assert response.json() == {
        "organization_name": "Org a",
        "email": "mkt@example.com",
        "role": "marketer",
        "expires_at": response.json()["expires_at"],
    }


def test_acceptance_cannot_override_role_org_or_email(client):
    link = invite(client, org_owner(client, "a"), "mkt@example.com", "marketer").json()["invite_link"]
    token = token_from_link(link)
    for extra in ({"role": "owner"}, {"organization_id": 1}, {"email": "evil@example.com"}):
        response = client.post(
            "/api/v1/invitations/accept", json={"token": token, "name": "Eve Evil", "password": PASSWORD, **extra}
        )
        assert response.status_code == 422, extra
    ok = accept(client, token)  # still usable afterwards
    assert ok.status_code == 201 and ok.json()["user"]["role"] == "marketer"


def test_expired_invitation_is_rejected(client, db):  # scenario 7
    link = invite(client, org_owner(client), "late@example.com", "marketer").json()["invite_link"]
    token = token_from_link(link)
    invitation = db.query(OrganizationInvitation).one()
    invitation.expires_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert client.post("/api/v1/invitations/lookup", json={"token": token}).status_code == 410
    assert accept(client, token).status_code == 410
    assert db.query(User).filter_by(email="late@example.com").count() == 0


def test_reused_token_is_rejected(client, db):  # scenario 8
    token = token_from_link(invite(client, org_owner(client), "once@example.com", "reviewer").json()["invite_link"])
    assert accept(client, token).status_code == 201
    second = accept(client, token, name="Someone Else")
    assert second.status_code == 404
    assert client.post("/api/v1/invitations/lookup", json={"token": token}).status_code == 404
    assert db.query(User).filter_by(email="once@example.com").count() == 1


def test_unknown_token_is_rejected(client):
    assert accept(client, "x" * 43).status_code == 404


def test_no_duplicate_pending_invitations_or_existing_users(client):
    owner = org_owner(client, "a")
    assert invite(client, owner, "dup@example.com", "marketer").status_code == 201
    assert invite(client, owner, "DUP@example.com", "reviewer").status_code == 409
    # an email that already has an account cannot be invited
    assert invite(client, owner, "owner-a@example.com", "reviewer").status_code == 409


def test_expired_pending_invitation_can_be_reissued(client, db):
    owner = org_owner(client)
    invite(client, owner, "again@example.com", "marketer")
    db.query(OrganizationInvitation).one().expires_at = utcnow() - timedelta(hours=1)
    db.commit()
    assert invite(client, owner, "again@example.com", "marketer").status_code == 201


def test_revoked_invitation_cannot_be_accepted(client):
    owner = org_owner(client)
    body = invite(client, owner, "gone@example.com", "marketer").json()
    assert client.delete(f"/api/v1/team/invitations/{body['invitation']['id']}", headers=owner).status_code == 204
    assert accept(client, token_from_link(body["invite_link"])).status_code == 404


def test_resend_invalidates_the_old_link(client):
    owner = org_owner(client)
    body = invite(client, owner, "re@example.com", "marketer").json()
    resent = client.post(f"/api/v1/team/invitations/{body['invitation']['id']}/resend", headers=owner).json()
    assert accept(client, token_from_link(body["invite_link"])).status_code == 404
    assert accept(client, token_from_link(resent["invite_link"])).status_code == 201


def test_only_owner_can_invite(client):
    from tests.helpers import marketer, reviewer

    for headers in (marketer(client), reviewer(client, "r@example.com")):
        assert invite(client, headers, "x@example.com", "marketer").status_code == 403
        assert client.get("/api/v1/team", headers=headers).status_code == 403
