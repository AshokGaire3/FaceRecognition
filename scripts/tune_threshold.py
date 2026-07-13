#!/usr/bin/env python3
"""Suggest a cosine similarity threshold from pairs of enrollment images."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import numpy as np

from app.face_recog.pipeline.detector import extract_largest_face, get_embedding
from app.face_recog.pipeline.matcher import cosine_similarity


def load_embedding(path: Path) -> np.ndarray:
    data = path.read_bytes()
    face, _ = extract_largest_face(data)
    if face is None:
        raise ValueError(f"No face in {path}")
    return get_embedding(face)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tune face match threshold")
    parser.add_argument("same_dir", type=Path, help="Folder of same-person images")
    parser.add_argument("diff_dir", type=Path, nargs="?", help="Optional different-person folder")
    args = parser.parse_args()

    same_files = sorted(p for p in args.same_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    same_embs = [load_embedding(p) for p in same_files]
    same_scores = []
    for i in range(len(same_embs)):
        for j in range(i + 1, len(same_embs)):
            same_scores.append(cosine_similarity(same_embs[i], same_embs[j]))

    diff_scores = []
    if args.diff_dir:
        diff_files = sorted(p for p in args.diff_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        diff_embs = [load_embedding(p) for p in diff_files]
        for a in same_embs:
            for b in diff_embs:
                diff_scores.append(cosine_similarity(a, b))

    if not same_scores:
        print("Need at least 2 same-person images")
        sys.exit(1)

    same_min = min(same_scores)
    same_mean = float(np.mean(same_scores))
    print(f"Same-person pairs: min={same_min:.3f} mean={same_mean:.3f}")

    if diff_scores:
        diff_max = max(diff_scores)
        diff_mean = float(np.mean(diff_scores))
        suggested = (same_min + diff_max) / 2
        print(f"Diff-person pairs: max={diff_max:.3f} mean={diff_mean:.3f}")
        print(f"Suggested threshold: {suggested:.3f}")
    else:
        suggested = same_min - 0.05
        print(f"Suggested threshold (conservative): {max(0.3, suggested):.3f}")


if __name__ == "__main__":
    main()
