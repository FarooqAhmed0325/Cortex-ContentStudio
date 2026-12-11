from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import get_settings
from app.services.export_service import parse_blocks, slugify
from tests.helpers import approved_draft, create_brand, generate, marketer, register, reviewer

SIGNATURES = {"txt": b"", "pdf": b"%PDF", "docx": b"PK"}


def export(client, headers, draft_id, file_format):
    return client.post("/api/v1/exports", json={"draft_id": draft_id, "file_format": file_format}, headers=headers)


def test_unapproved_content_cannot_be_exported(client):
    mkt = marketer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    assert export(client, mkt, draft["id"], "pdf").status_code == 409


@pytest.mark.parametrize("file_format", ["txt", "pdf", "docx"])
def test_export_and_download_each_format(client, file_format):
    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)

    created = export(client, mkt, draft["id"], file_format)
    assert created.status_code == 201
    record = created.json()
    assert record["file_format"] == file_format
    assert record["file_name"].endswith(f".{file_format}")

    download = client.get(f"/api/v1/exports/{record['id']}/download", headers=mkt)
    assert download.status_code == 200
    assert download.content.startswith(SIGNATURES[file_format])
    assert len(download.content) > 50
    assert "attachment" in download.headers["content-disposition"]
    if file_format == "txt":
        assert "Benefits of AI" in download.text


def test_export_metadata_is_stored_and_file_is_in_export_dir(client, db):
    from app.models.export import ExportRecord

    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    record = export(client, mkt, draft["id"], "pdf").json()

    row = db.get(ExportRecord, record["id"])
    assert row.draft_id == draft["id"]
    assert row.file_format == "pdf"
    # Only a generated key is stored, never a path.
    assert "/" not in row.storage_key and "\\" not in row.storage_key
    assert (get_settings().export_path / row.storage_key).is_file()


def test_scheduled_content_can_still_be_exported(client):
    from tests.helpers import future

    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    client.post("/api/v1/calendar", json={"draft_id": draft["id"], "scheduled_at": future()}, headers=mkt)
    assert export(client, mkt, draft["id"], "docx").status_code == 201


def test_other_users_cannot_export_or_download(client):
    mkt, rev = marketer(client), reviewer(client)
    other = register(client, "other@example.com", "marketer")
    draft = approved_draft(client, mkt, rev)
    record = export(client, mkt, draft["id"], "txt").json()

    assert export(client, other, draft["id"], "txt").status_code == 404
    assert client.get(f"/api/v1/exports/{record['id']}/download", headers=other).status_code == 404
    assert client.get(f"/api/v1/exports/{record['id']}/download", headers=rev).status_code == 403
    assert client.get(f"/api/v1/exports/{record['id']}/download").status_code == 401
    assert client.get("/api/v1/exports/99999/download", headers=mkt).status_code == 404


def test_tampered_storage_key_cannot_escape_export_dir(client, db):
    from app.models.export import ExportRecord

    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    record = export(client, mkt, draft["id"], "txt").json()

    row = db.get(ExportRecord, record["id"])
    row.storage_key = "../../etc/passwd"
    db.commit()
    assert client.get(f"/api/v1/exports/{record['id']}/download", headers=mkt).status_code == 404


def test_missing_file_gives_clear_404(client, db):
    from app.models.export import ExportRecord

    mkt, rev = marketer(client), reviewer(client)
    draft = approved_draft(client, mkt, rev)
    record = export(client, mkt, draft["id"], "txt").json()
    Path(get_settings().export_path / db.get(ExportRecord, record["id"]).storage_key).unlink()
    response = client.get(f"/api/v1/exports/{record['id']}/download", headers=mkt)
    assert response.status_code == 404


def test_export_rejects_unknown_format(client):
    mkt = marketer(client)
    assert export(client, mkt, 1, "exe").status_code == 422


def test_export_uses_the_edited_content_not_the_original(client):
    mkt, rev = marketer(client), reviewer(client)
    brand = create_brand(client, mkt)
    draft = generate(client, mkt, brand["id"])
    client.patch(f"/api/v1/content/{draft['id']}", json={"final_content": "Edited final words"}, headers=mkt)
    client.post(f"/api/v1/content/{draft['id']}/submit-review", headers=mkt)
    client.post(f"/api/v1/content/{draft['id']}/review", json={"decision": "APPROVED"}, headers=rev)
    record = export(client, mkt, draft["id"], "txt").json()
    text = client.get(f"/api/v1/exports/{record['id']}/download", headers=mkt).text
    assert "Edited final words" in text
    assert "AI helps teams" not in text


def test_markdown_block_parser():
    blocks = parse_blocks("# Title\n\nLine one\nLine two\n\n## Sub\n- a\n- b\n1. first\n2) second")
    assert blocks == [
        ("h1", "Title"),
        ("p", "Line one\nLine two"),
        ("h2", "Sub"),
        ("bullet", "a"),
        ("bullet", "b"),
        ("number", "first"),
        ("number", "second"),
    ]


def test_slugify():
    assert slugify("Hello, World! 2026") == "hello-world-2026"
    assert slugify("!!!") == "content"
    assert len(slugify("a" * 200)) == 60


def test_pdf_builder_survives_emoji_and_markup_characters(tmp_path):
    from app.services.export_service import build_pdf

    draft = SimpleNamespace(
        title="Launch <day> & more",
        final_content="Big news \U0001F680 <b>not bold</b> & ampersands\n\n- item **bold**",
        brand_name="TechPro",
        content_type="caption",
        tone="friendly",
    )
    target = tmp_path / "out.pdf"
    build_pdf(draft, target)
    assert target.read_bytes().startswith(b"%PDF")
