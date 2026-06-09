"""Passive face anti-spoofing via MiniFASNetV2-SE (ONNX).

Model: https://github.com/SuriAI/face-antispoof-onnx (~600 KB)
"""

import logging
import ssl
import urllib.request
from pathlib import Path

import certifi

import cv2
import numpy as np
import onnxruntime as ort

from app.config import settings

log = logging.getLogger(__name__)

MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "models" / "anti_spoof"
MODEL_URL = (
    "https://raw.githubusercontent.com/SuriAI/face-antispoof-onnx/"
    "refs/heads/main/models/best_model_quantized.onnx"
)
MODEL_NAME = "best_model_quantized.onnx"
MODEL_IMG_SIZE = 128
MULTI_SCALE_FACTORS = [1.2, 1.5, 2.0]

_session: ort.InferenceSession | None = None
_input_name: str | None = None


def _ensure_model() -> Path:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    path = MODELS_DIR / MODEL_NAME
    if not path.exists():
        log.info("Downloading MiniFASNet anti-spoof model...")
        ctx = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(MODEL_URL, context=ctx) as resp, open(path, "wb") as out:
            out.write(resp.read())
    return path


def _get_session() -> tuple[ort.InferenceSession, str]:
    global _session, _input_name
    if _session is None:
        model_path = _ensure_model()
        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        _session = ort.InferenceSession(str(model_path), opts, providers=["CPUExecutionProvider"])
        _input_name = _session.get_inputs()[0].name
        log.info("Anti-spoof model loaded (MiniFASNetV2-SE)")
    return _session, _input_name


def _crop_face(image: np.ndarray, bbox: np.ndarray, expansion: float) -> np.ndarray:
    x1, y1, x2, y2 = bbox.astype(float)
    w, h = x2 - x1, y2 - y1
    if w <= 0 or h <= 0:
        return image

    max_dim = max(w, h)
    center_x = x1 + w / 2
    center_y = y1 + h / 2
    crop_size = int(max_dim * expansion)
    cx = int(center_x - crop_size / 2)
    cy = int(center_y - crop_size / 2)

    img_h, img_w = image.shape[:2]
    crop_x1 = max(0, cx)
    crop_y1 = max(0, cy)
    crop_x2 = min(img_w, cx + crop_size)
    crop_y2 = min(img_h, cy + crop_size)

    top_pad = max(0, -cy)
    left_pad = max(0, -cx)
    bottom_pad = max(0, (cy + crop_size) - img_h)
    right_pad = max(0, (cx + crop_size) - img_w)

    cropped = image[crop_y1:crop_y2, crop_x1:crop_x2]
    if top_pad or bottom_pad or left_pad or right_pad:
        cropped = cv2.copyMakeBorder(
            cropped, top_pad, bottom_pad, left_pad, right_pad, cv2.BORDER_REFLECT_101
        )
    return cropped


def _preprocess(face_crop: np.ndarray) -> np.ndarray:
    img_size = MODEL_IMG_SIZE
    old_h, old_w = face_crop.shape[:2]
    ratio = float(img_size) / max(old_h, old_w)
    new_h, new_w = int(old_h * ratio), int(old_w * ratio)
    interp = cv2.INTER_LANCZOS4 if ratio > 1.0 else cv2.INTER_AREA
    resized = cv2.resize(face_crop, (new_w, new_h), interpolation=interp)

    delta_w = img_size - new_w
    delta_h = img_size - new_h
    padded = cv2.copyMakeBorder(
        resized,
        delta_h // 2,
        delta_h - delta_h // 2,
        delta_w // 2,
        delta_w - delta_w // 2,
        cv2.BORDER_REFLECT_101,
    )
    tensor = padded.transpose(2, 0, 1).astype(np.float32) / 255.0
    return np.expand_dims(tensor, axis=0)


def check_liveness(image_bgr: np.ndarray, bbox: np.ndarray) -> dict:
    """Return is_live, liveness_score (avg logit diff), and threshold."""
    session, input_name = _get_session()
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    threshold = settings.liveness_logit_threshold

    diffs = []
    for scale in MULTI_SCALE_FACTORS:
        crop = _crop_face(rgb, bbox, scale)
        tensor = _preprocess(crop)
        logits = session.run(None, {input_name: tensor})[0][0]
        diffs.append(float(logits[0]) - float(logits[1]))

    avg_diff = float(sum(diffs) / len(diffs))
    return {
        "is_live": avg_diff >= threshold,
        "liveness_score": round(avg_diff, 4),
        "threshold": threshold,
    }
