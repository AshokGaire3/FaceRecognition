from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models.db import get_db
from app.models.schemas import (
    EmbeddingPoint,
    EmbeddingVizResponse,
    GalleryExportResponse,
    TemplateExport,
    UserExport,
    UserOut,
)
from app.storage.repository import (
    bytes_to_embedding,
    delete_user,
    export_gallery,
    get_all_template_embeddings,
    get_user_by_external_id,
    list_users,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def get_users(db: Session = Depends(get_db)):
    return [
        UserOut(
            id=u.id,
            external_id=u.external_id,
            name=u.name,
            role=u.role,
            template_count=count,
            created_at=u.created_at,
        )
        for u, count in list_users(db)
    ]


@router.get("/by-external/{external_id}", response_model=UserOut)
def get_user_by_external(external_id: str, db: Session = Depends(get_db)):
    user = get_user_by_external_id(db, external_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut(
        id=user.id,
        external_id=user.external_id,
        name=user.name,
        role=user.role,
        template_count=len(user.templates),
        created_at=user.created_at,
    )


@router.delete("/{user_id}")
def remove_user(user_id: str, db: Session = Depends(get_db)):
    if not delete_user(db, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"ok": True}


@router.get("/export", response_model=GalleryExportResponse)
def export_users(db: Session = Depends(get_db)):
    """Export enrolled users and embeddings for local trial backup or main-DB migration."""
    rows = export_gallery(db)
    users_out: list[UserExport] = []
    template_count = 0
    embedding_dim = 512

    for user, templates in rows:
        template_exports: list[TemplateExport] = []
        for template in templates:
            embedding = bytes_to_embedding(template.embedding)
            embedding_dim = len(embedding)
            template_exports.append(
                TemplateExport(
                    id=template.id,
                    source=template.source,
                    embedding=embedding.tolist(),
                    created_at=template.created_at,
                )
            )
        template_count += len(template_exports)
        users_out.append(
            UserExport(
                id=user.id,
                external_id=user.external_id,
                name=user.name,
                role=user.role,
                created_at=user.created_at,
                updated_at=user.updated_at,
                templates=template_exports,
            )
        )

    return GalleryExportResponse(
        exported_at=datetime.utcnow(),
        embedding_dim=embedding_dim,
        model_name=settings.model_name,
        user_count=len(users_out),
        template_count=template_count,
        users=users_out,
    )


@router.get("/embeddings/viz", response_model=EmbeddingVizResponse)
def embedding_visualization(db: Session = Depends(get_db)):
    """Project 512-d embeddings to 2D via PCA for demo visualization."""
    import numpy as np

    data = get_all_template_embeddings(db)
    if not data:
        return EmbeddingVizResponse(points=[], threshold=settings.match_threshold)

    ids, names, roles, embs = zip(*data)
    matrix = np.stack(embs)

    if matrix.shape[0] == 1:
        points = [EmbeddingPoint(user_id=ids[0], name=names[0], role=roles[0], x=0.0, y=0.0)]
    else:
        centered = matrix - matrix.mean(axis=0)
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        projected = centered @ vt[:2].T
        points = [
            EmbeddingPoint(user_id=uid, name=n, role=r, x=float(x), y=float(y))
            for uid, n, r, (x, y) in zip(ids, names, roles, projected)
        ]

    return EmbeddingVizResponse(points=points, threshold=settings.match_threshold)
