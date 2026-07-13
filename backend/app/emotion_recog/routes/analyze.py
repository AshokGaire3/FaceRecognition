from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.emotion_recog.services.state import analyze_state
from app.models.db import get_db
from app.models.schemas import StateResponse

router = APIRouter(prefix="/emotion", tags=["emotion"])


@router.post("/analyze", response_model=StateResponse)
async def analyze(
    image: UploadFile = File(...),
    identify: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    result = analyze_state(db, await image.read(), identify=identify)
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
