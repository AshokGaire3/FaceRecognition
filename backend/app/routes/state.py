from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.schemas import StateResponse
from app.services import face_auth

router = APIRouter(prefix="/state", tags=["state"])


@router.post("/analyze", response_model=StateResponse)
async def analyze_state(
    image: UploadFile = File(...),
    identify: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    result = face_auth.analyze_state(db, await image.read(), identify=identify)
    return StateResponse(
        presence=result.presence,
        emotion=result.emotion,
        attention=result.attention,
        attention_score=result.attention_score,
        user_id=result.user_id,
        external_id=result.external_id,
        name=result.name,
        role=result.role,
        access=result.access,
        similarity=result.similarity,
    )
