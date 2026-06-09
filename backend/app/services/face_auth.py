"""Core face auth logic — import directly or call via HTTP routes."""

from dataclasses import dataclass

import numpy as np
from sqlalchemy.orm import Session

from app.config import settings
from app.pipeline.antispoof import check_liveness as check_antispoof
from app.pipeline.detector import average_embeddings, extract_largest_face, get_embedding
from app.pipeline.liveness import BlinkTracker, compute_ear
from app.pipeline.matcher import find_best_match, match_confidence
from app.pipeline.sessions import get_tracker, remove_session
from app.pipeline.state import analyze_emotion, estimate_attention
from app.storage.repository import (
    add_refine_template,
    enroll_or_update_user,
    get_user_by_external_id,
    get_user_by_id,
    load_gallery,
    load_gallery_for_user,
    log_state,
    log_verify,
)


@dataclass
class EnrollResult:
    user_id: str
    name: str
    role: str
    external_id: str | None
    template_id: str
    embedding_dim: int
    message: str


@dataclass
class LivenessResult:
    ear: float
    blink_detected: bool
    liveness_passed: bool
    frames_seen: int


@dataclass
class VerifyResult:
    access: str
    user_id: str | None = None
    external_id: str | None = None
    name: str | None = None
    role: str | None = None
    similarity: float | None = None
    confidence: float | None = None
    liveness_passed: bool = False
    liveness_score: float | None = None
    liveness_hint: str | None = None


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


class FaceAuthService:
    """Drop-in face enrollment, verification, and state analysis."""

    def enroll(
        self,
        db: Session,
        *,
        name: str,
        role: str,
        image_bytes_list: list[bytes],
        external_id: str | None = None,
    ) -> EnrollResult:
        embeddings = []
        for data in image_bytes_list:
            face, _ = extract_largest_face(data)
            if face is not None:
                embeddings.append(get_embedding(face))

        if not embeddings:
            raise ValueError("No face detected in any frame")

        embedding = average_embeddings(embeddings)
        user, template = enroll_or_update_user(
            db, name=name, role=role, embedding=embedding, external_id=external_id
        )

        return EnrollResult(
            user_id=user.id,
            name=user.name,
            role=user.role,
            external_id=user.external_id,
            template_id=template.id,
            embedding_dim=len(embedding),
            message=f"Stored {len(embedding)}-d feature vector for {user.role.title()} {user.name}",
        )

    def check_liveness(self, image_bytes: bytes, session_id: str) -> LivenessResult:
        face, _ = extract_largest_face(image_bytes)
        ear = compute_ear(face) if face else None
        tracker = get_tracker(session_id)
        blink_detected = tracker.update(ear) if ear is not None else False
        return LivenessResult(
            ear=ear or 0.0,
            blink_detected=blink_detected,
            liveness_passed=tracker.liveness_passed,
            frames_seen=tracker.frames_seen,
        )

    def reset_liveness(self, session_id: str) -> None:
        remove_session(session_id)

    def verify(
        self,
        db: Session,
        image_bytes: bytes,
        *,
        session_id: str = "default",
        require_liveness: bool = True,
        expected_user_id: str | None = None,
        expected_external_id: str | None = None,
    ) -> VerifyResult:
        face, img = extract_largest_face(image_bytes)
        if face is None:
            log_verify(db, user_id=None, success=False, similarity=None, role=None, liveness_passed=False)
            return VerifyResult(
                access="denied",
                liveness_passed=False,
                liveness_hint="No face detected — move closer and ensure good lighting",
            )

        antispoof = check_antispoof(img, face.bbox)
        if not antispoof["is_live"]:
            log_verify(db, user_id=None, success=False, similarity=None, role=None, liveness_passed=False)
            return VerifyResult(
                access="denied",
                liveness_passed=False,
                liveness_score=antispoof["liveness_score"],
                liveness_hint="Liveness check failed — use your live face, not a photo or screen",
            )

        tracker = get_tracker(session_id)
        ear = compute_ear(face)
        tracker.update(ear)
        liveness_ok = tracker.liveness_passed if require_liveness else True

        if require_liveness and not liveness_ok:
            return VerifyResult(
                access="denied",
                liveness_passed=False,
                liveness_score=antispoof["liveness_score"],
                liveness_hint="Please blink to verify liveness",
            )

        gallery, scope_user = self._resolve_gallery(
            db, expected_user_id=expected_user_id, expected_external_id=expected_external_id
        )
        if scope_user is None and (expected_user_id or expected_external_id):
            return VerifyResult(
                access="denied",
                liveness_passed=liveness_ok,
                liveness_score=antispoof["liveness_score"],
                liveness_hint="Expected user is not enrolled",
            )
        if not gallery:
            log_verify(db, user_id=None, success=False, similarity=None, role=None, liveness_passed=liveness_ok)
            return VerifyResult(
                access="denied",
                liveness_passed=liveness_ok,
                liveness_score=antispoof["liveness_score"],
                liveness_hint="No enrolled users",
            )

        query = get_embedding(face)
        user_id, name, role, score = find_best_match(query, gallery)
        confidence = match_confidence(score) if score >= 0 else None
        success = user_id is not None

        matched_user = get_user_by_id(db, user_id) if user_id else None
        external_id = matched_user.external_id if matched_user else None

        log_verify(
            db,
            user_id=user_id,
            success=success,
            similarity=score,
            role=role,
            liveness_passed=liveness_ok,
        )

        if success:
            if score >= settings.refine_similarity_threshold:
                add_refine_template(db, user_id, query, settings.max_templates_per_user)
            remove_session(session_id)
            return VerifyResult(
                access="granted",
                user_id=user_id,
                external_id=external_id,
                name=name,
                role=role,
                similarity=score,
                confidence=confidence,
                liveness_passed=liveness_ok,
                liveness_score=antispoof["liveness_score"],
            )

        hint = "Face does not match expected user" if scope_user else "Face not recognized"
        return VerifyResult(
            access="denied",
            similarity=score,
            confidence=confidence,
            liveness_passed=liveness_ok,
            liveness_score=antispoof["liveness_score"],
            liveness_hint=hint,
        )

    def analyze_state(
        self,
        db: Session,
        image_bytes: bytes,
        *,
        identify: bool = True,
    ) -> StateResult:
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

        log_state(
            db,
            user_id=user_id,
            emotion=emotion,
            attention=attention,
            attention_score=attention_score,
        )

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

    def _resolve_gallery(
        self,
        db: Session,
        *,
        expected_user_id: str | None,
        expected_external_id: str | None,
    ) -> tuple[list[tuple[str, str, str, np.ndarray]], object | None]:
        if expected_external_id:
            user = get_user_by_external_id(db, expected_external_id)
            return (load_gallery_for_user(db, user.id) if user else [], user)
        if expected_user_id:
            user = get_user_by_id(db, expected_user_id)
            return (load_gallery_for_user(db, expected_user_id) if user else [], user)
        return load_gallery(db), None


face_auth = FaceAuthService()
