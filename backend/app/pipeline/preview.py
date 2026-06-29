"""Face detection preview for live capture overlay."""

from app.pipeline.detector import extract_largest_face
from app.pipeline.mesh import ALIGN_EDGES, ALIGN_LABELS, MESH_CHAINS


def build_face_preview(image_bytes: bytes) -> dict:
    face, img = extract_largest_face(image_bytes)
    h, w = img.shape[:2]

    if face is None:
        return {
            "detected": False,
            "image_width": w,
            "image_height": h,
            "hint": "No face detected — center your face in frame",
        }

    bbox = [float(v) for v in face.bbox]
    det_score = float(face.det_score)

    kps = getattr(face, "kps", None)
    keypoints = (
        [{"x": float(p[0]), "y": float(p[1]), "label": ALIGN_LABELS[i]} for i, p in enumerate(kps)]
        if kps is not None and len(kps) >= 5
        else []
    )

    lm = getattr(face, "landmark_2d_106", None)
    landmarks = (
        [{"x": float(p[0]), "y": float(p[1])} for p in lm]
        if lm is not None
        else []
    )

    mesh_chains = MESH_CHAINS if landmarks else []
    align_edges = ALIGN_EDGES if keypoints else []

    return {
        "detected": True,
        "image_width": w,
        "image_height": h,
        "bbox": bbox,
        "det_score": det_score,
        "keypoints": keypoints,
        "landmarks": landmarks,
        "mesh_chains": mesh_chains,
        "align_edges": align_edges,
        "hint": f"Face detected ({det_score:.0%}) — mesh shows features used for 512-d embedding",
    }
