import numpy as np

# WFLW 106-point indices
NOSE_TIP = 86
LEFT_EYE_CENTER = 38
RIGHT_EYE_CENTER = 88
CHIN = 0


def estimate_attention(face, img_shape: tuple[int, ...]) -> tuple[str, float]:
    """Estimate attention from head pose proxy using 2D landmarks."""
    lm = getattr(face, "landmark_2d_106", None)
    if lm is None:
        return "away", 0.0

    landmarks = np.asarray(lm, dtype=np.float32)
    h = img_shape[0]

    left_eye = landmarks[LEFT_EYE_CENTER]
    right_eye = landmarks[RIGHT_EYE_CENTER]
    nose = landmarks[NOSE_TIP]
    chin = landmarks[CHIN]

    eye_mid = (left_eye + right_eye) / 2.0
    eye_dist = np.linalg.norm(right_eye - left_eye)
    if eye_dist == 0:
        return "away", 0.0

    yaw_offset = abs(nose[0] - eye_mid[0]) / eye_dist
    pitch_offset = abs(nose[1] - eye_mid[1]) / eye_dist
    face_height = np.linalg.norm(chin - eye_mid)
    face_ratio = face_height / h if h else 0

    if face_ratio < 0.08:
        return "away", max(0.0, 1.0 - yaw_offset - pitch_offset)

    score = max(0.0, 1.0 - (yaw_offset * 1.5 + pitch_offset * 0.8))
    if score >= 0.65:
        label = "focused"
    elif score >= 0.35:
        label = "distracted"
    else:
        label = "away"
    return label, float(score)


def analyze_emotion(image_bgr: np.ndarray) -> str:
    """Detect dominant emotion; falls back to neutral on failure."""
    try:
        from deepface import DeepFace

        result = DeepFace.analyze(
            image_bgr,
            actions=["emotion"],
            enforce_detection=False,
            silent=True,
        )
        if isinstance(result, list):
            result = result[0]
        emotions = result.get("emotion", {})
        if not emotions:
            return "neutral"
        dominant = max(emotions, key=emotions.get)
        mapping = {
            "happy": "happy",
            "sad": "stressed",
            "angry": "stressed",
            "fear": "stressed",
            "disgust": "stressed",
            "surprise": "alert",
            "neutral": "neutral",
        }
        return mapping.get(dominant, "neutral")
    except Exception:
        return "neutral"
