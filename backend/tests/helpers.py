"""Small helpers that perform common API steps so each test stays short."""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

PASSWORD = "Password123"
BRAND = {
    "brand_name": "TechPro",
    "industry": "Technology",
    "description": "Gadgets and learning tools for students.",
    "brand_voice": "Professional",
    "personality": "Friendly",
    "target_audience": "Students",
    "writing_style": "Simple and informative",
    "preferred_words": "innovative, reliable",
    "avoided_words": "cheap, outdated",
}


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_org(
    client: TestClient, email: str, org: str = "Acme", name: str = "Olivia Owner", industry: str = "Technology"
) -> dict[str, str]:
    """Self-service organization registration: creates the organization and its single owner."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "email": email,
            "password": PASSWORD,
            "organization_name": org,
            "organization_industry": industry,
        },
    )
    assert response.status_code == 201, response.text
    return _auth(response.json()["access_token"])


def org_owner(client: TestClient, org: str = "default") -> dict[str, str]:
    """The owner of a named test organization (created on first use, cached per client)."""
    cache: dict[str, dict[str, str]] = client.__dict__.setdefault("_test_orgs", {})
    if org not in cache:
        cache[org] = register_org(client, f"owner-{org}@example.com", f"Org {org}")
    return cache[org]


def invite(client: TestClient, owner_headers: dict[str, str], email: str, role: str) -> Any:
    return client.post("/api/v1/team/invitations", json={"email": email, "role": role}, headers=owner_headers)


def token_from_link(link: str) -> str:
    return link.rsplit("/invite/", 1)[1]


def accept(client: TestClient, token: str, name: str = "Invited User", password: str = PASSWORD) -> Any:
    return client.post("/api/v1/invitations/accept", json={"token": token, "name": name, "password": password})


def register(
    client: TestClient, email: str, role: str = "marketer", name: str = "Test User", org: str = "default"
) -> dict[str, str]:
    """Create a user with the given role inside the named test organization.

    owner -> self-service registration; marketer/reviewer -> invited by that organization's owner and
    accepted through the real invitation flow (the same path a real employee takes)."""
    if role == "owner":
        return register_org(client, email, f"Org {org}", name)
    created = invite(client, org_owner(client, org), email, role)
    assert created.status_code == 201, created.text
    response = accept(client, token_from_link(created.json()["invite_link"]), name)
    assert response.status_code == 201, response.text
    return _auth(response.json()["access_token"])


def marketer(client: TestClient, email: str = "marketer@example.com", org: str = "default") -> dict[str, str]:
    return register(client, email, "marketer", "Mia Marketer", org)


def reviewer(client: TestClient, email: str = "reviewer@example.com", org: str = "default") -> dict[str, str]:
    return register(client, email, "reviewer", "Rex Reviewer", org)


def create_brand(client: TestClient, headers: dict[str, str], **overrides: Any) -> dict[str, Any]:
    response = client.post("/api/v1/brands", json={**BRAND, **overrides}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def generate(client: TestClient, headers: dict[str, str], brand_id: int, **overrides: Any) -> dict[str, Any]:
    payload = {
        "brand_id": brand_id,
        "content_type": "blog",
        "tone": "informative",
        "topic": "Benefits of Artificial Intelligence",
        **overrides,
    }
    response = client.post("/api/v1/content/generate", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def submit(client: TestClient, headers: dict[str, str], draft_id: int) -> dict[str, Any]:
    response = client.post(f"/api/v1/content/{draft_id}/submit-review", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def review(client: TestClient, headers: dict[str, str], draft_id: int, decision: str, feedback: str = "") -> Any:
    return client.post(
        f"/api/v1/content/{draft_id}/review",
        json={"decision": decision, "feedback": feedback},
        headers=headers,
    )


def approved_draft(client: TestClient, marketer_headers: dict[str, str], reviewer_headers: dict[str, str]) -> dict:
    """Marketer generates + submits, reviewer approves. Returns the approved draft."""
    brand = create_brand(client, marketer_headers)
    draft = generate(client, marketer_headers, brand["id"])
    submit(client, marketer_headers, draft["id"])
    response = review(client, reviewer_headers, draft["id"], "APPROVED")
    assert response.status_code == 200, response.text
    return response.json()["draft"]


def future(days: int = 7) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
