"""Scenarios 1, 2, 3, 14, 15: organization registration, one owner per organization, no public admin."""

import pytest

from app.models.organization import Organization
from app.models.user import User
from tests.helpers import PASSWORD, invite, org_owner, register_org


def _payload(**overrides):
    return {
        "name": "Olivia Owner",
        "email": "olivia@example.com",
        "password": PASSWORD,
        "organization_name": "Acme",
        "organization_industry": "Retail",
        **overrides,
    }


def test_company_a_and_company_b_register_independently(client, db):  # scenarios 1 and 2
    a = client.post("/api/v1/auth/register", json=_payload(email="a@example.com", organization_name="Company A"))
    b = client.post("/api/v1/auth/register", json=_payload(email="b@example.com", organization_name="Company B"))
    assert a.status_code == b.status_code == 201
    user_a, user_b = a.json()["user"], b.json()["user"]
    assert user_a["organization_id"] != user_b["organization_id"]
    assert user_a["organization_name"] == "Company A" and user_b["organization_name"] == "Company B"
    assert {o.name for o in db.query(Organization).all()} == {"Company A", "Company B"}


def test_each_company_has_exactly_one_owner_and_creator_is_it(client, db):  # scenario 3
    for email, org in [("a@example.com", "Company A"), ("b@example.com", "Company B")]:
        body = client.post("/api/v1/auth/register", json=_payload(email=email, organization_name=org)).json()
        assert body["user"]["role"] == "owner"
    for organization in db.query(Organization).all():
        owners = db.query(User).filter_by(organization_id=organization.id, role="owner").all()
        assert len(owners) == 1


def test_second_owner_is_impossible_via_api_and_database(client, db):  # scenario 14
    owner = org_owner(client, "a")
    # 1. API: owner is not an invitable role
    assert invite(client, owner, "x@example.com", "owner").status_code == 422
    assert invite(client, owner, "y@example.com", "platform_admin").status_code == 422
    # 2. Database: the partial unique index rejects a second owner even if code were buggy
    from sqlalchemy.exc import IntegrityError

    organization_id = db.query(User).filter_by(role="owner").one().organization_id
    db.add(User(name="Second", email="second@example.com", password_hash="x", role="owner", organization_id=organization_id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


@pytest.mark.parametrize("role", ["platform_admin", "owner", "marketer", "reviewer", "anything"])
def test_public_registration_cannot_choose_a_role(client, db, role):  # scenario 15
    response = client.post("/api/v1/auth/register", json=_payload(role=role))
    assert response.status_code == 422  # unknown field rejected
    assert db.query(User).count() == 0


def test_public_registration_never_creates_platform_admin(client, db):  # scenario 15
    client.post("/api/v1/auth/register", json=_payload())
    assert db.query(User).filter_by(role="platform_admin").count() == 0
    assert db.query(User).one().role == "owner"


def test_registration_is_one_transaction_no_orphans(client, db, monkeypatch):
    from app.repositories.user_repository import UserRepository

    def boom(self, user):
        raise RuntimeError("database exploded while creating the owner")

    monkeypatch.setattr(UserRepository, "add", boom)
    from fastapi.testclient import TestClient

    failing_client = TestClient(client.app, raise_server_exceptions=False)
    response = failing_client.post("/api/v1/auth/register", json=_payload())
    assert response.status_code == 500
    db.expire_all()
    assert db.query(Organization).count() == 0  # the organization was rolled back too
    assert db.query(User).count() == 0


def test_duplicate_email_does_not_create_an_organization(client, db):
    register_org(client, "dup@example.com", "First")
    response = client.post("/api/v1/auth/register", json=_payload(email="DUP@example.com", organization_name="Second"))
    assert response.status_code == 409
    assert db.query(Organization).count() == 1


def test_registration_audit_entry_is_written(client, db):
    from app.models.audit import AuditLog

    client.post("/api/v1/auth/register", json=_payload())
    assert db.query(AuditLog).filter_by(action="organization.registered").count() == 1
