import threading

import numpy as np
from insightface.app import FaceAnalysis

from app.config import settings

_face_app: FaceAnalysis | None = None
_lock = threading.Lock()
_infer_lock = threading.Lock()


def get_face_app() -> FaceAnalysis:
    global _face_app
    if _face_app is not None:
        return _face_app
    with _lock:
        if _face_app is None:
            size = settings.det_size
            _face_app = FaceAnalysis(name=settings.model_name, providers=["CPUExecutionProvider"])
            _face_app.prepare(ctx_id=-1, det_size=(size, size), det_thresh=0.50)
    return _face_app


def warmup_detector() -> None:
    """Load models on startup so first capture is not a cold-start wait."""
    import cv2

    img = np.zeros((360, 480, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", img)
    extract_largest_face(buf.tobytes())


def _resize_image(img: np.ndarray, max_side: int) -> tuple[np.ndarray, float]:
    h, w = img.shape[:2]
    if max(h, w) <= max_side:
        return img, 1.0
    scale = max_side / max(h, w)
    import cv2

    resized = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return resized, scale


def _scale_face_coords(face, inv_scale: float, orig_w: int, orig_h: int):
    """Map detection coords from resized (smaller) image back to original (larger) dimensions."""
    if inv_scale == 1.0:
        return face
    face.bbox = face.bbox * inv_scale
    if getattr(face, "kps", None) is not None:
        face.kps = face.kps * inv_scale
    lm = getattr(face, "landmark_2d_106", None)
    if lm is not None:
        face.landmark_2d_106 = lm * inv_scale
    return face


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


def extract_largest_face(image_bytes: bytes, *, max_side: int | None = None):
    """Detect largest quality-filtered face; return (face_obj, bgr_image) or (None, image)."""
    img = decode_image(image_bytes)
    orig_h, orig_w = img.shape[:2]
    detect_img = img
    inv_scale = 1.0
    if max_side:
        detect_img, scale = _resize_image(img, max_side)
        inv_scale = 1.0 / scale

    with _infer_lock:
        faces = _filter_faces(get_face_app().get(detect_img), detect_img.shape[0])
    if not faces:
        return None, img
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    if inv_scale != 1.0:
        _scale_face_coords(face, inv_scale, orig_w, orig_h)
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
