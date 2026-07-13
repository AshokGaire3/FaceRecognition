"""App factory — run standalone or embed in a larger FastAPI project.

Two feature modules live side by side in this one app:
  app.face_recog     identity — enroll, verify, liveness, anti-spoof
  app.emotion_recog   emotion/attention — reuses face_recog's detector + gallery
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.emotion_recog.routes import analyze
from app.face_recog.routes import detect, enroll, users, verify
from app.models.db import init_db


def register_face_routes(
    app: FastAPI,
    *,
    prefix: str = "",
    enable_admin: bool = True,
) -> None:
    """Mount identity routes (enroll/verify/detect, optionally users) on an existing app."""
    app.include_router(detect.router, prefix=prefix)
    app.include_router(enroll.router, prefix=prefix)
    app.include_router(verify.router, prefix=prefix)
    if enable_admin:
        app.include_router(users.router, prefix=prefix)


def register_emotion_routes(app: FastAPI, *, prefix: str = "") -> None:
    """Mount emotion/attention routes on an existing app."""
    app.include_router(analyze.router, prefix=prefix)


def create_app(
    *,
    title: str = "Face Recognition API",
    enable_admin: bool | None = None,
    enable_emotion: bool | None = None,
    enable_cors: bool = True,
) -> FastAPI:
    """Create the standalone app: identity + emotion routes."""
    enable_admin = settings.enable_admin_routes if enable_admin is None else enable_admin
    enable_emotion = settings.enable_emotion_routes if enable_emotion is None else enable_emotion

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db()
        from app.face_recog.pipeline.detector import warmup_detector

        warmup_detector()
        yield

    app = FastAPI(
        title=title,
        description="Face unlock (identity) + optional emotion/attention state",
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

    register_face_routes(app, prefix=settings.api_prefix, enable_admin=enable_admin)
    if enable_emotion:
        register_emotion_routes(app, prefix=settings.api_prefix)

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
            "emotion_routes": enable_emotion,
        }

    return app
