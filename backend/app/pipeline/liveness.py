import numpy as np

from app.config import settings

# WFLW 106-point landmark indices for EAR
LEFT_EYE = (35, 41, 40, 42, 39, 37)
RIGHT_EYE = (89, 95, 94, 96, 93, 91)


def _ear(landmarks: np.ndarray, indices: tuple[int, ...]) -> float:
    p = landmarks[list(indices)]
    vertical = np.linalg.norm(p[1] - p[5]) + np.linalg.norm(p[2] - p[4])
    horizontal = np.linalg.norm(p[0] - p[3])
    if horizontal == 0:
        return 0.0
    return float(vertical / (2.0 * horizontal))


def compute_ear(face) -> float | None:
    lm = getattr(face, "landmark_2d_106", None)
    if lm is None:
        return None
    landmarks = np.asarray(lm, dtype=np.float32)
    left = _ear(landmarks, LEFT_EYE)
    right = _ear(landmarks, RIGHT_EYE)
    return (left + right) / 2.0


class BlinkTracker:
    """Track blink events across consecutive frames via EAR drops."""

    def __init__(self) -> None:
        self.low_frames = 0
        self.blink_count = 0
        self.frames_seen = 0

    def update(self, ear: float | None) -> bool:
        self.frames_seen += 1
        if ear is None:
            return False
        if ear < settings.ear_threshold:
            self.low_frames += 1
        else:
            if self.low_frames >= 1:
                self.blink_count += 1
            self.low_frames = 0
        return self.blink_count >= settings.blink_frames_required

    @property
    def liveness_passed(self) -> bool:
        return self.blink_count >= settings.blink_frames_required
