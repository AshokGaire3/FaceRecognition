"""Face detection preview for live capture overlay."""

from app.config import settings
from app.face_recog.pipeline.detector import extract_largest_face, get_embedding
from app.face_recog.pipeline.matcher import find_best_match
from app.face_recog.pipeline.mesh import ALIGN_EDGES, ALIGN_LABELS, MESH_CHAINS


def build_face_preview(image_bytes: bytes, gallery: list | None = None) -> dict:
    face, img = extract_largest_face(image_bytes, max_side=settings.preview_max_side)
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

    match = None
    if gallery:
        user_id, name, role, score = find_best_match(get_embedding(face), gallery)
        match = {
            "recognized": user_id is not None,
            "user_id": user_id,
            "name": name,
            "role": role,
            "similarity": round(score, 4) if score >= 0 else None,
        }

    hint = f"Face detected ({det_score:.0%})"
    if match and match["recognized"]:
        hint = f"Matched {match['name']} ({match['role']}) — {(match['similarity'] or 0) * 100:.0f}%"
    elif match:
        hint = "Face seen — not matching anyone enrolled"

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
        "match": match,
        "hint": hint,
    }
