from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.schemas import EnrollResponse
from app.services import face_auth

router = APIRouter(prefix="/enroll", tags=["enroll"])


@router.post("", response_model=EnrollResponse)
async def enroll(
    name: str = Form(...),
    role: str = Form(...),
    images: list[UploadFile] = File(...),
    external_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    if role not in ("admin", "user"):
        raise HTTPException(status_code=400, detail="role must be admin or user")
    if not images:
        raise HTTPException(status_code=400, detail="At least one image required")

    image_bytes_list = [await upload.read() for upload in images]
    try:
        result = face_auth.enroll(
            db, name=name, role=role, image_bytes_list=image_bytes_list, external_id=external_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return EnrollResponse(
        user_id=result.user_id,
        external_id=result.external_id,
        name=result.name,
        role=result.role,
        template_id=result.template_id,
        embedding_dim=result.embedding_dim,
        message=result.message,
    )
