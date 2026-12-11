"""Role and ownership rules, enforced by the API (not just the UI)."""

from tests.helpers import BRAND, create_brand, generate, marketer, register, reviewer, submit


def test_endpoints_require_authentication(client):
    for method, url in [
        ("get", "/api/v1/brands"),
        ("get", "/api/v1/content"),
        ("get", "/api/v1/dashboard"),
        ("get", "/api/v1/reviews/pending"),
        ("get", "/api/v1/calendar?start=2030-01-01T00:00:00Z&end=2030-02-01T00:00:00Z"),
    ]:
        assert getattr(client, method)(url).status_code == 401, url


def test_reviewer_cannot_manage_brands_or_generate(client):
    rev = reviewer(client)
    assert client.post("/api/v1/brands", json=BRAND, headers=rev).status_code == 403
    assert client.get("/api/v1/brands", headers=rev).status_code == 403
    payload = {"brand_id": 1, "content_type": "blog", "tone": "formal", "topic": "Anything here"}
    assert client.post("/api/v1/content/generate", json=payload, headers=rev).status_code == 403


def test_marketer_cannot_use_review_endpoints(client):
    mkt = marketer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    submit(client, mkt, draft["id"])
    assert client.get("/api/v1/reviews/pending", headers=mkt).status_code == 403
    response = client.post(
        f"/api/v1/content/{draft['id']}/review", json={"decision": "APPROVED"}, headers=mkt
    )
    assert response.status_code == 403


def test_marketer_cannot_see_another_organizations_records(client):
    owner = marketer(client, "owner@example.com")
    other = register(client, "other@example.com", "marketer", org="other")
    brand = create_brand(client, owner)
    draft = generate(client, owner, brand["id"])

    assert client.get(f"/api/v1/brands/{brand['id']}", headers=other).status_code == 404
    assert client.patch(f"/api/v1/brands/{brand['id']}", json={"industry": "x"}, headers=other).status_code == 404
    assert client.delete(f"/api/v1/brands/{brand['id']}", headers=other).status_code == 404
    assert client.get(f"/api/v1/content/{draft['id']}", headers=other).status_code == 404
    assert client.patch(f"/api/v1/content/{draft['id']}", json={"title": "x"}, headers=other).status_code == 404
    assert client.post(f"/api/v1/content/{draft['id']}/submit-review", headers=other).status_code == 404
    assert client.get("/api/v1/content", headers=other).json()["total"] == 0
    # Cannot generate with someone else's brand either.
    payload = {"brand_id": brand["id"], "content_type": "blog", "tone": "formal", "topic": "Anything here"}
    assert client.post("/api/v1/content/generate", json=payload, headers=other).status_code == 404


def test_reviewer_cannot_see_unsubmitted_drafts_or_edit(client):
    mkt = marketer(client)
    rev = reviewer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])

    assert client.get(f"/api/v1/content/{draft['id']}", headers=rev).status_code == 404
    assert client.get("/api/v1/content", headers=rev).json()["total"] == 0

    submit(client, mkt, draft["id"])
    assert client.get(f"/api/v1/content/{draft['id']}", headers=rev).status_code == 200
    # Reviewers read and decide, they never edit.
    assert client.patch(f"/api/v1/content/{draft['id']}", json={"title": "x"}, headers=rev).status_code == 403


def test_same_organization_colleagues_share_brands_but_not_each_others_drafts(client):
    first = marketer(client, "first@example.com")
    second = register(client, "second@example.com", "marketer")  # same organization
    brand = create_brand(client, first)
    draft = generate(client, first, brand["id"])

    # Brands are shared inside the organization ...
    assert client.get(f"/api/v1/brands/{brand['id']}", headers=second).status_code == 200
    # ... but a draft stays private to its creator.
    assert client.get(f"/api/v1/content/{draft['id']}", headers=second).status_code == 404
    assert client.get("/api/v1/content", headers=second).json()["total"] == 0
