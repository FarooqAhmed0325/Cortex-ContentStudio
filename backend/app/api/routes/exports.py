from fastapi import APIRouter, status
from fastapi.responses import FileResponse

from app.core.dependencies import ContentCreator, DbSession
from app.schemas.export import ExportCreate, ExportOut
from app.services.export_service import ExportService

router = APIRouter(prefix="/exports", tags=["exports"])


@router.post("", response_model=ExportOut, status_code=status.HTTP_201_CREATED)
def create_export(payload: ExportCreate, user: ContentCreator, db: DbSession) -> ExportOut:
    record = ExportService(db).create_export(user, payload.draft_id, payload.file_format)
    return ExportOut.model_validate(record)


@router.get("/{export_id}/download")
def download_export(export_id: int, user: ContentCreator, db: DbSession) -> FileResponse:
    path, file_name, media_type = ExportService(db).resolve_download(user, export_id)
    return FileResponse(path, media_type=media_type, filename=file_name)
