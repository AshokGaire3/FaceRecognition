"""Presence/emotion/attention analysis — reuses face_recog's detector and gallery."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.emotion_recog.pipeline.attention import estimate_attention
from app.emotion_recog.pipeline.emotion import analyze_emotion
from app.face_recog.pipeline.detector import extract_largest_face, get_embedding
from app.face_recog.pipeline.matcher import find_best_match
from app.storage.repository import get_user_by_id, load_gallery, log_state


@dataclass
class StateResult:
    presence: str
    emotion: str | None = None
    attention: str | None = None
    attention_score: float | None = None
    user_id: str | None = None
    external_id: str | None = None
    name: str | None = None
    role: str | None = None
    access: str | None = None
    similarity: float | None = None


def analyze_state(db: Session, image_bytes: bytes, *, identify: bool = True) -> StateResult:
    face, img = extract_largest_face(image_bytes)
    if face is None:
        return StateResult(presence="absent")

    emotion = analyze_emotion(img)
    attention, attention_score = estimate_attention(face, img.shape)

    user_id = external_id = name = role = None
    access = similarity = None

    if identify:
        gallery = load_gallery(db)
        if gallery:
            query = get_embedding(face)
            user_id, name, role, similarity = find_best_match(query, gallery)
            access = "granted" if user_id else "denied"
            if user_id:
                user = get_user_by_id(db, user_id)
                external_id = user.external_id if user else None

    log_state(db, user_id=user_id, emotion=emotion, attention=attention, attention_score=attention_score)

    return StateResult(
        presence="present",
        emotion=emotion,
        attention=attention,
        attention_score=attention_score,
        user_id=user_id,
        external_id=external_id,
        name=name,
        role=role,
        access=access,
        similarity=similarity,
    )
