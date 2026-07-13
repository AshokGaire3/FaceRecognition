"""In-memory blink session store with TTL cleanup."""

from dataclasses import dataclass
from time import time

from app.config import settings
from app.face_recog.pipeline.liveness import BlinkTracker


@dataclass
class SessionEntry:
    tracker: BlinkTracker
    created_at: float


_sessions: dict[str, SessionEntry] = {}


def _cleanup() -> None:
    cutoff = time() - settings.session_ttl_seconds
    expired = [sid for sid, entry in _sessions.items() if entry.created_at < cutoff]
    for sid in expired:
        _sessions.pop(sid, None)


def get_tracker(session_id: str) -> BlinkTracker:
    _cleanup()
    entry = _sessions.get(session_id)
    if entry is None:
        entry = SessionEntry(tracker=BlinkTracker(), created_at=time())
        _sessions[session_id] = entry
    return entry.tracker


def remove_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
