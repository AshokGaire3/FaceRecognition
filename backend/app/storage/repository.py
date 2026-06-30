import numpy as np
from sqlalchemy.orm import Session

from app.models.db import FaceTemplate, StateLog, User, VerifyLog


def embedding_to_bytes(embedding: np.ndarray) -> bytes:
    return embedding.astype(np.float32).tobytes()


def bytes_to_embedding(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.float32)


def get_user_by_id(db: Session, user_id: str) -> User | None:
    return db.get(User, user_id)


def get_user_by_external_id(db: Session, external_id: str) -> User | None:
    return db.query(User).filter(User.external_id == external_id).first()


def load_gallery_for_user(db: Session, user_id: str) -> list[tuple[str, str, str, np.ndarray]]:
    rows = (
        db.query(User.id, User.name, User.role, FaceTemplate.embedding)
        .join(FaceTemplate, FaceTemplate.user_id == User.id)
        .filter(User.id == user_id)
        .all()
    )
    return [(uid, name, role, bytes_to_embedding(emb)) for uid, name, role, emb in rows]


def load_gallery(db: Session) -> list[tuple[str, str, str, np.ndarray]]:
    rows = (
        db.query(User.id, User.name, User.role, FaceTemplate.embedding)
        .join(FaceTemplate, FaceTemplate.user_id == User.id)
        .all()
    )
    return [(uid, name, role, bytes_to_embedding(emb)) for uid, name, role, emb in rows]


def add_refine_template(
    db: Session, user_id: str, embedding: np.ndarray, max_templates: int
) -> FaceTemplate | None:
    user = db.get(User, user_id)
    if not user or len(user.templates) >= max_templates:
        return None
    template = FaceTemplate(user_id=user_id, embedding=embedding_to_bytes(embedding), source="verify_refine")
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


def create_user_with_template(
    db: Session,
    name: str,
    role: str,
    embedding: np.ndarray,
    source: str = "enroll",
    external_id: str | None = None,
) -> tuple[User, FaceTemplate]:
    user = User(name=name, role=role, external_id=external_id)
    db.add(user)
    db.flush()
    template = FaceTemplate(user_id=user.id, embedding=embedding_to_bytes(embedding), source=source)
    db.add(template)
    db.commit()
    db.refresh(user)
    db.refresh(template)
    return user, template


def enroll_or_update_user(
    db: Session,
    *,
    name: str,
    role: str,
    embedding: np.ndarray,
    external_id: str | None = None,
) -> tuple[User, FaceTemplate]:
    """Enroll new user or add template when external_id already exists."""
    if external_id:
        user = get_user_by_external_id(db, external_id)
        if user:
            user.name = name
            user.role = role
            template = FaceTemplate(
                user_id=user.id, embedding=embedding_to_bytes(embedding), source="enroll"
            )
            db.add(template)
            db.commit()
            db.refresh(user)
            db.refresh(template)
            return user, template
    return create_user_with_template(db, name, role, embedding, external_id=external_id)


def log_verify(
    db: Session,
    *,
    user_id: str | None,
    success: bool,
    similarity: float | None,
    role: str | None,
    liveness_passed: bool,
) -> None:
    db.add(
        VerifyLog(
            user_id=user_id,
            success=success,
            similarity=similarity,
            role=role,
            liveness_passed=liveness_passed,
        )
    )
    db.commit()


def log_state(
    db: Session,
    *,
    user_id: str | None,
    emotion: str | None,
    attention: str | None,
    attention_score: float | None,
) -> None:
    db.add(
        StateLog(
            user_id=user_id,
            emotion=emotion,
            attention=attention,
            attention_score=attention_score,
        )
    )
    db.commit()


def list_users(db: Session) -> list[tuple[User, int]]:
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [(u, len(u.templates)) for u in users]


def delete_user(db: Session, user_id: str) -> bool:
    user = db.get(User, user_id)
    if not user:
        return False
    db.delete(user)
    db.commit()
    return True


def export_gallery(db: Session) -> list[tuple[User, list[FaceTemplate]]]:
    users = db.query(User).order_by(User.created_at).all()
    return [(user, list(user.templates)) for user in users]


def get_all_template_embeddings(db: Session) -> list[tuple[str, str, str, np.ndarray]]:
    """One averaged embedding per user for visualization."""
    users = db.query(User).all()
    result = []
    for user in users:
        if not user.templates:
            continue
        embs = [bytes_to_embedding(t.embedding) for t in user.templates]
        avg = np.mean(np.stack(embs), axis=0)
        norm = np.linalg.norm(avg)
        if norm > 0:
            avg = avg / norm
        result.append((user.id, user.name, user.role, avg.astype(np.float32)))
    return result
