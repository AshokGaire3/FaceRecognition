from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    match_threshold: float = 0.40
    model_name: str = "buffalo_l"
    database_url: str = f"sqlite:///{DATA_DIR / 'face.db'}"
    ear_threshold: float = 0.21
    blink_frames_required: int = 2
    min_det_score: float = 0.65
    min_face_height_ratio: float = 0.05
    liveness_logit_threshold: float = 0.30
    session_ttl_seconds: int = 600
    refine_similarity_threshold: float = 0.55
    max_templates_per_user: int = 3
    api_prefix: str = ""
    det_size: int = 512
    preview_max_side: int = 480
    enable_emotion_routes: bool = True
    enable_admin_routes: bool = True
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


settings = Settings()
