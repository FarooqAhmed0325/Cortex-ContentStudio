"""Creates TXT, PDF and DOCX files from approved content and serves them safely."""

import re
import uuid
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.shared import Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.enums import DraftStatus, ExportFormat
from app.core.exceptions import ConflictError, NotFoundError
from app.core.time import utcnow
from app.models.draft import ContentDraft
from app.models.export import ExportRecord
from app.models.user import User
from app.repositories.draft_repository import DraftRepository
from app.repositories.export_repository import ExportRepository

EXPORTABLE_STATUSES = {DraftStatus.APPROVED.value, DraftStatus.SCHEDULED.value}
MEDIA_TYPES = {
    ExportFormat.TXT.value: "text/plain; charset=utf-8",
    ExportFormat.PDF.value: "application/pdf",
    ExportFormat.DOCX.value: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
STORAGE_KEY_PATTERN = re.compile(r"^[a-f0-9]{32}\.(txt|pdf|docx)$")
BOLD_PATTERN = re.compile(r"\*\*(.+?)\*\*")

Block = tuple[str, str]  # (kind, text) where kind is h1, h2, h3, bullet, number or p


def parse_blocks(markdown: str) -> list[Block]:
    """Split simple Markdown (headings, bullets, numbered items, paragraphs) into blocks."""
    blocks: list[Block] = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            blocks.append(("p", "\n".join(paragraph)))
            paragraph.clear()

    for raw in markdown.replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if not line:
            flush()
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            flush()
            blocks.append((f"h{len(heading.group(1))}", heading.group(2).strip()))
            continue
        bullet = re.match(r"^[-*•]\s+(.*)$", line)
        if bullet:
            flush()
            blocks.append(("bullet", bullet.group(1).strip()))
            continue
        numbered = re.match(r"^\d+[.)]\s+(.*)$", line)
        if numbered:
            flush()
            blocks.append(("number", numbered.group(1).strip()))
            continue
        paragraph.append(line)
    flush()
    return blocks


def slugify(text: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return slug[:60] or "content"


def _title_and_body(draft: ContentDraft) -> tuple[str, list[Block]]:
    """Use a leading '# Title' line as the document title, otherwise the draft title."""
    blocks = parse_blocks(draft.final_content)
    if blocks and blocks[0][0] == "h1":
        return blocks[0][1], blocks[1:]
    return draft.title, blocks


def _meta_line(draft: ContentDraft) -> str:
    return " | ".join(
        [
            f"Brand: {draft.brand_name}",
            f"Type: {draft.content_type.title()}",
            f"Tone: {draft.tone.title()}",
            f"Exported: {utcnow():%Y-%m-%d}",
        ]
    )


# ---- builders -----------------------------------------------------------------


def build_txt(draft: ContentDraft, path: Path) -> None:
    text = f"{draft.title}\n{_meta_line(draft)}\n\n{draft.final_content.strip()}\n"
    path.write_text(text, encoding="utf-8")


def build_docx(draft: ContentDraft, path: Path) -> None:
    title, blocks = _title_and_body(draft)
    document = Document()
    document.core_properties.title = title
    document.core_properties.author = "Cortex ContentStudio"
    document.add_heading(title, level=0)
    meta = document.add_paragraph(_meta_line(draft))
    for run in meta.runs:
        run.font.size = Pt(9)
    styles = {"h1": ("heading", 1), "h2": ("heading", 2), "h3": ("heading", 3)}

    def add_runs(paragraph, text: str) -> None:
        for lineno, line in enumerate(text.split("\n")):
            if lineno:
                paragraph.add_run().add_break()
            position = 0
            for match in BOLD_PATTERN.finditer(line):
                paragraph.add_run(line[position : match.start()])
                paragraph.add_run(match.group(1)).bold = True
                position = match.end()
            paragraph.add_run(line[position:])

    for kind, text in blocks:
        if kind in styles:
            document.add_heading(BOLD_PATTERN.sub(r"\1", text), level=styles[kind][1])
        elif kind == "bullet":
            add_runs(document.add_paragraph(style="List Bullet"), text)
        elif kind == "number":
            add_runs(document.add_paragraph(style="List Number"), text)
        else:
            add_runs(document.add_paragraph(), text)
    document.save(str(path))


def _pdf_safe(text: str) -> str:
    """The built-in PDF fonts only cover Latin-1/Windows-1252; drop anything else (e.g. emoji)."""
    return text.encode("cp1252", errors="ignore").decode("cp1252")


def _pdf_markup(text: str) -> str:
    text = xml_escape(_pdf_safe(text))
    text = BOLD_PATTERN.sub(r"<b>\1</b>", text)
    return text.replace("\n", "<br/>")


def build_pdf(draft: ContentDraft, path: Path) -> None:
    title, blocks = _title_and_body(draft)
    base = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=base["BodyText"], fontSize=10.5, leading=15, alignment=TA_LEFT, spaceAfter=8)
    meta = ParagraphStyle("Meta", parent=body, fontSize=8.5, textColor=colors.HexColor("#6b7280"), spaceAfter=14)
    title_style = ParagraphStyle("DocTitle", parent=base["Title"], fontSize=22, leading=27, alignment=TA_LEFT, spaceAfter=6)
    headings = {
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontSize=17, spaceBefore=12, spaceAfter=6),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontSize=14, spaceBefore=10, spaceAfter=5),
        "h3": ParagraphStyle("H3", parent=base["Heading3"], fontSize=12, spaceBefore=8, spaceAfter=4),
    }
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=18, bulletIndent=6, spaceAfter=4)

    story = [Paragraph(_pdf_markup(title), title_style), Paragraph(_pdf_markup(_meta_line(draft)), meta)]
    number = 0
    for kind, text in blocks:
        if kind != "number":
            number = 0
        if kind in headings:
            story.append(Paragraph(_pdf_markup(text), headings[kind]))
        elif kind == "bullet":
            story.append(Paragraph(_pdf_markup(text), bullet, bulletText="•"))
        elif kind == "number":
            number += 1
            story.append(Paragraph(_pdf_markup(text), bullet, bulletText=f"{number}."))
        else:
            story.append(Paragraph(_pdf_markup(text), body))
    story.append(Spacer(1, 6))
    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.2 * cm,
        bottomMargin=2.2 * cm,
        title=_pdf_safe(title),
        author="Cortex ContentStudio",
    ).build(story)


BUILDERS = {
    ExportFormat.TXT: build_txt,
    ExportFormat.PDF: build_pdf,
    ExportFormat.DOCX: build_docx,
}


# ---- service ------------------------------------------------------------------


def _org(user: User) -> int:
    if user.organization_id is None:  # platform admins have none and never reach export routes
        raise NotFoundError("Content not found")
    return user.organization_id


class ExportService:
    def __init__(self, db: Session):
        self.db = db
        self.drafts = DraftRepository(db)
        self.exports = ExportRepository(db)

    @property
    def export_dir(self) -> Path:
        directory = get_settings().export_path
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def create_export(self, user: User, draft_id: int, file_format: ExportFormat) -> ExportRecord:
        draft = self.drafts.get(draft_id, _org(user))
        if draft is None or draft.creator_id != user.id:
            raise NotFoundError("Content not found")
        if draft.status not in EXPORTABLE_STATUSES:
            raise ConflictError("Only approved content can be exported")

        # The storage key is generated here; the client never influences the path.
        storage_key = f"{uuid.uuid4().hex}.{file_format.value}"
        path = self.export_dir / storage_key
        BUILDERS[file_format](draft, path)
        try:
            record = ExportRecord(
                organization_id=draft.organization_id,
                draft_id=draft.id,
                exported_by=user.id,
                file_format=file_format.value,
                file_name=f"{slugify(draft.title)}.{file_format.value}",
                storage_key=storage_key,
            )
            self.exports.add(record)
            self.db.commit()
        except Exception:
            self.db.rollback()
            path.unlink(missing_ok=True)
            raise
        return record

    def resolve_download(self, user: User, export_id: int) -> tuple[Path, str, str]:
        """Return (file path, download name, media type) after checking ownership."""
        record = self.exports.get(export_id, _org(user))
        if record is None or record.exported_by != user.id:
            raise NotFoundError("Export not found")
        if not STORAGE_KEY_PATTERN.match(record.storage_key):
            raise NotFoundError("Export not found")
        directory = self.export_dir.resolve()
        path = (directory / record.storage_key).resolve()
        if path.parent != directory or not path.is_file():
            raise NotFoundError("The export file is no longer available. Please export again.")
        return path, record.file_name, MEDIA_TYPES[record.file_format]
