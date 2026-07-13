from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.schemas import EnrollResponse
from app.face_recog.services import face_auth

router = APIRouter(prefix="/enroll", tags=["enroll"])


@router.post("", response_model=EnrollResponse)
async def enroll(
    name: str = Form(...),
    role: str = Form(...),
    images: list[UploadFile] = File(...),
    external_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    name = name.strip()
    role = role.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name is required")
    if not role:
        raise HTTPException(status_code=400, detail="Relationship or label is required")
    if len(role) > 64:
        raise HTTPException(status_code=400, detail="Label must be 64 characters or fewer")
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
