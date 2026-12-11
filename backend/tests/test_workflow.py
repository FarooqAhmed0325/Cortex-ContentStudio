"""Draft editing, library search, and the submit -> review -> approve / revise workflow."""

from tests.fakes import DEFAULT_RESPONSE
from tests.helpers import create_brand, generate, marketer, review, reviewer, submit


def setup(client):
    mkt = marketer(client)
    rev = reviewer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    return mkt, rev, brand, draft


def test_editing_keeps_original_ai_output(client):
    mkt, _, _, draft = setup(client)
    response = client.patch(
        f"/api/v1/content/{draft['id']}",
        json={"title": "My title", "final_content": "# Edited\n\nMy words."},
        headers=mkt,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "My title"
    assert body["final_content"] == "# Edited\n\nMy words."
    assert body["generated_content"] == DEFAULT_RESPONSE  # untouched


def test_update_validation(client):
    mkt, _, _, draft = setup(client)
    url = f"/api/v1/content/{draft['id']}"
    assert client.patch(url, json={}, headers=mkt).status_code == 422
    assert client.patch(url, json={"final_content": "   "}, headers=mkt).status_code == 422


def test_submit_locks_editing(client):
    mkt, _, _, draft = setup(client)
    submitted = submit(client, mkt, draft["id"])
    assert submitted["status"] == "IN_REVIEW"
    assert submitted["submitted_at"]
    locked = client.patch(f"/api/v1/content/{draft['id']}", json={"final_content": "sneaky"}, headers=mkt)
    assert locked.status_code == 409
    assert client.post(f"/api/v1/content/{draft['id']}/submit-review", headers=mkt).status_code == 409


def test_reviewer_queue_lists_submitted_content(client):
    mkt, rev, _, draft = setup(client)
    assert client.get("/api/v1/reviews/pending", headers=rev).json()["total"] == 0
    submit(client, mkt, draft["id"])
    queue = client.get("/api/v1/reviews/pending", headers=rev).json()
    assert queue["total"] == 1
    assert queue["items"][0]["id"] == draft["id"]
    assert queue["items"][0]["creator_name"] == "Mia Marketer"


def test_approve_records_reviewer_decision(client):
    mkt, rev, _, draft = setup(client)
    submit(client, mkt, draft["id"])
    response = review(client, rev, draft["id"], "APPROVED", "Looks great")
    assert response.status_code == 200
    body = response.json()
    assert body["draft"]["status"] == "APPROVED"
    assert body["review"]["decision"] == "APPROVED"
    assert body["review"]["reviewer_name"] == "Rex Reviewer"
    assert body["review"]["feedback"] == "Looks great"
    assert body["review"]["reviewed_at"]
    assert client.get("/api/v1/reviews/pending", headers=rev).json()["total"] == 0


def test_revision_requires_feedback(client):
    mkt, rev, _, draft = setup(client)
    submit(client, mkt, draft["id"])
    assert review(client, rev, draft["id"], "REVISION_REQUESTED", "").status_code == 422
    assert review(client, rev, draft["id"], "NOT_A_DECISION").status_code == 422


def test_revision_cycle_then_approval_keeps_full_history(client):
    mkt, rev, _, draft = setup(client)
    submit(client, mkt, draft["id"])
    requested = review(client, rev, draft["id"], "REVISION_REQUESTED", "Shorten the intro")
    assert requested.json()["draft"]["status"] == "REVISION_REQUESTED"

    # Marketer can edit again and resubmit.
    edit = client.patch(f"/api/v1/content/{draft['id']}", json={"final_content": "Shorter intro."}, headers=mkt)
    assert edit.status_code == 200
    assert submit(client, mkt, draft["id"])["status"] == "IN_REVIEW"
    assert review(client, rev, draft["id"], "APPROVED", "Better").json()["draft"]["status"] == "APPROVED"

    for headers in (mkt, rev):
        history = client.get(f"/api/v1/content/{draft['id']}/reviews", headers=headers).json()
        assert [h["decision"] for h in history] == ["REVISION_REQUESTED", "APPROVED"]
        assert history[0]["feedback"] == "Shorten the intro"


def test_cannot_review_content_that_is_not_in_review(client):
    mkt, rev, _, draft = setup(client)
    submit(client, mkt, draft["id"])
    assert review(client, rev, draft["id"], "APPROVED").status_code == 200
    assert review(client, rev, draft["id"], "APPROVED").status_code == 409  # already decided


def test_approved_content_cannot_be_edited_or_resubmitted(client):
    mkt, rev, _, draft = setup(client)
    submit(client, mkt, draft["id"])
    review(client, rev, draft["id"], "APPROVED")
    assert client.patch(f"/api/v1/content/{draft['id']}", json={"title": "x"}, headers=mkt).status_code == 409
    assert client.post(f"/api/v1/content/{draft['id']}/submit-review", headers=mkt).status_code == 409


def test_library_search_and_filters(client):
    mkt, _, brand, first = setup(client)
    generate(client, mkt, brand["id"], content_type="caption", topic="Summer sale 100% off", tone="humorous")
    submit(client, mkt, first["id"])

    def total(**params):
        return client.get("/api/v1/content", params=params, headers=mkt).json()["total"]

    assert total() == 2
    assert total(content_type="caption") == 1
    assert total(status="IN_REVIEW") == 1
    assert total(status="DRAFT") == 1
    assert total(search="summer") == 1
    assert total(search="100%") == 1  # wildcard characters are matched literally
    assert total(search="%") == 1
    assert total(search="nomatch") == 0
    assert total(content_type="caption", status="IN_REVIEW") == 0


def test_library_pagination(client):
    mkt, _, brand, _ = setup(client)
    for index in range(4):
        generate(client, mkt, brand["id"], topic=f"Topic number {index}")
    page = client.get("/api/v1/content", params={"page": 2, "page_size": 2}, headers=mkt).json()
    assert page["total"] == 5 and len(page["items"]) == 2 and page["page"] == 2


def test_templates_endpoint_lists_one_active_template_per_type(client):
    mkt = marketer(client)
    templates = client.get("/api/v1/templates", headers=mkt).json()
    assert sorted(t["content_type"] for t in templates) == ["advertisement", "blog", "caption"]
    assert all(t["is_active"] and t["version"] == 1 for t in templates)
