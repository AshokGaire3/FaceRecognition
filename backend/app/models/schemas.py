from datetime import datetime
from typing import Literal

from pydantic import BaseModel


Role = Literal["admin", "user"]


class EnrollResponse(BaseModel):
    user_id: str
    external_id: str | None = None
    name: str
    role: Role
    template_id: str
    embedding_dim: int
    message: str


class VerifyResponse(BaseModel):
    access: Literal["granted", "denied"]
    user_id: str | None = None
    external_id: str | None = None
    name: str | None = None
    role: Role | None = None
    similarity: float | None = None
    confidence: float | None = None
    liveness_passed: bool = False
    liveness_score: float | None = None
    liveness_hint: str | None = None


class LivenessCheckResponse(BaseModel):
    ear: float
    blink_detected: bool
    liveness_passed: bool
    frames_seen: int


class StateResponse(BaseModel):
    presence: Literal["present", "absent"]
    emotion: str | None = None
    attention: Literal["focused", "distracted", "away"] | None = None
    attention_score: float | None = None
    user_id: str | None = None
    external_id: str | None = None
    name: str | None = None
    role: Role | None = None
    access: Literal["granted", "denied"] | None = None
    similarity: float | None = None


class UserOut(BaseModel):
    id: str
    external_id: str | None = None
    name: str
    role: Role
    template_count: int
    created_at: datetime


class EmbeddingPoint(BaseModel):
    user_id: str
    name: str
    role: Role
    x: float
    y: float


class EmbeddingVizResponse(BaseModel):
    points: list[EmbeddingPoint]
    threshold: float


class FaceKeypoint(BaseModel):
    x: float
    y: float
    label: str | None = None


class FaceLandmark(BaseModel):
    x: float
    y: float


class FacePreviewResponse(BaseModel):
    detected: bool
    image_width: int
    image_height: int
    bbox: list[float] | None = None
    det_score: float | None = None
    keypoints: list[FaceKeypoint] = []
    landmarks: list[FaceLandmark] = []
    mesh_chains: list[list[int]] = []
    align_edges: list[list[int]] = []
    hint: str | None = None
