from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.review import ReviewRecord


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, record: ReviewRecord) -> ReviewRecord:
        self.db.add(record)
        self.db.flush()
        return record

    def list_for_draft(self, draft_id: int, organization_id: int) -> list[ReviewRecord]:
        stmt = (
            select(ReviewRecord)
            .where(ReviewRecord.draft_id == draft_id, ReviewRecord.organization_id == organization_id)
            .order_by(ReviewRecord.reviewed_at.asc(), ReviewRecord.id.asc())
        )
        return list(self.db.scalars(stmt).unique())

    def count_by_decision(self, reviewer_id: int) -> dict[str, int]:
        stmt = (
            select(ReviewRecord.decision, func.count())
            .where(ReviewRecord.reviewer_id == reviewer_id)
            .group_by(ReviewRecord.decision)
        )
        return {decision: count for decision, count in self.db.execute(stmt)}
