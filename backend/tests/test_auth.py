from tests.helpers import PASSWORD, register
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest
from app.core.security import hash_password, verify_password
from app.core.exceptions import UnauthorizedError, ForbiddenError

def test_register_returns_token_and_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Mia", "email": "Mia@Example.com", "password": PASSWORD, "organization_name": "Acme"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["user"]["email"] == "mia@example.com"  # normalised to lower case
    assert body["user"]["role"] == "owner"  # the registrant owns the new organization
    assert body["user"]["organization_name"] == "Acme"
    assert "password" not in body["user"] and "password_hash" not in body["user"]


def test_register_duplicate_email_conflicts(client):
    register(client, "dup@example.com", "owner")
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Other", "email": "DUP@example.com", "password": PASSWORD, "organization_name": "Other Co"},
    )
    assert response.status_code == 409


def test_register_rejects_weak_password(client):
    for password in ["short1", "onlyletters", "12345678"]:
        response = client.post(
            "/api/v1/auth/register",
            json={"name": "Mia", "email": "weak@example.com", "password": password, "organization_name": "Acme"},
        )
        assert response.status_code == 422, password


def test_login_success_and_me(client):
    register(client, "login@example.com", "owner")
    response = client.post("/api/v1/auth/login", json={"email": "login@example.com", "password": PASSWORD})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "login@example.com"


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    register(client, "real@example.com", "owner")
    wrong = client.post("/api/v1/auth/login", json={"email": "real@example.com", "password": "WrongPass123"})
    unknown = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_valid_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert bad.status_code == 401


def test_passwords_are_stored_hashed(client, db):
    from app.models.user import User

    register(client, "hash@example.com", "owner")
    user = db.query(User).filter_by(email="hash@example.com").one()
    assert user.password_hash != PASSWORD
    assert user.password_hash.startswith("$2")  # bcrypt



def test_change_password_success(client):
    headers = register(client, "change-password@example.com", "owner")

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": PASSWORD,
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Password updated successfully"

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "change-password@example.com", "password": PASSWORD},
    )
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "change-password@example.com", "password": "NewPassword456"},
    )

    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_change_password_rejects_wrong_current_password(client):
    headers = register(client, "wrong-current@example.com", "owner")

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": "WrongPassword123",
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
    )

    assert response.status_code == 401


def test_change_password_rejects_mismatched_confirmation(client):
    headers = register(client, "mismatch@example.com", "owner")

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": PASSWORD,
            "new_password": "NewPassword456",
            "confirm_password": "DifferentPassword789",
        },
    )

    assert response.status_code == 422


def test_change_password_rejects_weak_password(client):
    headers = register(client, "weak-change@example.com", "owner")

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": PASSWORD,
            "new_password": "weak",
            "confirm_password": "weak",
        },
    )

    assert response.status_code == 422


def test_change_password_requires_authentication(client):
    response = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": PASSWORD,
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
    )

    assert response.status_code == 401



    def change_password(self, user: User, data: ChangePasswordRequest) -> None:
        if not verify_password(data.current_password, user.password_hash):
            raise UnauthorizedError("Current password is incorrect")

        if data.current_password == data.new_password:
            raise ForbiddenError("New password must be different from current password")

        try:
            user.password_hash = hash_password(data.new_password)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

