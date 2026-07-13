import numpy as np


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
