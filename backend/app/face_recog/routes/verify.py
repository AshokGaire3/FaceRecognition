from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.schemas import LivenessCheckResponse, VerifyResponse
from app.face_recog.services import face_auth

router = APIRouter(prefix="/verify", tags=["verify"])


@router.post("/liveness", response_model=LivenessCheckResponse)
async def check_liveness(
    session_id: str = Form(...),
    image: UploadFile = File(...),
):
    result = face_auth.check_liveness(await image.read(), session_id)
    return LivenessCheckResponse(
        ear=result.ear,
        blink_detected=result.blink_detected,
        liveness_passed=result.liveness_passed,
        frames_seen=result.frames_seen,
    )


@router.post("/reset-liveness")
async def reset_liveness(session_id: str = Form(...)):
    face_auth.reset_liveness(session_id)
    return {"ok": True}


@router.post("", response_model=VerifyResponse)
async def verify(
    image: UploadFile = File(...),
    session_id: str = Form(default="default"),
    require_liveness: bool = Form(default=True),
    expected_user_id: str | None = Form(default=None),
    expected_external_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    result = face_auth.verify(
        db,
        await image.read(),
        session_id=session_id,
        require_liveness=require_liveness,
        expected_user_id=expected_user_id,
        expected_external_id=expected_external_id,
    )
    return VerifyResponse(
        access=result.access,
        user_id=result.user_id,
        external_id=result.external_id,
        name=result.name,
        role=result.role,
        similarity=result.similarity,
        confidence=result.confidence,
        liveness_passed=result.liveness_passed,
        liveness_score=result.liveness_score,
        liveness_hint=result.liveness_hint,
    )
