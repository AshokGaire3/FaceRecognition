"""App factory — run standalone or embed in a larger FastAPI project."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models.db import init_db
from app.routes import detect, enroll, state, users, verify


def register_face_routes(
    app: FastAPI,
    *,
    prefix: str = "",
    enable_state: bool = True,
    enable_admin: bool = True,
) -> None:
    """Mount face auth routes on an existing FastAPI app."""
    app.include_router(detect.router, prefix=prefix)
    app.include_router(enroll.router, prefix=prefix)
    app.include_router(verify.router, prefix=prefix)
    if enable_state:
        app.include_router(state.router, prefix=prefix)
    if enable_admin:
        app.include_router(users.router, prefix=prefix)


def create_face_app(
    *,
    title: str = "Face Recognition API",
    enable_state: bool | None = None,
    enable_admin: bool | None = None,
    enable_cors: bool = True,
) -> FastAPI:
    """Create a standalone face auth FastAPI app."""
    enable_state = settings.enable_state_routes if enable_state is None else enable_state
    enable_admin = settings.enable_admin_routes if enable_admin is None else enable_admin

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db()
        from app.pipeline.detector import warmup_detector

        warmup_detector()
        yield

    app = FastAPI(
        title=title,
        description="Embeddable face unlock: enroll, verify, optional state detection",
        version="1.0.0",
        lifespan=lifespan,
    )

    if enable_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_face_routes(
        app,
        prefix=settings.api_prefix,
        enable_state=enable_state,
        enable_admin=enable_admin,
    )

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "model": settings.model_name,
            "threshold": settings.match_threshold,
            "min_det_score": settings.min_det_score,
            "antispoof_threshold": settings.liveness_logit_threshold,
            "api_prefix": settings.api_prefix or "/",
            "database_url": settings.database_url,
        }

    return app
