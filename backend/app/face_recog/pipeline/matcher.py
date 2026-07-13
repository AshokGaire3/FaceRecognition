import math

import numpy as np

from app.config import settings


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


def match_confidence(similarity: float, threshold: float | None = None) -> float:
    """Sigmoid confidence centred on the match threshold."""
    threshold = threshold if threshold is not None else settings.match_threshold
    return round(1.0 / (1.0 + math.exp(-10.0 * (similarity - threshold))), 4)


def find_best_match(
    query: np.ndarray,
    gallery: list[tuple[str, str, str, np.ndarray]],
    threshold: float | None = None,
) -> tuple[str | None, str | None, str | None, float]:
    """Return (user_id, name, role, similarity) for best match above threshold."""
    threshold = threshold if threshold is not None else settings.match_threshold
    best_id, best_name, best_role, best_score = None, None, None, -1.0

    for user_id, name, role, template in gallery:
        score = cosine_similarity(query, template)
        if score > best_score:
            best_score = score
            best_id, best_name, best_role = user_id, name, role

    if best_score >= threshold:
        return best_id, best_name, best_role, best_score
    return None, None, None, best_score
