import threading

import numpy as np
from insightface.app import FaceAnalysis

from app.config import settings

_face_app: FaceAnalysis | None = None
_lock = threading.Lock()


def get_face_app() -> FaceAnalysis:
    global _face_app
    if _face_app is not None:
        return _face_app
    with _lock:
        if _face_app is None:
            _face_app = FaceAnalysis(name=settings.model_name, providers=["CPUExecutionProvider"])
            _face_app.prepare(ctx_id=-1, det_size=(640, 640), det_thresh=0.50)
    return _face_app


def _filter_faces(faces: list, img_height: int) -> list:
    min_height = max(40, int(img_height * settings.min_face_height_ratio))
    return [
        f
        for f in faces
        if f.det_score >= settings.min_det_score and (f.bbox[3] - f.bbox[1]) >= min_height
    ]


def decode_image(image_bytes: bytes) -> np.ndarray:
    import cv2

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Invalid image data")
    return img


def extract_largest_face(image_bytes: bytes):
    """Detect largest quality-filtered face; return (face_obj, bgr_image) or (None, image)."""
    img = decode_image(image_bytes)
    faces = _filter_faces(get_face_app().get(img), img.shape[0])
    if not faces:
        return None, img
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    return face, img


def get_embedding(face) -> np.ndarray:
    emb = getattr(face, "normed_embedding", None)
    if emb is None:
        emb = face.embedding
    emb = np.asarray(emb, dtype=np.float32)
    norm = np.linalg.norm(emb)
    if norm > 0:
        emb = emb / norm
    return emb


def average_embeddings(embeddings: list[np.ndarray]) -> np.ndarray:
    if len(embeddings) == 1:
        return embeddings[0]
    mean = np.mean(np.stack(embeddings), axis=0)
    norm = np.linalg.norm(mean)
    if norm > 0:
        mean = mean / norm
    return mean.astype(np.float32)
