from datetime import datetime, timedelta, timezone

from tests.helpers import (
    approved_draft,
    create_brand,
    future,
    generate,
    marketer,
    register,
    reviewer,
)


def schedule(client, headers, draft_id, when=None):
    return client.post(
        "/api/v1/calendar",
        json={"draft_id": draft_id, "scheduled_at": when or future()},
        headers=headers,
    )


def month_range(days_from_now: int = 7) -> dict[str, str]:
    start = datetime.now(timezone.utc) - timedelta(days=1)
    return {"start": start.isoformat(), "end": (start + timedelta(days=days_from_now + 30)).isoformat()}


def test_unapproved_content_cannot_be_scheduled(client):
    mkt = marketer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    response = schedule(client, mkt, draft["id"])
    assert response.status_code == 409
    assert "approved" in response.json()["detail"].lower()


def test_schedule_approved_content(client):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)

    response = schedule(client, mkt, draft["id"])
    assert response.status_code == 201
    event = response.json()
    assert event["status"] == "SCHEDULED"
    assert event["draft_id"] == draft["id"]
    assert event["draft_title"] == draft["title"]

    assert client.get(f"/api/v1/content/{draft['id']}", headers=mkt).json()["status"] == "SCHEDULED"
    listed = client.get("/api/v1/calendar", params=month_range(), headers=mkt).json()
    assert [e["id"] for e in listed] == [event["id"]]


def test_cannot_schedule_twice(client):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    assert schedule(client, mkt, draft["id"]).status_code == 201
    assert schedule(client, mkt, draft["id"]).status_code == 409


def test_schedule_time_must_be_future_and_timezone_aware(client):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    assert schedule(client, mkt, draft["id"], past).status_code == 422
    naive = (datetime.now() + timedelta(days=3)).replace(tzinfo=None).isoformat()
    assert schedule(client, mkt, draft["id"], naive).status_code == 422
    # Still approved: nothing was scheduled.
    assert client.get(f"/api/v1/content/{draft['id']}", headers=mkt).json()["status"] == "APPROVED"


def test_reschedule_updates_the_same_event(client):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    event = schedule(client, mkt, draft["id"], future(3)).json()

    new_time = future(10)
    response = client.patch(f"/api/v1/calendar/{event['id']}", json={"scheduled_at": new_time}, headers=mkt)
    assert response.status_code == 200
    assert response.json()["id"] == event["id"]
    assert datetime.fromisoformat(response.json()["scheduled_at"].replace("Z", "+00:00")).date() == (
        datetime.fromisoformat(new_time).date()
    )
    listed = client.get("/api/v1/calendar", params=month_range(), headers=mkt).json()
    assert len(listed) == 1  # no duplicate entries

    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert client.patch(f"/api/v1/calendar/{event['id']}", json={"scheduled_at": past}, headers=mkt).status_code == 422


def test_cancel_returns_content_to_approved_and_allows_scheduling_again(client):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    event = schedule(client, mkt, draft["id"]).json()

    assert client.delete(f"/api/v1/calendar/{event['id']}", headers=mkt).status_code == 204
    assert client.get(f"/api/v1/content/{draft['id']}", headers=mkt).json()["status"] == "APPROVED"
    assert client.get("/api/v1/calendar", params=month_range(), headers=mkt).json() == []
    # A cancelled event cannot be cancelled or changed again...
    assert client.delete(f"/api/v1/calendar/{event['id']}", headers=mkt).status_code == 404
    # ...but the content can be scheduled afresh.
    assert schedule(client, mkt, draft["id"]).status_code == 201


def test_other_users_cannot_touch_my_schedule(client):
    mkt, rev = marketer(client), reviewer(client)
    other = register(client, "other@example.com", "marketer")
    draft = approved_draft(client, mkt, rev)
    event = schedule(client, mkt, draft["id"]).json()

    assert schedule(client, other, draft["id"]).status_code == 404
    assert client.patch(f"/api/v1/calendar/{event['id']}", json={"scheduled_at": future(9)}, headers=other).status_code == 404
    assert client.delete(f"/api/v1/calendar/{event['id']}", headers=other).status_code == 404
    assert client.get("/api/v1/calendar", params=month_range(), headers=other).json() == []
    # Reviewers do not use the calendar at all.
    assert client.get("/api/v1/calendar", params=month_range(), headers=rev).status_code == 403
    assert schedule(client, rev, draft["id"]).status_code == 403


def test_calendar_range_validation(client):
    mkt = marketer(client)
    bad = {"start": "2030-02-01T00:00:00Z", "end": "2030-01-01T00:00:00Z"}
    assert client.get("/api/v1/calendar", params=bad, headers=mkt).status_code == 422
    huge = {"start": "2030-01-01T00:00:00Z", "end": "2031-06-01T00:00:00Z"}
    assert client.get("/api/v1/calendar", params=huge, headers=mkt).status_code == 422
    assert client.get("/api/v1/calendar", headers=mkt).status_code == 422  # start/end required
