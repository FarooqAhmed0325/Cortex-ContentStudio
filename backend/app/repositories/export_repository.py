from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.export import ExportRecord


class ExportRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, record: ExportRecord) -> ExportRecord:
        self.db.add(record)
        self.db.flush()
        return record

    def get(self, export_id: int, organization_id: int) -> Optional[ExportRecord]:
        return self.db.scalar(
            select(ExportRecord).where(
                ExportRecord.id == export_id, ExportRecord.organization_id == organization_id
            )
        )
