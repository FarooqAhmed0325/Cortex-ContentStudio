from tests.helpers import approved_draft, create_brand, future, generate, marketer, reviewer, submit, review


def test_empty_marketer_dashboard_is_all_zeros(client):
    mkt = marketer(client)
    body = client.get("/api/v1/dashboard", headers=mkt).json()
    assert body["role"] == "marketer"
    assert set(body["stats"].values()) == {0}
    assert body["recent_content"] == [] and body["upcoming_schedules"] == []


def test_marketer_dashboard_reflects_stored_data(client):
    mkt, rev = marketer(client), reviewer(client)
    approved = approved_draft(client, mkt, rev)  # approved, then scheduled below
    client.post("/api/v1/calendar", json={"draft_id": approved["id"], "scheduled_at": future()}, headers=mkt)

    brand_id = client.get("/api/v1/brands", headers=mkt).json()[0]["id"]
    generate(client, mkt, brand_id, topic="Second piece of content")  # stays DRAFT
    in_review = generate(client, mkt, brand_id, topic="Third piece of content")
    submit(client, mkt, in_review["id"])
    create_brand(client, mkt, brand_name="Second Brand")

    body = client.get("/api/v1/dashboard", headers=mkt).json()
    assert body["stats"] == {
        "total_content": 3,
        "drafts": 1,
        "in_review": 1,
        "revision_requested": 0,
        "approved": 0,
        "scheduled": 1,
        "brands": 2,
    }
    assert len(body["recent_content"]) == 3
    assert body["recent_content"][0]["title"] == "Third piece of content"  # newest first
    assert len(body["upcoming_schedules"]) == 1
    assert body["upcoming_schedules"][0]["draft_id"] == approved["id"]


def test_dashboard_only_counts_own_content(client):
    mkt, rev = marketer(client, "a@example.com"), reviewer(client)
    approved_draft(client, mkt, rev)
    other = marketer(client, "b@example.com")
    assert client.get("/api/v1/dashboard", headers=other).json()["stats"]["total_content"] == 0


def test_reviewer_dashboard(client):
    mkt, rev = marketer(client), reviewer(client)
    brand = create_brand(client, mkt)
    first = generate(client, mkt, brand["id"], topic="First topic here")
    second = generate(client, mkt, brand["id"], topic="Second topic here")
    third = generate(client, mkt, brand["id"], topic="Third topic here")
    for draft in (first, second, third):
        submit(client, mkt, draft["id"])
    review(client, rev, first["id"], "APPROVED")
    review(client, rev, second["id"], "REVISION_REQUESTED", "Please tighten")

    body = client.get("/api/v1/dashboard", headers=rev).json()
    assert body["role"] == "reviewer"
    assert body["stats"] == {
        "pending_reviews": 1,
        "reviewed_by_me": 2,
        "approved_by_me": 1,
        "revisions_requested_by_me": 1,
    }
    assert [d["id"] for d in body["pending_reviews"]] == [third["id"]]
