"""Landmark groups for face mesh visualization (WFLW 106-point layout)."""

from app.face_recog.pipeline.liveness import LEFT_EYE, RIGHT_EYE

# Chains of landmark indices — drawn as connected lines
MESH_CHAINS: list[list[int]] = [
    list(range(0, 33)),  # face contour
    list(range(33, 43)),  # right eyebrow
    list(range(43, 53)),  # left eyebrow
    list(range(72, 87)),  # nose
    [*RIGHT_EYE, RIGHT_EYE[0]],  # right eye
    [*LEFT_EYE, LEFT_EYE[0]],  # left eye
    list(range(76, 88)),  # outer mouth
]

ALIGN_LABELS = ["right_eye", "left_eye", "nose", "right_mouth", "left_mouth"]
ALIGN_EDGES = [(0, 1), (0, 2), (1, 2), (2, 3), (2, 4), (3, 4)]
