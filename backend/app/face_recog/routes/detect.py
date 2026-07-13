from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.face_recog.pipeline.preview import build_face_preview
from app.models.db import get_db
from app.models.schemas import FacePreviewResponse
from app.storage.repository import load_gallery

router = APIRouter(prefix="/detect", tags=["detect"])


@router.post("/preview", response_model=FacePreviewResponse)
async def detect_preview(
    image: UploadFile = File(...),
    identify: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    """Return face bbox, landmarks, and mesh for live capture overlay — optionally matched against the gallery."""
    gallery = load_gallery(db) if identify else None
    return FacePreviewResponse(**build_face_preview(await image.read(), gallery=gallery))
