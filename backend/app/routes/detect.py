from fastapi import APIRouter, File, UploadFile

from app.models.schemas import FacePreviewResponse
from app.pipeline.preview import build_face_preview

router = APIRouter(prefix="/detect", tags=["detect"])


@router.post("/preview", response_model=FacePreviewResponse)
async def detect_preview(image: UploadFile = File(...)):
    """Return face bbox, landmarks, and mesh for live capture overlay."""
    return FacePreviewResponse(**build_face_preview(await image.read()))
